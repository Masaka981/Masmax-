package com.booleanrobotics.motionstudio.link

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothSocket
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.io.IOException
import java.util.UUID

/**
 * Bluetooth Classic SPP (RFCOMM) link for HC-05 / HC-06 modules.
 * All socket work happens on Dispatchers.IO; the UI only observes [state] and [lines].
 */
@SuppressLint("MissingPermission") // every entry point checks hasPermissions()
class BluetoothLink(private val context: Context) : RobotLink {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val adapter: BluetoothAdapter? =
        (context.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager)?.adapter

    private val _state = MutableStateFlow<LinkState>(LinkState.Disconnected)
    override val state: StateFlow<LinkState> = _state.asStateFlow()

    private val _lines = MutableSharedFlow<String>(extraBufferCapacity = 256)
    override val lines = _lines

    private val _discovered = MutableStateFlow<List<BtDevice>>(emptyList())
    val discovered: StateFlow<List<BtDevice>> = _discovered.asStateFlow()

    private var socket: BluetoothSocket? = null
    private var ioJob: Job? = null
    private var outbox = Channel<String>(Channel.BUFFERED)
    var lastDevice: BtDevice? = null
        private set
    private var userDisconnect = false

    val isSupported get() = adapter != null
    val isEnabled get() = adapter?.isEnabled == true

    fun hasPermissions(): Boolean = requiredPermissions().all {
        ContextCompat.checkSelfPermission(context, it) == PackageManager.PERMISSION_GRANTED
    }

    fun pairedDevices(): List<BtDevice> {
        if (!hasPermissions() || adapter == null) return emptyList()
        return try {
            adapter.bondedDevices.orEmpty().map { BtDevice(it.name ?: it.address, it.address, true) }
                .sortedWith(compareByDescending<BtDevice> { it.name.contains("HC-0", true) }.thenBy { it.name })
        } catch (e: SecurityException) { emptyList() }
    }

    // ----------------------------------------------------------------- discovery
    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(c: Context, intent: Intent) {
            when (intent.action) {
                BluetoothDevice.ACTION_FOUND -> {
                    val dev: BluetoothDevice? = if (Build.VERSION.SDK_INT >= 33)
                        intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE, BluetoothDevice::class.java)
                    else @Suppress("DEPRECATION") intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE)
                    dev ?: return
                    val item = try {
                        BtDevice(dev.name ?: dev.address, dev.address, dev.bondState == BluetoothDevice.BOND_BONDED)
                    } catch (e: SecurityException) { return }
                    if (_discovered.value.none { it.address == item.address }) _discovered.value = _discovered.value + item
                }
                BluetoothAdapter.ACTION_DISCOVERY_FINISHED -> {
                    if (_state.value == LinkState.Searching) _state.value = LinkState.Disconnected
                }
            }
        }
    }
    private var receiverRegistered = false

    fun startDiscovery(): Boolean {
        if (!hasPermissions() || adapter == null || !adapter.isEnabled) return false
        if (_state.value is LinkState.Connected || _state.value is LinkState.Connecting) return false
        if (!receiverRegistered) {
            val f = IntentFilter(BluetoothDevice.ACTION_FOUND).apply { addAction(BluetoothAdapter.ACTION_DISCOVERY_FINISHED) }
            ContextCompat.registerReceiver(context, receiver, f, ContextCompat.RECEIVER_EXPORTED)
            receiverRegistered = true
        }
        _discovered.value = emptyList()
        return try {
            adapter.cancelDiscovery()
            val ok = adapter.startDiscovery()
            if (ok) _state.value = LinkState.Searching
            ok
        } catch (e: SecurityException) { false }
    }

    fun stopDiscovery() {
        try { adapter?.cancelDiscovery() } catch (_: SecurityException) {}
        if (_state.value == LinkState.Searching) _state.value = LinkState.Disconnected
    }

    // ----------------------------------------------------------------- connect
    fun connect(device: BtDevice, timeoutMs: Long = 12_000) {
        if (adapter == null) { _state.value = LinkState.Error("This phone has no Bluetooth"); return }
        if (!hasPermissions()) { _state.value = LinkState.Error("Bluetooth permission not granted"); return }
        if (!adapter.isEnabled) { _state.value = LinkState.Error("Bluetooth is turned off"); return }
        ioJob?.cancel()
        closeSocket()
        userDisconnect = false
        lastDevice = device
        _state.value = LinkState.Connecting(device.name)
        ioJob = scope.launch {
            try { adapter.cancelDiscovery() } catch (_: SecurityException) {}
            val remote = adapter.getRemoteDevice(device.address)
            val s = openSocket(remote, timeoutMs)
            if (s == null) {
                if (isActive && _state.value is LinkState.Connecting) _state.value = LinkState.Error("Could not connect to ${device.name}. Is the robot powered and in range?")
                return@launch
            }
            socket = s
            outbox = Channel(Channel.BUFFERED)
            _state.value = LinkState.Connected(device.name, device.address)
            val writer = launch { writeLoop(s) }
            readLoop(s)            // returns when the connection drops
            writer.cancel()
            closeSocket()
            if (!userDisconnect && isActive) _state.value = LinkState.Error("Connection to ${device.name} lost")
        }
    }

    private suspend fun openSocket(remote: BluetoothDevice, timeoutMs: Long): BluetoothSocket? {
        val attempts: List<() -> BluetoothSocket> = listOf(
            { remote.createRfcommSocketToServiceRecord(SPP_UUID) },
            { remote.createInsecureRfcommSocketToServiceRecord(SPP_UUID) },
            { // Fallback used by many HC-05 clones: channel 1 directly
                remote.javaClass.getMethod("createRfcommSocket", Int::class.javaPrimitiveType)
                    .invoke(remote, 1) as BluetoothSocket
            },
        )
        for (make in attempts) {
            if (userDisconnect) return null
            val s = try { make() } catch (e: Exception) { continue }
            val watchdog = scope.launch { delay(timeoutMs); try { s.close() } catch (_: IOException) {} }
            try {
                s.connect()
                watchdog.cancel()
                return s
            } catch (e: Exception) {
                watchdog.cancel()
                try { s.close() } catch (_: IOException) {}
            }
        }
        return null
    }

    private suspend fun writeLoop(s: BluetoothSocket) {
        val out = s.outputStream
        try {
            for (text in outbox) {
                out.write(text.toByteArray(Charsets.US_ASCII))
                out.flush()
            }
        } catch (e: IOException) {
            try { s.close() } catch (_: IOException) {}
        }
    }

    private suspend fun readLoop(s: BluetoothSocket) {
        val input = s.inputStream
        val buf = ByteArray(256)
        val line = StringBuilder()
        try {
            while (scope.isActive) {
                val n = input.read(buf)
                if (n < 0) break
                for (i in 0 until n) {
                    val ch = (buf[i].toInt() and 0xFF).toChar()
                    if (ch == '\n' || ch == '\r') {
                        if (line.isNotEmpty()) { _lines.emit(line.toString()); line.clear() }
                    } else if (line.length < 512) line.append(ch)
                }
            }
        } catch (_: IOException) {
        }
    }

    override fun send(text: String): Boolean {
        if (_state.value !is LinkState.Connected) return false
        return outbox.trySend(text).isSuccess
    }

    override fun disconnect() {
        userDisconnect = true
        closeSocket()
        ioJob?.cancel()
        _state.value = LinkState.Disconnected
    }

    fun reconnect(): Boolean {
        val d = lastDevice ?: return false
        connect(d)
        return true
    }

    private fun closeSocket() {
        outbox.close()
        try { socket?.close() } catch (_: IOException) {}
        socket = null
    }

    companion object {
        val SPP_UUID: UUID = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")

        fun requiredPermissions(): Array<String> =
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S)
                arrayOf(Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_SCAN)
            else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
    }
}
