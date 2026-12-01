package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.TrendingDown
import androidx.compose.material.icons.automirrored.filled.TrendingUp
import androidx.compose.material.icons.filled.KeyboardDoubleArrowDown
import androidx.compose.material.icons.filled.KeyboardDoubleArrowUp
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.StopCircle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.robot.RobotMode
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.FirmwareBanner
import com.booleanrobotics.motionstudio.ui.components.RobotSideView
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.TinyButton
import com.booleanrobotics.motionstudio.ui.components.ValueSlider
import com.booleanrobotics.motionstudio.ui.theme.Bms

@Composable
fun DriveScreen(vm: AppViewModel) {
    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    val settings by vm.settings.state.collectAsStateWithLifecycle()
    vm.robot.firmware.collectAsStateWithLifecycle().value // recompose on firmware detection
    val ext = vm.robot.extensionAvailable
    val pitchMax = vm.robot.paramOrDefault("pitchMax").coerceAtLeast(1)
    val rollMax = vm.robot.paramOrDefault("rollMax").coerceAtLeast(1)

    ScreenColumn {
        RobotSideView(snap, if (target == Target.SIM) "SIMULATION" else "COMMANDED STATE PREVIEW", height = 150.dp)

        SectionCard("Locomotion", subtitle = "Current: ${snap.mode.label}") {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Forward trot", Icons.Filled.KeyboardDoubleArrowUp, Modifier.weight(1f), sub = "F", selected = snap.mode == RobotMode.TROT_F) { vm.send(Cmd.TROT_FORWARD) }
                BigCommandButton("Forward crawl", Icons.Filled.KeyboardArrowUp, Modifier.weight(1f), sub = "E", selected = snap.mode == RobotMode.CRAWL_F) { vm.send(Cmd.CRAWL_FORWARD) }
            }
            Spacer(Modifier.height(8.dp))
            BigCommandButton(
                "STOP / HOME", Icons.Filled.StopCircle, Modifier.fillMaxWidth(), sub = "S", color = Bms.Red,
                selected = snap.mode == RobotMode.STAND,
            ) { vm.send(Cmd.STOP) }
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Backward trot", Icons.Filled.KeyboardDoubleArrowDown, Modifier.weight(1f), sub = "B", selected = snap.mode == RobotMode.TROT_B) { vm.send(Cmd.TROT_BACKWARD) }
                BigCommandButton("Backward crawl", Icons.Filled.KeyboardArrowDown, Modifier.weight(1f), sub = "L", selected = snap.mode == RobotMode.CRAWL_B) { vm.send(Cmd.CRAWL_BACKWARD) }
            }
        }

        SectionCard("Body height", subtitle = "J0 = lowest safe height, J255 = highest. The robot rejects unsafe postures.") {
            ValueSlider(
                "Height", snap.heightVal, 0..255, step = settings.heightStep, throttleMs = settings.sliderThrottleMs,
                display = { "J$it" }, onLive = { vm.send(Cmd.height(it)) }, onCommit = { vm.send(Cmd.height(it)) },
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TinyButton("Reset to default") { vm.send(Cmd.height(vm.robot.defaultHeightValue())) }
                TinyButton("Lowest", Bms.Muted) { vm.send(Cmd.height(0)) }
                TinyButton("Highest", Bms.Muted) { vm.send(Cmd.height(255)) }
            }
        }

        SectionCard("Body pitch", subtitle = "G128 = level · range ±$pitchMax° · Q / P step ${vm.robot.paramOrDefault("pitchStep")}°") {
            val gVal = vm.robot.pitchToValue(snap.pitchDeg)
            ValueSlider(
                "Pitch", gVal, 0..255, step = settings.pitchStep, throttleMs = settings.sliderThrottleMs,
                display = { "G$it  %+.1f°".format((it - 128) / 127f * pitchMax) },
                onLive = { vm.send(Cmd.pitch(it)) }, onCommit = { vm.send(Cmd.pitch(it)) },
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Pitch up", Icons.AutoMirrored.Filled.TrendingUp, Modifier.weight(1f), sub = "Q") { vm.send(Cmd.PITCH_UP) }
                BigCommandButton("Level", Icons.Filled.StopCircle, Modifier.weight(1f), sub = "G128", color = Bms.Muted) { vm.send(Cmd.pitch(128)) }
                BigCommandButton("Pitch down", Icons.AutoMirrored.Filled.TrendingDown, Modifier.weight(1f), sub = "P") { vm.send(Cmd.PITCH_DOWN) }
            }
        }

        SectionCard("Body roll", subtitle = "Lean left / right · range ±$rollMax°", accent = Bms.Violet) {
            FirmwareBanner(ext)
            val rVal = vm.robot.rollToValue(snap.rollDeg)
            ValueSlider(
                "Roll", rVal, 0..255, step = settings.pitchStep, throttleMs = settings.sliderThrottleMs, color = Bms.Violet,
                display = { "%+.1f°".format((it - 128) / 127f * rollMax) },
                onLive = { vm.send(Cmd.roll(it)) }, onCommit = { vm.send(Cmd.roll(it)) },
            )
            TinyButton("Center roll", Bms.Violet) { vm.send(Cmd.roll(128)) }
        }
        Text(
            "Values shown are what the app commanded and the robot accepted where it reports back. With legacy firmware the robot gives no feedback.",
            color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
        )
    }
}
