package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import com.booleanrobotics.motionstudio.motion.DEFAULT_CATEGORIES
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.MotionRecorder
import com.booleanrobotics.motionstudio.motion.RecStatus
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.Routes
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.fmtClock
import com.booleanrobotics.motionstudio.ui.go
import com.booleanrobotics.motionstudio.ui.theme.Bms
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState

@Composable
fun RecorderScreen(vm: AppViewModel, nav: NavHostController) {
    val rec by vm.recorder.state.collectAsStateWithLifecycle()
    var name by rememberSaveable { mutableStateOf("") }
    var desc by rememberSaveable { mutableStateOf("") }
    var category by rememberSaveable { mutableStateOf("General") }
    var compact by rememberSaveable { mutableStateOf(true) }

    ScreenColumn {
        SectionCard("Motion recorder", subtitle = "Records the real commands you send from ANY screen, with timing", accent = Bms.Red) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Filled.FiberManualRecord, null, tint = when (rec.status) { RecStatus.RECORDING -> Bms.Red; RecStatus.PAUSED -> Bms.Amber; else -> Bms.Muted })
                Spacer(Modifier.width(8.dp))
                Text(fmtClock(rec.elapsedMs), fontFamily = Bms.Mono, fontSize = 34.sp, fontWeight = FontWeight.Bold, color = Bms.Text)
                Spacer(Modifier.weight(1f))
                Text("${rec.events.size} cmds", color = Bms.Muted, fontFamily = Bms.Mono)
            }
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                when (rec.status) {
                    RecStatus.IDLE, RecStatus.STOPPED -> BigCommandButton("Start", Icons.Filled.FiberManualRecord, Modifier.weight(1f), color = Bms.Red) {
                        vm.recorder.start()
                    }
                    RecStatus.RECORDING -> BigCommandButton("Pause", Icons.Filled.Pause, Modifier.weight(1f), color = Bms.Amber) { vm.recorder.pause() }
                    RecStatus.PAUSED -> BigCommandButton("Resume", Icons.Filled.PlayArrow, Modifier.weight(1f), color = Bms.Green) { vm.recorder.resume() }
                }
                BigCommandButton(
                    "Stop", Icons.Filled.Stop, Modifier.weight(1f),
                    enabled = rec.status == RecStatus.RECORDING || rec.status == RecStatus.PAUSED,
                ) { vm.recorder.stop() }
            }
            if (rec.status == RecStatus.RECORDING || rec.status == RecStatus.PAUSED) {
                Spacer(Modifier.height(8.dp))
                Text("Now drive, adjust posture, train legs or aim the nozzle — every command is captured.", color = Bms.Muted, style = MaterialTheme.typography.bodySmall)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { nav.go(Routes.DRIVE) }) { Text("Drive") }
                    OutlinedButton(onClick = { nav.go(Routes.TRAIN) }) { Text("Train") }
                    OutlinedButton(onClick = { nav.go(Routes.FIRE) }) { Text("Fire") }
                }
            }
        }

        if (rec.events.isNotEmpty()) SectionCard("Captured commands") {
            rec.events.forEachIndexed { i, e ->
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text(fmtClock(e.atMs), fontFamily = Bms.Mono, fontSize = 12.sp, color = Bms.Muted, modifier = Modifier.width(70.dp))
                    Text(Cmd.describe(e.command), color = Bms.Text, modifier = Modifier.weight(1f), fontSize = 14.sp)
                    Text(e.command, fontFamily = Bms.Mono, fontSize = 11.sp, color = Bms.Cyan)
                    if (rec.status == RecStatus.STOPPED) IconButton(onClick = { vm.recorder.removeEvent(i) }) { Icon(Icons.Filled.Close, "remove", tint = Bms.Muted) }
                }
            }
        }

        if (rec.status == RecStatus.STOPPED && rec.events.isNotEmpty()) SectionCard("Save movement", accent = Bms.Green) {
            OutlinedTextField(name, { name = it }, label = { Text("Motion name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(desc, { desc = it }, label = { Text("Description") }, modifier = Modifier.fillMaxWidth())
            Row(Modifier.horizontalScroll(rememberScrollState()).padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                DEFAULT_CATEGORIES.forEach { c -> FilterChip(selected = category == c, onClick = { category = c }, label = { Text(c) }) }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Compact slider moves", color = Bms.Text)
                    Text("Merge slider bursts into one step with a transition time", color = Bms.Muted, fontSize = 12.sp)
                }
                Switch(compact, { compact = it })
            }
            val steps = MotionRecorder.toSteps(rec.events, rec.elapsedMs, compact)
            Text("${steps.size} steps · ${fmtClock(Motion(steps = steps).durationMs())}", color = Bms.Muted, fontFamily = Bms.Mono, fontSize = 12.sp)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    vm.saveRecording(name.ifBlank { "Recording ${System.currentTimeMillis() % 100000}" }, desc, category, compact) { id ->
                        name = ""; desc = ""
                        nav.go(Routes.editor(id, MotionKind.RECORDING))
                    }
                }) { Text("Save & edit") }
                OutlinedButton(onClick = { vm.player.play(Motion(name = "Unsaved recording", steps = steps), preview = true) }) { Text("Preview") }
                OutlinedButton(onClick = { vm.recorder.discard() }) { Text("Discard") }
            }
        }
        PlayerBar(vm)
    }
}
