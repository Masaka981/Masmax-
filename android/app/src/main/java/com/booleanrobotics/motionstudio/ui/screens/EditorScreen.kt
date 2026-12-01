package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDownward
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Loop
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Save
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Switch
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import com.booleanrobotics.motionstudio.motion.DEFAULT_CATEGORIES
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.MotionStep
import com.booleanrobotics.motionstudio.motion.StepType
import com.booleanrobotics.motionstudio.motion.TimingMode
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.Legs
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.DurationRow
import com.booleanrobotics.motionstudio.ui.components.FirmwareBanner
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.RobotSideView
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.ValueSlider
import com.booleanrobotics.motionstudio.ui.components.fmtClock
import com.booleanrobotics.motionstudio.ui.components.fmtMs
import com.booleanrobotics.motionstudio.ui.theme.Bms

@Composable
fun EditorScreen(vm: AppViewModel, nav: NavHostController, id: Long, kind: MotionKind) {
    var m by remember { mutableStateOf<Motion?>(null) }
    var dirty by remember { mutableStateOf(false) }
    LaunchedEffect(id) {
        m = if (id != 0L) vm.library.get(id) else Motion(
            name = if (kind == MotionKind.DANCE) "New dance" else "New sequence",
            kind = kind, category = if (kind == MotionKind.DANCE) "Dance" else "General",
        )
    }
    val motion = m
    if (motion == null) { Box(Modifier.padding(24.dp)) { CircularProgressIndicator() }; return }
    fun edit(f: (Motion) -> Motion) { m = f(motion); dirty = true }

    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val player by vm.player.state.collectAsStateWithLifecycle()
    val allMotions by vm.motions.collectAsStateWithLifecycle()
    vm.robot.firmware.collectAsStateWithLifecycle().value
    val play = rememberSafePlay(vm)
    var editing by remember { mutableStateOf<Int?>(null) }
    var adding by remember { mutableStateOf(false) }
    var pickMotion by remember { mutableStateOf(false) }
    val accent = if (motion.kind == MotionKind.DANCE) Bms.Violet else Bms.Cyan
    val nestedDur = { mid: Long -> allMotions.firstOrNull { it.id == mid }?.durationMs() ?: 0L }
    val isThisPlaying = player.playing && player.motionId == motion.id && motion.id != 0L

    fun save(after: () -> Unit = {}) = vm.save(motion) { newId -> m = motion.copy(id = newId); dirty = false; vm.robot.notify("Saved"); after() }

    ScreenColumn {
        PlayerBar(vm)
        SectionCard(
            if (motion.kind == MotionKind.DANCE) "Dance studio" else "${motion.kind.label} editor",
            subtitle = "${motion.steps.size} steps · ${fmtClock(motion.durationMs(nestedDur))}" + if (motion.loop) " · loops" else "",
            accent = accent,
            trailing = { if (dirty) Pill("UNSAVED", Bms.Amber) },
        ) {
            OutlinedTextField(motion.name, { v -> edit { it.copy(name = v) } }, label = { Text("Name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(motion.description, { v -> edit { it.copy(description = v) } }, label = { Text("Description") }, modifier = Modifier.fillMaxWidth())
            Row(Modifier.horizontalScroll(rememberScrollState()).padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                (DEFAULT_CATEGORIES + listOf(motion.category)).distinct().forEach { c ->
                    FilterChip(selected = motion.category == c, onClick = { edit { it.copy(category = c) } }, label = { Text(c) })
                }
            }
            if (motion.usesExtension) FirmwareBanner(vm.robot.extensionAvailable, text = "Some steps need firmware 2.x")
        }

        SectionCard("Timing", accent = accent) {
            SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                TimingMode.entries.forEachIndexed { i, t ->
                    SegmentedButton(
                        selected = motion.timingMode == t, onClick = { edit { it.copy(timingMode = t) } },
                        shape = SegmentedButtonDefaults.itemShape(i, TimingMode.entries.size),
                    ) { Text(t.label, fontSize = 12.sp) }
                }
            }
            Spacer(Modifier.height(6.dp))
            if (motion.timingMode == TimingMode.GLOBAL) {
                DurationRow("Transition (all steps)", motion.globalTransitionMs) { v -> edit { it.copy(globalTransitionMs = v) } }
                DurationRow("Hold (all steps)", motion.globalHoldMs) { v -> edit { it.copy(globalHoldMs = v) } }
            } else Text("Each step uses its own transition and hold time. Tap a step to edit it.", color = Bms.Muted, fontSize = 12.sp)
            ValueSlider("Repeat whole routine", motion.repeat, 1..50, display = { "$it ×" }, onCommit = { v -> edit { it.copy(repeat = v) } })
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Filled.Loop, null, tint = Bms.Muted); Spacer(Modifier.width(8.dp))
                Text("Loop until stopped", color = Bms.Text, modifier = Modifier.weight(1f))
                Switch(motion.loop, { v -> edit { it.copy(loop = v) } })
            }
        }

        // ---- visual timeline
        SectionCard("Timeline", subtitle = "Block width = step duration · ▲ transition ▮ hold", accent = accent) {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(3.dp)) {
                motion.steps.forEachIndexed { i, s0 ->
                    val s = motion.effective(s0)
                    val dur = when (s.type) { StepType.MOTION -> nestedDur(s.motionId) + s.holdMs; else -> (s.transitionMs + s.holdMs).toLong() } * s.repeat.coerceAtLeast(1)
                    val w = (dur / 25f).coerceIn(44f, 260f).dp
                    val col = stepColor(s0)
                    val active = isThisPlaying && player.stepIndex == i
                    Column(
                        Modifier.width(w).height(64.dp).clip(RoundedCornerShape(8.dp))
                            .background(col.copy(alpha = if (active) 0.55f else 0.18f))
                            .border(if (active) 2.dp else 1.dp, if (active) Color.White else col.copy(alpha = 0.6f), RoundedCornerShape(8.dp))
                            .clickable { editing = i }.padding(6.dp),
                    ) {
                        Text("${i + 1}", fontSize = 10.sp, color = Bms.Muted, fontFamily = Bms.Mono)
                        Text(s0.title { vm.motionName(it) }, fontSize = 11.sp, color = Bms.Text, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    }
                }
                if (motion.steps.isEmpty()) Text("Empty — add steps below.", color = Bms.Muted)
            }
        }

        RobotSideView(snap, "PREVIEW", height = 130.dp)

        // ---- step list
        SectionCard("Steps", accent = accent) {
            motion.steps.forEachIndexed { i, s0 ->
                val s = motion.effective(s0)
                val active = isThisPlaying && player.stepIndex == i
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(8.dp))
                        .background(if (active) accent.copy(alpha = 0.15f) else Color.Transparent)
                        .clickable { editing = i }.padding(vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("${i + 1}".padStart(2), fontFamily = Bms.Mono, color = Bms.Muted, modifier = Modifier.width(26.dp))
                    Column(Modifier.weight(1f)) {
                        Text(s0.title { vm.motionName(it) }, color = Bms.Text, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(
                            buildString {
                                if (s.type != StepType.MOTION) append("▲ ${fmtMs(s.transitionMs)}  ")
                                append("▮ ${fmtMs(s.holdMs)}")
                                if (s0.repeat > 1) append("  ×${s0.repeat}")
                                if (s0.note.isNotBlank()) append("  · ${s0.note}")
                            },
                            color = Bms.Muted, fontSize = 11.sp, fontFamily = Bms.Mono,
                        )
                    }
                    IconButton(onClick = { edit { it.copy(steps = it.steps.move(i, i - 1)) } }, enabled = i > 0) { Icon(Icons.Filled.ArrowUpward, "up") }
                    IconButton(onClick = { edit { it.copy(steps = it.steps.move(i, i + 1)) } }, enabled = i < motion.steps.size - 1) { Icon(Icons.Filled.ArrowDownward, "down") }
                    IconButton(onClick = { edit { it.copy(steps = it.steps.toMutableList().apply { add(i + 1, s0) }) } }) { Icon(Icons.Filled.ContentCopy, "duplicate") }
                    IconButton(onClick = { edit { it.copy(steps = it.steps.filterIndexed { j, _ -> j != i }) } }) { Icon(Icons.Filled.Delete, "delete", tint = Bms.Red) }
                }
            }
            Spacer(Modifier.height(8.dp))
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { adding = true }) { Text("+ Command") }
                OutlinedButton(onClick = { pickMotion = true }) { Text("+ Saved motion") }
                OutlinedButton(onClick = { edit { it.copy(steps = it.steps + MotionStep(type = StepType.WAIT, holdMs = 1000)) } }) { Text("+ Wait") }
            }
        }

        if (motion.kind == MotionKind.DANCE) SectionCard("Dance blocks", subtitle = "Tap to append a ready-made move", accent = Bms.Violet) {
            DanceBlocks(vm) { steps -> edit { it.copy(steps = it.steps + steps) } }
        }

        // ---- transport
        SectionCard("Playback", accent = Bms.Green) {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { save() }) { Icon(Icons.Filled.Save, null); Spacer(Modifier.width(4.dp)); Text("Save") }
                Button(onClick = { play(motion, false) }, enabled = motion.steps.isNotEmpty()) { Icon(Icons.Filled.PlayArrow, null); Text("Play") }
                OutlinedButton(onClick = { play(motion, true) }, enabled = motion.steps.isNotEmpty()) { Icon(Icons.Filled.Visibility, null); Spacer(Modifier.width(4.dp)); Text("Preview") }
                if (player.playing) OutlinedButton(onClick = { vm.player.stop() }) { Text("Stop", color = Bms.Red) }
            }
            Text(
                "Play runs on the connected robot (or simulator). Preview only animates the on-screen model. " +
                    "Music sync is not available yet: timing is accurate to roughly ±50 ms over Bluetooth.",
                color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
            )
        }
    }

    editing?.let { idx ->
        motion.steps.getOrNull(idx)?.let { step ->
            StepDialog(vm, step, motion.timingMode == TimingMode.GLOBAL, allMotions.filter { it.id != motion.id }, onDismiss = { editing = null }) { updated ->
                edit { it.copy(steps = it.steps.toMutableList().apply { set(idx, updated) }) }
            }
        }
    }
    if (adding) AddCommandDialog(vm, onDismiss = { adding = false }) { cmds ->
        edit { mm -> mm.copy(steps = mm.steps + cmds.map { c -> MotionStep(command = c, label = Cmd.describe(c), transitionMs = 300, holdMs = 700) }) }
    }
    if (pickMotion) MotionPicker(allMotions.filter { it.id != motion.id }, onDismiss = { pickMotion = false }) { picked ->
        edit { it.copy(steps = it.steps + MotionStep(type = StepType.MOTION, motionId = picked.id, holdMs = 0)) }
    }
}

private fun <T> List<T>.move(from: Int, to: Int): List<T> {
    if (to !in indices || from !in indices) return this
    val l = toMutableList(); val x = l.removeAt(from); l.add(to, x); return l
}

private fun stepColor(s: MotionStep): Color = when (s.type) {
    StepType.WAIT -> Bms.Muted
    StepType.MOTION -> Bms.Green
    StepType.COMMAND -> {
        val c = s.commands.firstOrNull() ?: ""
        when {
            c in setOf("F", "B", "E", "L", "S") -> Bms.Cyan
            c.startsWith("J") || c.startsWith("G") || c == "Q" || c == "P" || c.startsWith("\$ROLL") -> Bms.Front
            c.startsWith("\$LEG") || c.startsWith("\$JNT") || c.startsWith("\$NEUTRAL") -> Bms.Rear
            c == "M" -> Bms.Red
            else -> Bms.Amber
        }
    }
}

// --------------------------------------------------------------------------- dialogs

@Composable
private fun StepDialog(
    vm: AppViewModel,
    step: MotionStep,
    global: Boolean,
    motions: List<Motion>,
    onDismiss: () -> Unit,
    onSave: (MotionStep) -> Unit,
) {
    var s by remember { mutableStateOf(step) }
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = Bms.PanelHi,
        title = { Text("Edit step") },
        text = {
            Column(Modifier.heightIn(max = 520.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                when (s.type) {
                    StepType.COMMAND -> {
                        OutlinedTextField(
                            s.command, { s = s.copy(command = it) }, label = { Text("Command(s) — separate with ;") },
                            modifier = Modifier.fillMaxWidth(), textStyle = MaterialTheme.typography.bodyMedium.copy(fontFamily = Bms.Mono),
                        )
                        Text(s.commands.joinToString(" + ") { Cmd.describe(it) }, color = Bms.Cyan, fontSize = 12.sp)
                        if (s.commands.any { Cmd.isExtension(it) } && !vm.robot.extensionAvailable) Text("Needs firmware 2.x — preview only on this robot.", color = Bms.Violet, fontSize = 12.sp)
                    }
                    StepType.MOTION -> {
                        Text("Plays: ${vm.motionName(s.motionId) ?: "missing"}", color = Bms.Text)
                        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            motions.forEach { mm -> FilterChip(selected = s.motionId == mm.id, onClick = { s = s.copy(motionId = mm.id) }, label = { Text(mm.name) }) }
                        }
                    }
                    StepType.WAIT -> Text("Pause — the robot keeps its current state.", color = Bms.Muted)
                }
                OutlinedTextField(s.label, { s = s.copy(label = it) }, label = { Text("Label (optional)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (global) Text("Global timing is on: transition and hold come from the routine settings.", color = Bms.Amber, fontSize = 12.sp)
                else {
                    if (s.type != StepType.MOTION) DurationRow("Transition", s.transitionMs) { s = s.copy(transitionMs = it) }
                    DurationRow(if (s.type == StepType.MOTION) "Hold after" else "Hold", s.holdMs) { s = s.copy(holdMs = it) }
                }
                ValueSlider("Repeat step", s.repeat, 1..30, display = { "$it ×" }, onCommit = { s = s.copy(repeat = it) })
                OutlinedTextField(s.note, { s = s.copy(note = it) }, label = { Text("Note") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { TextButton(onClick = { onSave(s); onDismiss() }) { Text("Done") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun MotionPicker(motions: List<Motion>, onDismiss: () -> Unit, onPick: (Motion) -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = Bms.PanelHi,
        title = { Text("Add saved motion") },
        text = {
            Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState())) {
                if (motions.isEmpty()) Text("No other saved motions yet.", color = Bms.Muted)
                motions.forEach { mm ->
                    Row(Modifier.fillMaxWidth().clickable { onPick(mm); onDismiss() }.padding(vertical = 10.dp)) {
                        Column(Modifier.weight(1f)) {
                            Text(mm.name, color = Bms.Text)
                            Text("${mm.kind.label} · ${mm.steps.size} steps · ${fmtClock(mm.durationMs())}", color = Bms.Muted, fontSize = 11.sp)
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AddCommandDialog(vm: AppViewModel, onDismiss: () -> Unit, onAdd: (List<String>) -> Unit) {
    var height by remember { mutableIntStateOf(vm.robot.model.heightVal) }
    var pitch by remember { mutableIntStateOf(128) }
    var roll by remember { mutableIntStateOf(128) }
    var legMask by remember { mutableIntStateOf(Legs.DIAG_A) }
    var lift by remember { mutableIntStateOf(25) }
    var legX by remember { mutableIntStateOf(0) }
    var nz by remember { mutableIntStateOf(90) }
    var raw by remember { mutableStateOf("") }
    fun add(vararg c: String) { onAdd(c.toList()); onDismiss() }

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = Bms.PanelHi,
        title = { Text("Add command step") },
        text = {
            Column(Modifier.heightIn(max = 540.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Label("Locomotion")
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(Cmd.TROT_FORWARD, Cmd.TROT_BACKWARD, Cmd.CRAWL_FORWARD, Cmd.CRAWL_BACKWARD, Cmd.STOP).forEach { c ->
                        AssistChip(onClick = { add(c) }, label = { Text(Cmd.describe(c)) })
                    }
                }
                Label("Posture")
                ValueSlider("Height", height, 0..255, display = { "J$it" }, onCommit = { height = it })
                TextButton(onClick = { add(Cmd.height(height)) }) { Text("Add height J$height") }
                ValueSlider("Pitch", pitch, 0..255, display = { "G$it" }, onCommit = { pitch = it })
                Row {
                    TextButton(onClick = { add(Cmd.pitch(pitch)) }) { Text("Add pitch G$pitch") }
                    TextButton(onClick = { add(Cmd.PITCH_UP) }) { Text("Q") }
                    TextButton(onClick = { add(Cmd.PITCH_DOWN) }) { Text("P") }
                }
                ValueSlider("Roll (fw 2.x)", roll, 0..255, display = { "$it" }, color = Bms.Violet, onCommit = { roll = it })
                TextButton(onClick = { add(Cmd.roll(roll)) }) { Text("Add roll $roll") }
                Label("Legs (fw 2.x)")
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(Legs.bit(0), Legs.bit(1), Legs.bit(2), Legs.bit(3), Legs.DIAG_A, Legs.DIAG_B, Legs.FRONT, Legs.REAR, Legs.ALL).forEach { mk ->
                        FilterChip(selected = legMask == mk, onClick = { legMask = mk }, label = { Text(Legs.maskName(mk), fontSize = 11.sp) })
                    }
                }
                ValueSlider("Lift", lift, 0..60, step = 5, display = { "$it mm" }, onCommit = { lift = it })
                ValueSlider("Foot X", legX, -40..40, step = 5, display = { "%+d mm".format(it) }, onCommit = { legX = it })
                Row {
                    TextButton(onClick = { add(Cmd.leg(legMask, legX, lift, 300)) }) { Text("Add foot move") }
                    TextButton(onClick = { add(Cmd.leg(legMask, 0, 0, 300)) }) { Text("Lower") }
                    TextButton(onClick = { add(Cmd.neutral(300)) }) { Text("All neutral") }
                }
                Label("Nozzle & pump")
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    AssistChip(onClick = { add(Cmd.NOZZLE_UP) }, label = { Text("Nozzle up H") })
                    AssistChip(onClick = { add(Cmd.NOZZLE_DOWN) }, label = { Text("Nozzle down K") })
                    AssistChip(onClick = { add(Cmd.NOZZLE_HOLD) }, label = { Text("Hold") })
                    AssistChip(onClick = { add(Cmd.sweep(true)) }, label = { Text("Sweep on") })
                    AssistChip(onClick = { add(Cmd.sweep(false)) }, label = { Text("Sweep off") })
                    AssistChip(onClick = { add(Cmd.PUMP_OFF) }, label = { Text("Pump OFF") })
                    AssistChip(onClick = { add(Cmd.PUMP_ON) }, label = { Text("PUMP ON ⚠", color = Bms.Red) })
                }
                ValueSlider("Nozzle angle", nz, 0..180, step = 5, display = { "$it°" }, color = Bms.Amber, onCommit = { nz = it })
                TextButton(onClick = { add(Cmd.nozzle(nz)) }) { Text("Add nozzle $nz°") }
                Label("Custom")
                OutlinedTextField(raw, { raw = it }, singleLine = true, placeholder = { Text("e.g. J120;G140") }, modifier = Modifier.fillMaxWidth())
                TextButton(onClick = { if (raw.isNotBlank()) add(raw.trim()) }) { Text("Add custom") }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
}

@Composable
private fun Label(t: String) = Text(t.uppercase(), color = Bms.Muted, fontSize = 11.sp, letterSpacing = 1.sp, modifier = Modifier.padding(top = 6.dp))

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DanceBlocks(vm: AppViewModel, onAdd: (List<MotionStep>) -> Unit) {
    val home = vm.robot.defaultHeightValue()
    fun st(cmd: String, tr: Int = 300, hold: Int = 300, label: String = "") =
        MotionStep(command = cmd, label = label.ifEmpty { Cmd.describe(cmd) }, transitionMs = tr, holdMs = hold)
    val blocks: List<Pair<String, List<MotionStep>>> = listOf(
        "Nod" to listOf(st(Cmd.pitch(200)), st(Cmd.pitch(56)), st(Cmd.pitch(128))),
        "Bounce" to listOf(st(Cmd.height((home - 70).coerceAtLeast(0)), 250, 150), st(Cmd.height((home + 70).coerceAtMost(255)), 250, 150), st(Cmd.height(home))),
        "Sway (fw2)" to listOf(st(Cmd.roll(40), 400), st(Cmd.roll(216), 400), st(Cmd.roll(128), 300)),
        "Step on spot (fw2)" to listOf(
            st(Cmd.leg(Legs.DIAG_A, 0, 25, 200), 200, 100), st(Cmd.leg(Legs.DIAG_A, 0, 0, 200), 200, 100),
            st(Cmd.leg(Legs.DIAG_B, 0, 25, 200), 200, 100), st(Cmd.leg(Legs.DIAG_B, 0, 0, 200), 200, 100),
        ),
        "Wave paw (fw2)" to listOf(
            st(Cmd.leg(Legs.bit(Legs.FL), 20, 35, 300), 300, 150), st(Cmd.leg(Legs.bit(Legs.FL), -5, 35, 250), 250, 100),
            st(Cmd.leg(Legs.bit(Legs.FL), 20, 35, 250), 250, 100), st(Cmd.leg(Legs.bit(Legs.FL), 0, 0, 300), 300, 200),
        ),
        "Bow" to listOf(st(Cmd.pitch(30), 500, 700), st(Cmd.pitch(128), 500, 300)),
        "Trot burst" to listOf(st(Cmd.TROT_FORWARD, 0, 1500), st(Cmd.STOP, 0, 500)),
        "Moonwalk" to listOf(st(Cmd.CRAWL_BACKWARD, 0, 2000), st(Cmd.STOP, 0, 400)),
        "Nozzle flourish" to listOf(st(Cmd.NOZZLE_UP, 0, 600), st(Cmd.NOZZLE_DOWN, 0, 600)),
    )
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        blocks.forEach { (name, steps) -> AssistChip(onClick = { onAdd(steps) }, label = { Text(name) }) }
    }
}
