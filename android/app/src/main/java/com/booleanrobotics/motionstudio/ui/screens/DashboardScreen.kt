package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bluetooth
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.LocalFireDepartment
import androidx.compose.material.icons.filled.LibraryMusic
import androidx.compose.material.icons.filled.MusicNote
import androidx.compose.material.icons.filled.Pets
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.protocol.FirmwareKind
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.Routes
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.RobotSideView
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.go
import com.booleanrobotics.motionstudio.ui.theme.Bms
import com.booleanrobotics.motionstudio.ui.theme.MonoValue

@Composable
fun ScreenColumn(content: @Composable ColumnScope.() -> Unit) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
        content = content,
    )
}

@Composable
fun DashboardScreen(vm: AppViewModel, nav: NavHostController) {
    val link by vm.robot.linkState.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    val fw by vm.robot.firmware.collectAsStateWithLifecycle()
    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val status by vm.robot.robotStatus.collectAsStateWithLifecycle()
    val settings by vm.settings.state.collectAsStateWithLifecycle()
    val motions by vm.motions.collectAsStateWithLifecycle()
    val player by vm.player.state.collectAsStateWithLifecycle()

    ScreenColumn {
        // ---- identity & connection
        SectionCard(settings.robotName, subtitle = "Quadruped firefighting robot · 8 leg servos · nozzle · pump") {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                val (c, t) = when {
                    target == Target.SIM && link is LinkState.Connected -> Bms.Violet to "SIMULATION"
                    link is LinkState.Connected -> Bms.Green to "REAL ROBOT · CONNECTED"
                    else -> (if (link is LinkState.Error) Bms.Red else Bms.Muted) to link.label.uppercase()
                }
                Pill(t, c)
                if (link is LinkState.Connected) Pill(
                    when (fw) { FirmwareKind.BMS_V2 -> "FW 2.x"; FirmwareKind.LEGACY -> "LEGACY FW"; else -> "DETECTING FW" },
                    if (fw == FirmwareKind.BMS_V2) Bms.Cyan else Bms.Amber,
                )
            }
            if (link is LinkState.Error) Text((link as LinkState.Error).message, color = Bms.Red, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp))
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (link !is LinkState.Connected) {
                    Button(onClick = { nav.go(Routes.CONNECT) }) { Icon(Icons.Filled.Bluetooth, null); Spacer(Modifier.width(6.dp)); Text("Connect") }
                    OutlinedButton(onClick = { vm.robot.useSimulator() }) { Text("Simulator") }
                } else {
                    OutlinedButton(onClick = { vm.robot.disconnect() }) { Text("Disconnect") }
                }
            }
        }

        // ---- E-STOP
        Button(
            onClick = { vm.estop() },
            modifier = Modifier.fillMaxWidth().height(72.dp),
            shape = RoundedCornerShape(16.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Bms.Red, contentColor = Color.White),
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text("EMERGENCY STOP", fontWeight = FontWeight.Black, fontSize = 22.sp, letterSpacing = 2.sp)
                Text(if (settings.estopPumpOff) "sends S (stop + home) and n (pump off)" else "sends S (stop + home)", fontSize = 11.sp)
            }
        }
        Text(
            "STOP is a software command. It does not cut power — keep the robot's power switch within reach.",
            color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
        )

        // ---- state
        SectionCard("Robot state", subtitle = if (status != null) "Reported by robot" else "Commanded by this app (no feedback from legacy firmware)") {
            RobotSideView(snap, if (target == Target.SIM) "SIMULATION" else "COMMANDED STATE PREVIEW")
            Spacer(Modifier.height(8.dp))
            val st = status
            StatGrid(
                listOf(
                    "Locomotion" to (st?.let { com.booleanrobotics.motionstudio.robot.RobotMode.of(it.mode).label } ?: snap.mode.label),
                    "Body height" to "J${st?.height ?: snap.heightVal}",
                    "Pitch" to "%+.1f°".format(st?.let { it.pitchTenths / 10f } ?: snap.pitchDeg),
                    "Nozzle" to "${st?.nozzle ?: snap.nozzleDeg.toInt()}°" + if (st?.sweep ?: snap.nozzleSweep) " sweep" else "",
                    "Pump" to if (st?.pump ?: snap.pump) "ON" else "OFF",
                    "Playback" to if (player.playing) player.name else "—",
                ),
                highlight = "Pump" to (st?.pump ?: snap.pump),
            )
        }

        // ---- shortcuts
        SectionCard("Studio") {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Drive", Icons.Filled.Tune, Modifier.weight(1f)) { nav.go(Routes.DRIVE) }
                BigCommandButton("Training", Icons.Filled.Pets, Modifier.weight(1f)) { nav.go(Routes.TRAIN) }
                BigCommandButton("Fire", Icons.Filled.LocalFireDepartment, Modifier.weight(1f), color = Bms.Amber) { nav.go(Routes.FIRE) }
            }
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Recorder", Icons.Filled.FiberManualRecord, Modifier.weight(1f), color = Bms.Red) { nav.go(Routes.RECORDER) }
                BigCommandButton("Library", Icons.Filled.LibraryMusic, Modifier.weight(1f), sub = "${motions.size} saved") { nav.go(Routes.STUDIO) }
                BigCommandButton("Dance", Icons.Filled.MusicNote, Modifier.weight(1f), color = Bms.Violet) {
                    nav.go(Routes.editor(0, MotionKind.DANCE))
                }
            }
        }

        if (motions.isNotEmpty()) SectionCard("Saved routines") {
            motions.take(5).forEach { m ->
                Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(m.name, color = Bms.Text)
                        Text("${m.kind.label} · ${m.steps.size} steps", color = Bms.Muted, style = MaterialTheme.typography.bodySmall)
                    }
                    OutlinedButton(onClick = { nav.go(Routes.editor(m.id, m.kind)) }) { Text("Open") }
                }
            }
        }
    }
}

@Composable
fun StatGrid(items: List<Pair<String, String>>, highlight: Pair<String, Boolean>? = null) {
    items.chunked(3).forEach { row ->
        Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
            row.forEach { (k, v) ->
                Column(Modifier.weight(1f)) {
                    Text(k.uppercase(), fontSize = 10.sp, color = Bms.Muted, letterSpacing = 1.sp)
                    val hot = highlight?.first == k && highlight.second
                    Text(v, style = MonoValue, color = if (hot) Bms.Red else Bms.Text, maxLines = 1)
                }
            }
            repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
        }
    }
}
