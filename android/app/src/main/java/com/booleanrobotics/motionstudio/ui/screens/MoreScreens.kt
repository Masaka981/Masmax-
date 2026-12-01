package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Bluetooth
import androidx.compose.material.icons.filled.FactCheck
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.LocalFireDepartment
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import com.booleanrobotics.motionstudio.protocol.FirmwareKind
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.Routes
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.ValueSlider
import com.booleanrobotics.motionstudio.ui.go
import com.booleanrobotics.motionstudio.ui.theme.Bms

@Composable
fun MoreScreen(nav: NavHostController) {
    ScreenColumn {
        SectionCard("Robot") {
            NavRow(Icons.Filled.Bluetooth, "Connection & console", "Pair, connect, raw commands, log") { nav.go(Routes.CONNECT) }
            NavRow(Icons.Filled.LocalFireDepartment, "Firefighting", "Pump and nozzle", Bms.Amber) { nav.go(Routes.FIRE) }
            NavRow(Icons.Filled.Tune, "Robot parameters", "Offsets, directions, limits, geometry, gait, nozzle, safety") { nav.go(Routes.PARAMS) }
            NavRow(Icons.Filled.FiberManualRecord, "Motion recorder", "Capture movements", Bms.Red) { nav.go(Routes.RECORDER) }
        }
        SectionCard("App") {
            NavRow(Icons.Filled.Settings, "Settings", "Safety confirmations, protocol, controls") { nav.go(Routes.SETTINGS) }
            NavRow(Icons.Filled.FactCheck, "Firmware compatibility", "What works with which firmware") { nav.go(Routes.COMPAT) }
        }
        Text("BOOLEAN MOTION STUDIO 1.0 · for BOOLEAN-DOG firmware 2.0 and the original command set", color = Bms.Muted, fontSize = 11.sp)
    }
}

@Composable
private fun NavRow(icon: ImageVector, title: String, sub: String, tint: Color = Bms.Cyan, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, tint = tint)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(title, color = Bms.Text)
            Text(sub, color = Bms.Muted, fontSize = 12.sp)
        }
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = Bms.Muted)
    }
}

@Composable
fun SettingsScreen(vm: AppViewModel) {
    val s by vm.settings.state.collectAsStateWithLifecycle()
    ScreenColumn {
        SectionCard("Robot") {
            OutlinedTextField(s.robotName, { v -> vm.settings.update { it.copy(robotName = v) } }, label = { Text("Robot name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        }
        SectionCard("Safety", accent = Bms.Red) {
            Toggle("Emergency STOP also turns pump OFF", "Sends n right after S", s.estopPumpOff) { v -> vm.settings.update { it.copy(estopPumpOff = v) } }
            Toggle("Warn before unstable leg moves", "When two or more feet would leave the ground", s.confirmUnstable) { v -> vm.settings.update { it.copy(confirmUnstable = v) } }
            Toggle("Confirm risky routines", "Pump ON, walking, multi-leg lifts or looping", s.confirmRoutines) { v -> vm.settings.update { it.copy(confirmRoutines = v) } }
            Text("Pump ON always asks for confirmation on the Fire screen.", color = Bms.Muted, fontSize = 12.sp)
        }
        SectionCard("Controls") {
            ValueSlider("Height +/- step", s.heightStep, 1..40, display = { "$it" }, onCommit = { v -> vm.settings.update { it.copy(heightStep = v) } })
            ValueSlider("Pitch/roll +/- step", s.pitchStep, 1..40, display = { "$it" }, onCommit = { v -> vm.settings.update { it.copy(pitchStep = v) } })
            ValueSlider("Slider send interval", s.sliderThrottleMs, 30..300, step = 10, display = { "$it ms" }, onCommit = { v -> vm.settings.update { it.copy(sliderThrottleMs = v) } })
        }
        SectionCard("Protocol") {
            Text("Line ending after original commands", color = Bms.Text)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("\n" to "LF (\\n)", "\r\n" to "CR LF", "" to "None").forEach { (v, l) ->
                    FilterChip(selected = s.terminator == v, onClick = { vm.settings.update { it.copy(terminator = v) } }, label = { Text(l) })
                }
            }
            Toggle("Keep-alive & status polling", "Asks firmware 2.x for status every second (feeds the link watchdog)", s.keepAlive) { v -> vm.settings.update { it.copy(keepAlive = v) } }
            Toggle("Auto-reconnect", "Up to 3 attempts after the link drops", s.autoReconnect) { v -> vm.settings.update { it.copy(autoReconnect = v) } }
            Toggle("Assume firmware 2.x", "Only if detection fails on a robot that really runs BOOLEAN-DOG 2.x", s.assumeV2) { v -> vm.settings.update { it.copy(assumeV2 = v) } }
        }
    }
}

@Composable
private fun Toggle(title: String, sub: String, value: Boolean, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, color = Bms.Text)
            Text(sub, color = Bms.Muted, fontSize = 12.sp)
        }
        Switch(value, onChange)
    }
}

private enum class Support(val label: String, val color: Color) {
    NOW("Supported now", Bms.Green),
    SIM("Simulator only", Bms.Violet),
    FW("Firmware 2.x", Bms.Cyan),
    HW("Needs hardware", Bms.Amber),
}

/** (feature, command, with original firmware, with BOOLEAN-DOG 2.x firmware) */
private val MATRIX = listOf(
    Row4("Forward / backward trot", "F / B", Support.NOW, Support.NOW),
    Row4("Forward / backward crawl", "E / L", Support.NOW, Support.NOW),
    Row4("Stop / home + E-STOP", "S", Support.NOW, Support.NOW),
    Row4("Body height", "J0–J255", Support.NOW, Support.NOW),
    Row4("Body pitch (absolute)", "G0–G255", Support.NOW, Support.NOW),
    Row4("Body pitch step", "Q / P", Support.NOW, Support.NOW),
    Row4("Nozzle up / down", "H / K", Support.NOW, Support.NOW),
    Row4("Pump on / off", "M / n", Support.NOW, Support.NOW),
    Row4("Motion recorder, library, sequences, dances", "(app)", Support.NOW, Support.NOW),
    Row4("Smooth height/pitch transitions", "J / G interpolated", Support.NOW, Support.NOW),
    Row4("Body roll", "\$ROLL", Support.SIM, Support.FW),
    Row4("Single leg lift / lower / fwd / back", "\$LEG", Support.SIM, Support.FW),
    Row4("Diagonal, front, rear group training", "\$LEG mask", Support.SIM, Support.FW),
    Row4("Hip / knee joint training", "\$JNT", Support.SIM, Support.FW),
    Row4("Nozzle hold / sweep / absolute aim", "\$NZH \$SWEEP \$NZ", Support.SIM, Support.FW),
    Row4("Edit offsets, directions, limits, gait…", "\$LIST \$SET \$SAVE", Support.SIM, Support.FW),
    Row4("Servo calibration mode", "\$CAL \$RAW", Support.SIM, Support.FW),
    Row4("Robot status feedback", "\$STATUS", Support.SIM, Support.FW),
    Row4("Link-loss watchdog, pump auto-off", "params", Support.SIM, Support.FW),
    Row4("Real joint angle / balance feedback", "—", Support.HW, Support.HW),
    Row4("Music-synchronised dance", "—", Support.HW, Support.HW),
)

private data class Row4(val feature: String, val cmd: String, val legacy: Support, val v2: Support)

@Composable
fun CompatibilityScreen(vm: AppViewModel) {
    val fw by vm.robot.firmware.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    ScreenColumn {
        SectionCard("Detected", subtitle = "Probe \"\$?\" contains no letters, so original firmware can't misread it") {
            Pill(
                when {
                    target == Target.SIM -> "SIMULATOR (all features)"
                    fw == FirmwareKind.BMS_V2 -> "BOOLEAN-DOG FIRMWARE 2.x"
                    fw == FirmwareKind.LEGACY -> "ORIGINAL / LEGACY FIRMWARE"
                    else -> "NOT CONNECTED"
                },
                if (fw == FirmwareKind.BMS_V2 || target == Target.SIM) Bms.Green else Bms.Amber,
            )
        }
        SectionCard("Feature matrix") {
            Row(Modifier.fillMaxWidth()) {
                Text("Feature", color = Bms.Muted, fontSize = 11.sp, modifier = Modifier.weight(1.6f))
                Text("Original FW", color = Bms.Muted, fontSize = 11.sp, modifier = Modifier.weight(1f))
                Text("FW 2.x", color = Bms.Muted, fontSize = 11.sp, modifier = Modifier.weight(1f))
            }
            MATRIX.forEach { r ->
                Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1.6f)) {
                        Text(r.feature, color = Bms.Text, fontSize = 13.sp)
                        Text(r.cmd, color = Bms.Muted, fontSize = 11.sp, fontFamily = Bms.Mono)
                    }
                    Text(r.legacy.label, color = r.legacy.color, fontSize = 11.sp, modifier = Modifier.weight(1f))
                    Text(r.v2.label, color = r.v2.color, fontSize = 11.sp, modifier = Modifier.weight(1f))
                }
            }
        }
        Text("\"Simulator only\" features can be trained and previewed on screen; they are never sent to a robot that cannot execute them.", color = Bms.Muted, fontSize = 12.sp)
    }
}
