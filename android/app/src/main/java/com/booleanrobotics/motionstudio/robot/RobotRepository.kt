package com.booleanrobotics.motionstudio.robot

import android.content.Context
import com.booleanrobotics.motionstudio.data.SettingsStore
import com.booleanrobotics.motionstudio.link.BluetoothLink
import com.booleanrobotics.motionstudio.link.BtDevice
import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.link.SimLink
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.FirmwareKind
import com.booleanrobotics.motionstudio.protocol.ParamDefs
import com.booleanrobotics.motionstudio.protocol.Reply
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.merge
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.math.roundToInt

enum class Target { REAL, SIM }
enum class CmdSource { USER, PLAYBACK, SYSTEM }

data class SentCommand(val cmd: String, val time: Long, val source: CmdSource)
data class LogLine(val time: Long, val dir: Char, val text: String)
data class RobotParam(val name: String, val value: Int, val min: Int, val max: Int)

sealed interface SendResult {
    data object Sent : SendResult
    data class PreviewOnly(val reason: String) : SendResult
    data class Failed(val reason: String) : SendResult
}

/**
 * Single source of truth for talking to the robot.
 *  - chooses the link (Bluetooth or simulator)
 *  - detects the firmware and gates extension commands
 *  - keeps the commanded-state preview model in sync
 *  - exposes logs, robot feedback and robot parameters
 */
class RobotRepository(
    context: Context,
    private val settings: SettingsStore,
    private val scope: CoroutineScope,
) {
    private val clock: () -> Long = { System.currentTimeMillis() }
    val model = RobotModel()
    val bt = BluetoothLink(context.applicationContext)
    private val sim = SimLink(model, clock)

    private val _target = MutableStateFlow(Target.REAL)
    val target: StateFlow<Target> = _target.asStateFlow()

    val linkState: StateFlow<LinkState> = combine(_target, bt.state, sim.state) { t, b, s -> if (t == Target.SIM) s else b }
        .stateIn(scope, SharingStarted.Eagerly, LinkState.Disconnected)

    private val _firmware = MutableStateFlow(FirmwareKind.UNKNOWN)
    val firmware: StateFlow<FirmwareKind> = _firmware.asStateFlow()
    private val _fwInfo = MutableStateFlow("")
    val firmwareInfo: StateFlow<String> = _fwInfo.asStateFlow()

    private val _snapshot = MutableStateFlow(RobotSnapshot())
    val snapshot: StateFlow<RobotSnapshot> = _snapshot.asStateFlow()

    private val _status = MutableStateFlow<Reply.Status?>(null)
    /** Last status reported BY THE ROBOT (firmware 2.x only). */
    val robotStatus: StateFlow<Reply.Status?> = _status.asStateFlow()

    private val _params = MutableStateFlow<Map<String, RobotParam>>(emptyMap())
    val params: StateFlow<Map<String, RobotParam>> = _params.asStateFlow()
    private val _unsaved = MutableStateFlow(false)
    val unsavedParams: StateFlow<Boolean> = _unsaved.asStateFlow()
    private val _paramsLoading = MutableStateFlow(false)
    val paramsLoading: StateFlow<Boolean> = _paramsLoading.asStateFlow()

    private val _log = MutableStateFlow<List<LogLine>>(emptyList())
    val log: StateFlow<List<LogLine>> = _log.asStateFlow()

    private val _sent = MutableSharedFlow<SentCommand>(extraBufferCapacity = 256)
    val sent = _sent.asSharedFlow()

    private val _messages = MutableSharedFlow<String>(extraBufferCapacity = 32)
    /** One-off user notifications (errors, rejections, warnings). */
    val messages = _messages.asSharedFlow()

    private var probeJob: Job? = null
    private var reconnectAttempts = 0
    private var firstStatusSynced = false

    val isConnected get() = linkState.value is LinkState.Connected
    val extensionAvailable: Boolean
        get() = _target.value == Target.SIM || _firmware.value == FirmwareKind.BMS_V2 || settings.value.assumeV2

    init {
        // preview / simulator clock
        scope.launch(Dispatchers.Default) {
            while (isActive) {
                val snap = synchronized(model) { model.tick(clock()); model.snapshot() }
                _snapshot.value = snap
                delay(33)
            }
        }
        // incoming lines
        scope.launch { merge(bt.lines, sim.lines).collect { onLine(it) } }
        // connection lifecycle
        scope.launch {
            var wasConnected = false
            linkState.collect { st ->
                when (st) {
                    is LinkState.Connected -> {
                        wasConnected = true
                        reconnectAttempts = 0
                        addLog('!', "Connected to ${st.name}")
                        if (_target.value == Target.REAL) {
                            settings.update { it.copy(lastDevice = st.address, lastDeviceName = st.name) }
                            synchronized(model) { model.reset(clock()) }
                        }
                        startProbe()
                    }
                    is LinkState.Error -> {
                        addLog('!', st.message)
                        if (wasConnected) _messages.tryEmit(st.message)
                        onLinkLost()
                        wasConnected = false
                        maybeReconnect()
                    }
                    LinkState.Disconnected -> { if (wasConnected) addLog('!', "Disconnected"); onLinkLost(); wasConnected = false }
                    else -> {}
                }
            }
        }
        // keep-alive + status polling (firmware 2.x only)
        scope.launch {
            while (isActive) {
                delay(1000)
                if (isConnected && _firmware.value == FirmwareKind.BMS_V2 && settings.value.keepAlive) {
                    rawSend(Cmd.STATUS, log = false)
                }
            }
        }
    }

    // ------------------------------------------------------------------ links
    fun useSimulator() {
        if (_target.value == Target.SIM && isConnected) return
        bt.disconnect()
        _target.value = Target.SIM
        sim.start()
    }

    fun useRealRobot() {
        sim.disconnect()
        _target.value = Target.REAL
    }

    fun connect(device: BtDevice) {
        if (_target.value == Target.SIM) { sim.disconnect(); _target.value = Target.REAL }
        bt.connect(device)
    }

    fun disconnect() {
        reconnectAttempts = 99
        if (_target.value == Target.SIM) sim.disconnect() else bt.disconnect()
    }

    fun reconnect(): Boolean {
        reconnectAttempts = 0
        val last = bt.lastDevice ?: settings.value.lastDevice.takeIf { it.isNotEmpty() }
            ?.let { BtDevice(settings.value.lastDeviceName.ifEmpty { it }, it, true) } ?: return false
        connect(last)
        return true
    }

    private fun maybeReconnect() {
        if (_target.value != Target.REAL || !settings.value.autoReconnect || reconnectAttempts >= 3) return
        val dev = bt.lastDevice ?: return
        reconnectAttempts++
        scope.launch {
            delay(2500)
            if (linkState.value is LinkState.Error) {
                addLog('!', "Auto-reconnect attempt $reconnectAttempts")
                bt.connect(dev)
            }
        }
    }

    private fun onLinkLost() {
        probeJob?.cancel()
        _firmware.value = FirmwareKind.UNKNOWN
        _status.value = null
        firstStatusSynced = false
    }

    private fun startProbe() {
        probeJob?.cancel()
        _firmware.value = FirmwareKind.UNKNOWN
        probeJob = scope.launch {
            delay(if (_target.value == Target.SIM) 50 else 700) // HC-05 needs a moment after connect
            repeat(2) {
                rawSend(Cmd.PROBE)
                val got = withTimeoutOrNull(1500) { while (_firmware.value != FirmwareKind.BMS_V2) delay(50); true }
                if (got == true) {
                    rawSend(Cmd.LIST, log = false)
                    rawSend(Cmd.STATUS, log = false)
                    return@launch
                }
            }
            _firmware.value = FirmwareKind.LEGACY
            addLog('!', "No reply to \$? — treating robot as LEGACY firmware (extension features simulated only)")
        }
    }

    // ------------------------------------------------------------------ sending
    private fun rawSend(cmd: String, log: Boolean = true): Boolean {
        if (log) addLog('>', cmd)
        return if (_target.value == Target.SIM) sim.send(cmd) else bt.send(cmd + "\n")
    }

    /**
     * Send a robot command.
     * @param previewOnly apply to the on-screen preview model only (never to the robot).
     */
    fun send(cmd: String, source: CmdSource = CmdSource.USER, previewOnly: Boolean = false): SendResult {
        val c = cmd.trim()
        if (c.isEmpty()) return SendResult.Failed("empty")
        val now = clock()
        val ext = Cmd.isExtension(c)
        val toPreview = {
            synchronized(model) { model.apply(c, now) }
            _sent.tryEmit(SentCommand(c, now, source))
        }
        if (previewOnly && _target.value == Target.REAL) {
            toPreview(); addLog('~', "$c  (preview)")
            return SendResult.PreviewOnly("preview")
        }
        if (ext && !extensionAvailable) {
            toPreview(); addLog('~', "$c  (simulated: needs firmware 2.x)")
            return SendResult.PreviewOnly("Requires compatible firmware update — shown in preview only")
        }
        if (!isConnected) {
            return SendResult.Failed(if (_target.value == Target.SIM) "Simulator is not running" else "Robot not connected")
        }
        if (source != CmdSource.SYSTEM) addLog('>', c)
        val ok = if (_target.value == Target.SIM) sim.send(c) else {
            val term = if (ext) "\n" else settings.value.terminator
            bt.send(c + term).also { if (it) synchronized(model) { model.apply(c, now) } }
        }
        if (!ok) { addLog('!', "Send failed: $c"); return SendResult.Failed("Send failed") }
        _sent.tryEmit(SentCommand(c, now, source))
        return SendResult.Sent
    }

    /** Send and surface failures as a message. */
    fun sendUser(cmd: String): SendResult = send(cmd).also { r ->
        when (r) {
            is SendResult.Failed -> _messages.tryEmit(r.reason)
            is SendResult.PreviewOnly -> if (r.reason != "preview") _messages.tryEmit(r.reason)
            else -> {}
        }
    }

    fun emergencyStop() {
        val r = send(Cmd.STOP)
        if (settings.value.estopPumpOff) send(Cmd.PUMP_OFF)
        if (r is SendResult.Failed) _messages.tryEmit("E-STOP not delivered: ${r.reason}. Cut robot power if needed!")
    }

    fun notify(msg: String) { _messages.tryEmit(msg) }

    // ------------------------------------------------------------------ parameters
    fun requestParams() {
        if (!extensionAvailable || !isConnected) { _messages.tryEmit("Parameters need firmware 2.x (or the simulator)"); return }
        _paramsLoading.value = true
        rawSend(Cmd.LIST)
    }

    fun setParam(name: String, value: Int) {
        val p = _params.value[name]
        val v = if (p != null) value.coerceIn(p.min, p.max) else value
        if (send(Cmd.set(name, v), CmdSource.SYSTEM) is SendResult.Sent) {
            _params.update { m -> m + (name to (p?.copy(value = v) ?: RobotParam(name, v, v, v))) }
            _unsaved.value = true
        }
    }

    fun saveParams() = send(Cmd.SAVE, CmdSource.SYSTEM)
    fun reloadSavedParams() { send(Cmd.LOAD, CmdSource.SYSTEM); requestParams() }
    fun factoryDefaults() { send(Cmd.DEFAULTS, CmdSource.SYSTEM); _unsaved.value = true; requestParams() }

    fun applyProfile(values: Map<String, Int>) {
        scope.launch {
            for ((k, v) in values) {
                if (_params.value.isNotEmpty() && k !in _params.value) continue
                setParam(k, v)
                delay(40) // let the HC-05 / firmware keep up
            }
            _messages.tryEmit("Profile applied — press Save to robot to keep it")
        }
    }

    // ------------------------------------------------------------------ incoming
    private fun onLine(line: String) {
        val r = Reply.parse(line)
        val quiet = r is Reply.Status || r is Reply.Pong || r is Reply.Param
        if (!quiet) addLog('<', line)
        when (r) {
            is Reply.Info -> { _firmware.value = FirmwareKind.BMS_V2; _fwInfo.value = r.raw.removePrefix("@INFO ").trim() }
            is Reply.Param -> {
                _params.update { it + (r.name to RobotParam(r.name, r.value, r.min, r.max)) }
                if (_target.value == Target.REAL) synchronized(model) { model.adoptParams(mapOf(r.name to r.value)) }
            }
            Reply.ListEnd -> { _paramsLoading.value = false; addLog('<', "${_params.value.size} parameters received") }
            is Reply.Status -> {
                _status.value = r
                if (!firstStatusSynced && _target.value == Target.REAL) {
                    firstStatusSynced = true
                    synchronized(model) { model.syncStatus(r) }
                }
            }
            is Reply.Ok -> if (r.what == "SAVE") { _unsaved.value = false; _messages.tryEmit("Parameters saved in robot EEPROM") }
            is Reply.Error -> _messages.tryEmit(
                when {
                    r.what.startsWith("posture") -> "Robot rejected posture (${r.what.removePrefix("posture").trim()}): outside safe range"
                    r.what == "reach" -> "Robot rejected leg move: foot out of reach"
                    else -> "Robot error: ${r.what}"
                },
            )
            is Reply.Event -> if (r.what.startsWith("PUMP TIMEOUT") || r.what.startsWith("WATCHDOG")) _messages.tryEmit("Robot: ${r.what}")
            else -> {}
        }
    }

    private fun addLog(dir: Char, text: String) {
        _log.update { (it + LogLine(clock(), dir, text)).takeLast(400) }
    }

    fun clearLog() { _log.value = emptyList() }

    // ------------------------------------------------------------------ helpers for UI
    /** G value (0..255) matching a pitch angle with the current parameters. */
    fun pitchToValue(deg: Float): Int {
        val pm = (model.params["pitchMax"] ?: 15).coerceAtLeast(1)
        return (deg / pm * 127f + 128f).roundToInt().coerceIn(0, 255)
    }

    fun rollToValue(deg: Float): Int {
        val rm = (model.params["rollMax"] ?: 10).coerceAtLeast(1)
        return (deg / rm * 127f + 128f).roundToInt().coerceIn(0, 255)
    }

    fun defaultHeightValue(): Int = synchronized(model) { model.heightFromZ((model.params["zDef"] ?: 80).toFloat()) }

    fun paramOrDefault(name: String): Int = _params.value[name]?.value ?: model.params[name] ?: ParamDefs.find(name)?.default ?: 0
}
