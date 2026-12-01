package com.booleanrobotics.motionstudio.ui.screens

import android.content.Intent
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Bluetooth
import androidx.compose.material.icons.filled.BluetoothSearching
import androidx.compose.material.icons.filled.Science
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.booleanrobotics.motionstudio.link.BluetoothLink
import com.booleanrobotics.motionstudio.link.BtDevice
import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.protocol.FirmwareKind
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.theme.Bms
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun ConnectScreen(vm: AppViewModel) {
    val ctx = LocalContext.current
    val bt = vm.robot.bt
    val link by vm.robot.linkState.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    val fw by vm.robot.firmware.collectAsStateWithLifecycle()
    val fwInfo by vm.robot.firmwareInfo.collectAsStateWithLifecycle()
    val discovered by bt.discovered.collectAsStateWithLifecycle()
    val log by vm.robot.log.collectAsStateWithLifecycle()
    var refresh by remember { mutableIntStateOf(0) }
    var hasPerm by remember { mutableStateOf(bt.hasPermissions()) }
    val paired = remember(refresh, hasPerm, link) { bt.pairedDevices() }

    val permLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        hasPerm = bt.hasPermissions(); refresh++
    }
    val enableLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { refresh++ }

    ScreenColumn {
        SectionCard("Connection", subtitle = "HC-05 / HC-06 · Bluetooth Classic serial (SPP)") {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                val c = when (link) {
                    is LinkState.Connected -> if (target == Target.SIM) Bms.Violet else Bms.Green
                    is LinkState.Error -> Bms.Red
                    LinkState.Disconnected -> Bms.Muted
                    else -> Bms.Amber
                }
                Pill(link.label.uppercase(), c)
                if (link is LinkState.Connecting || link is LinkState.Searching) CircularProgressIndicator(Modifier.height(18.dp).width(18.dp), strokeWidth = 2.dp)
                if (link is LinkState.Connected) Pill(
                    when (fw) { FirmwareKind.BMS_V2 -> "FIRMWARE 2.x"; FirmwareKind.LEGACY -> "LEGACY FIRMWARE"; else -> "DETECTING…" },
                    if (fw == FirmwareKind.BMS_V2) Bms.Cyan else Bms.Amber,
                )
            }
            when (val l = link) {
                is LinkState.Connected -> Text("${l.name}  ${if (l.address != "sim") l.address else ""}", color = Bms.Text, modifier = Modifier.padding(top = 6.dp))
                is LinkState.Error -> Text(l.message, color = Bms.Red, modifier = Modifier.padding(top = 6.dp))
                is LinkState.Connecting -> Text("Connecting to ${l.name}…", color = Bms.Amber, modifier = Modifier.padding(top = 6.dp))
                else -> {}
            }
            if (fwInfo.isNotEmpty() && link is LinkState.Connected) Text(fwInfo, color = Bms.Muted, fontSize = 12.sp, fontFamily = Bms.Mono)
            if (fw == FirmwareKind.LEGACY) Text(
                "The robot did not answer the firmware probe. All original commands work; leg/joint training, roll and parameter editing run in preview only until you upload the BOOLEAN-DOG 2.x firmware.",
                color = Bms.Amber, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp),
            )
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (link is LinkState.Connected || link is LinkState.Connecting) {
                    OutlinedButton(onClick = { vm.robot.disconnect() }) { Text("Disconnect") }
                } else {
                    Button(onClick = { if (!vm.robot.reconnect()) vm.robot.notify("Pick a device below first") }) { Text("Reconnect") }
                }
                OutlinedButton(onClick = { vm.robot.useSimulator() }) {
                    Icon(Icons.Filled.Science, null); Spacer(Modifier.width(4.dp)); Text("Simulator")
                }
            }
        }

        if (!bt.isSupported) {
            Text("This device has no Bluetooth. Use the simulator.", color = Bms.Red)
        } else if (!hasPerm) {
            SectionCard("Permission needed") {
                Text("Bluetooth permission is needed to list and connect to the robot.", color = Bms.Muted)
                Spacer(Modifier.height(8.dp))
                Button(onClick = { permLauncher.launch(BluetoothLink.requiredPermissions()) }) { Text("Grant Bluetooth permission") }
            }
        } else if (!bt.isEnabled) {
            SectionCard("Bluetooth is off") {
                Button(onClick = { enableLauncher.launch(Intent(Settings.ACTION_BLUETOOTH_SETTINGS)) }) { Text("Open Bluetooth settings") }
            }
        } else {
            SectionCard("Paired devices", subtitle = "Pair the HC-05 first in Android Bluetooth settings (PIN usually 1234 or 0000)", trailing = {
                TextButton(onClick = { refresh++ }) { Text("Refresh") }
            }) {
                if (paired.isEmpty()) Text("No paired devices.", color = Bms.Muted)
                paired.forEach { d -> DeviceRow(d, link) { vm.robot.connect(d) } }
                TextButton(onClick = { ctx.startActivity(Intent(Settings.ACTION_BLUETOOTH_SETTINGS)) }) { Text("Pair a new device…") }
            }
            SectionCard("Nearby devices", trailing = {
                if (link is LinkState.Searching) TextButton(onClick = { bt.stopDiscovery() }) { Text("Stop") }
                else TextButton(onClick = { if (!bt.startDiscovery()) vm.robot.notify("Cannot scan while connected") }) {
                    Icon(Icons.Filled.BluetoothSearching, null); Text(" Scan")
                }
            }) {
                if (discovered.isEmpty()) Text(if (link is LinkState.Searching) "Searching…" else "Tap Scan to search.", color = Bms.Muted)
                discovered.forEach { d -> DeviceRow(d, link) { vm.robot.connect(d) } }
            }
        }

        ConsoleCard(vm, log)
    }
}

@Composable
private fun DeviceRow(d: BtDevice, link: LinkState, onConnect: () -> Unit) {
    val connected = link is LinkState.Connected && link.address == d.address
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).clickable(enabled = !connected, onClick = onConnect).padding(vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Bluetooth, null, tint = if (connected) Bms.Green else Bms.Cyan)
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(d.name, color = Bms.Text)
            Text(d.address, color = Bms.Muted, fontSize = 11.sp, fontFamily = Bms.Mono)
        }
        if (connected) Pill("CONNECTED", Bms.Green) else Text("Connect", color = Bms.Cyan)
    }
}

@Composable
private fun ConsoleCard(vm: AppViewModel, log: List<com.booleanrobotics.motionstudio.robot.LogLine>) {
    var input by remember { mutableStateOf("") }
    val fmt = remember { SimpleDateFormat("HH:mm:ss", Locale.US) }
    val state = rememberLazyListState()
    LaunchedEffect(log.size) { if (log.isNotEmpty()) state.scrollToItem(log.size - 1) }
    SectionCard("Console", subtitle = "> sent  < received  ~ preview only  ! link", trailing = {
        TextButton(onClick = { vm.robot.clearLog() }) { Text("Clear") }
    }) {
        LazyColumn(
            state = state,
            modifier = Modifier.fillMaxWidth().heightIn(max = 260.dp).clip(RoundedCornerShape(8.dp)).background(Bms.Graphite).padding(8.dp),
        ) {
            items(log) { l ->
                val color = when (l.dir) { '>' -> Bms.Cyan; '<' -> Bms.Green; '~' -> Bms.Violet; else -> Bms.Amber }
                Text("${fmt.format(Date(l.time))} ${l.dir} ${l.text}", color = color, fontFamily = Bms.Mono, fontSize = 11.sp)
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = input, onValueChange = { input = it }, singleLine = true, modifier = Modifier.weight(1f),
                placeholder = { Text("Raw command, e.g. J128 or \$STATUS") },
            )
            IconButton(onClick = { if (input.isNotBlank()) { vm.send(input.trim()); input = "" } }) {
                Icon(Icons.AutoMirrored.Filled.Send, "send", tint = Bms.Cyan)
            }
        }
    }
}
