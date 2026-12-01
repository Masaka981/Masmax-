package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDownward
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.CenterFocusStrong
import androidx.compose.material.icons.filled.East
import androidx.compose.material.icons.filled.West
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Button
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.MotionStep
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.Legs
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.ConfirmDialog
import com.booleanrobotics.motionstudio.ui.components.DurationRow
import com.booleanrobotics.motionstudio.ui.components.FirmwareBanner
import com.booleanrobotics.motionstudio.ui.components.RobotSideView
import com.booleanrobotics.motionstudio.ui.components.RobotTopView
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.ValueSlider
import com.booleanrobotics.motionstudio.ui.theme.Bms
import kotlin.math.roundToInt

private val GROUPS = listOf(
    Legs.DIAG_A to "Diagonal A\nFL + BR",
    Legs.DIAG_B to "Diagonal B\nFR + BL",
    Legs.FRONT to "Front legs",
    Legs.REAR to "Rear legs",
    Legs.ALL to "All legs",
)

@Composable
fun TrainingScreen(vm: AppViewModel) {
    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val settings by vm.settings.state.collectAsStateWithLifecycle()
    vm.robot.firmware.collectAsStateWithLifecycle().value
    val ext = vm.robot.extensionAvailable

    var tab by rememberSaveable { mutableIntStateOf(0) }
    var mask by rememberSaveable { mutableIntStateOf(Legs.bit(Legs.FL)) }
    var lift by rememberSaveable { mutableIntStateOf(25) }
    var stride by rememberSaveable { mutableIntStateOf(20) }
    var transition by rememberSaveable { mutableIntStateOf(400) }
    var hold by rememberSaveable { mutableIntStateOf(500) }
    var cycles by rememberSaveable { mutableIntStateOf(4) }
    var pending by remember { mutableStateOf<Pair<String, () -> Unit>?>(null) }

    /** Run [cmd] after checking how many feet would leave the ground. */
    fun guarded(cmd: String, newLiftForMask: Float?) {
        val lifted = (0..3).count { l ->
            val inMask = mask and Legs.bit(l) != 0
            val z = if (inMask && newLiftForMask != null) newLiftForMask else snap.legOffsets.getOrNull(l)?.second ?: 0f
            z > 0.5f
        }
        if (lifted >= 2 && settings.confirmUnstable) {
            pending = "Only ${4 - lifted} feet will stay on the ground. The robot can tip over unless it is supported. Continue?" to { vm.send(cmd) }
        } else vm.send(cmd)
    }

    val firstLeg = Legs.legsIn(mask).firstOrNull() ?: 0
    val curX = snap.legOffsets.getOrNull(firstLeg)?.first?.roundToInt() ?: 0
    val curZ = snap.legOffsets.getOrNull(firstLeg)?.second?.roundToInt() ?: 0

    ScreenColumn {
        FirmwareBanner(ext, text = "Leg and joint training needs BOOLEAN-DOG firmware 2.x")
        RobotTopView(snap, mask, height = 200.dp) { leg ->
            mask = if (tab == 0) Legs.bit(leg) else mask xor Legs.bit(leg)
        }
        Text(
            "Selected: ${Legs.maskName(mask)}  ·  tap legs to ${if (tab == 0) "select" else "add/remove"}",
            color = Bms.Muted, fontSize = 12.sp,
        )
        TabRow(selectedTabIndex = tab, containerColor = Bms.Panel) {
            listOf("Legs", "Groups", "Joints").forEachIndexed { i, t ->
                Tab(selected = tab == i, onClick = { tab = i }, text = { Text(t) })
            }
        }

        when (tab) {
            0, 1 -> {
                if (tab == 1) SectionCard("Leg group") {
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        GROUPS.forEach { (m, name) ->
                            FilterChip(selected = mask == m, onClick = { mask = m }, label = { Text(name, fontSize = 12.sp) })
                        }
                    }
                } else SectionCard("Leg") {
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        (0..3).forEach { l ->
                            FilterChip(selected = mask == Legs.bit(l), onClick = { mask = Legs.bit(l) }, label = { Text(Legs.NAMES[l]) })
                        }
                    }
                }
                SectionCard(
                    "Foot moves · ${Legs.maskName(mask)}",
                    subtitle = "Uses the robot's inverse kinematics (\$LEG). Target now: x=$curX mm, lift=$curZ mm",
                    accent = if (mask and Legs.REAR != 0 && mask and Legs.FRONT == 0) Bms.Rear else Bms.Front,
                ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BigCommandButton("Lift", Icons.Filled.ArrowUpward, Modifier.weight(1f), sub = "$lift mm", color = Bms.Amber) {
                            guarded(Cmd.leg(mask, curX, lift, transition), lift.toFloat())
                        }
                        BigCommandButton("Lower", Icons.Filled.ArrowDownward, Modifier.weight(1f), sub = "0 mm") {
                            guarded(Cmd.leg(mask, curX, 0, transition), 0f)
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        BigCommandButton("Backward", Icons.Filled.West, Modifier.weight(1f), sub = "-$stride mm") {
                            guarded(Cmd.leg(mask, -stride, curZ, transition), curZ.toFloat())
                        }
                        BigCommandButton("Neutral", Icons.Filled.CenterFocusStrong, Modifier.weight(1f), color = Bms.Muted) {
                            vm.send(Cmd.leg(mask, 0, 0, transition)); vm.send(Cmd.joint(mask, 0, 0, transition))
                        }
                        BigCommandButton("Forward", Icons.Filled.East, Modifier.weight(1f), sub = "+$stride mm") {
                            guarded(Cmd.leg(mask, stride, curZ, transition), curZ.toFloat())
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    ValueSlider("Lift height", lift, 0..60, step = 5, display = { "$it mm" }, onCommit = { lift = it })
                    ValueSlider("Stride", stride, 0..50, step = 5, display = { "$it mm" }, onCommit = { stride = it })
                    DurationRow("Transition", transition, max = 5000) { transition = it }
                    if (Legs.legsIn(mask).size == 1) Text(
                        "Lifting one leg leaves 3 feet down. Shift the body (pitch/roll) away from that leg first for best balance.",
                        color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
                    )
                }
                if (tab == 1) SectionCard("Alternate diagonals", subtitle = "Lift A · lower A · lift B · lower B — trot-like stepping on the spot", accent = Bms.Violet) {
                    ValueSlider("Cycles", cycles, 1..20, display = { "$it ×" }, onCommit = { cycles = it })
                    DurationRow("Transition", transition, max = 5000) { transition = it }
                    DurationRow("Hold", hold, max = 5000) { hold = it }
                    Spacer(Modifier.height(6.dp))
                    val routine = alternateDiagonals(lift, transition, hold, cycles)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            pending = "Alternating diagonals lifts two legs at a time. Support the robot or make sure it can balance. Continue?" to { vm.player.play(routine) }
                        }) { Text("Run") }
                        OutlinedButton(onClick = { vm.player.play(routine, preview = true) }) { Text("Preview") }
                        OutlinedButton(onClick = { vm.save(routine) { vm.robot.notify("Saved \"${routine.name}\" to the library") } }) { Text("Save") }
                    }
                }
            }
            2 -> JointPanel(vm, mask, transition) { mask = it }
        }

        SectionCard("Joint readout", subtitle = "Servo angles being commanded (after offsets & limits)") {
            (0..3).forEach { l ->
                Row(Modifier.fillMaxWidth().padding(vertical = 2.dp)) {
                    Text(Legs.LONG_NAMES[l], color = if (l < 2) Bms.Front else Bms.Rear, modifier = Modifier.weight(1f), fontSize = 13.sp)
                    Text("hip %3.0f°".format(snap.servo.getOrElse(l * 2) { 0f }), fontFamily = Bms.Mono, color = Bms.Text, modifier = Modifier.weight(1f))
                    Text("knee %3.0f°".format(snap.servo.getOrElse(l * 2 + 1) { 0f }), fontFamily = Bms.Mono, color = Bms.Text, modifier = Modifier.weight(1f))
                }
            }
        }
        RobotSideView(snap, "SIDE VIEW", height = 140.dp)
        Text("Tip: start the Recorder first to capture these moves as a reusable motion.", color = Bms.Muted, style = MaterialTheme.typography.bodySmall)
    }

    pending?.let { (text, action) ->
        ConfirmDialog("Possibly unstable move", text, onDismiss = { pending = null }, onConfirm = action)
    }
}

private fun alternateDiagonals(lift: Int, transition: Int, hold: Int, cycles: Int): Motion {
    fun step(cmd: String) = MotionStep(command = cmd, label = Cmd.describe(cmd), transitionMs = transition, holdMs = hold)
    val one = listOf(
        step(Cmd.leg(Legs.DIAG_A, 0, lift, transition)),
        step(Cmd.leg(Legs.DIAG_A, 0, 0, transition)),
        step(Cmd.leg(Legs.DIAG_B, 0, lift, transition)),
        step(Cmd.leg(Legs.DIAG_B, 0, 0, transition)),
    )
    return Motion(
        name = "Alternate diagonals ×$cycles", category = "Training", kind = MotionKind.SEQUENCE,
        description = "Generated in Diagonal training: lift $lift mm", repeat = cycles, steps = one,
    )
}

@Composable
private fun JointPanel(vm: AppViewModel, selectedMask: Int, transition: Int, setMask: (Int) -> Unit) {
    var target by rememberSaveable { mutableIntStateOf(0) } // 0 individual, else a group mask
    val mask = if (target == 0) selectedMask else target
    val deltas = remember { mutableStateMapOf<Int, Pair<Int, Int>>() }
    val (dh, dk) = deltas[mask] ?: (0 to 0)
    var stepDeg by rememberSaveable { mutableIntStateOf(5) }

    fun apply(h: Int, k: Int) {
        val hh = h.coerceIn(-45, 45); val kk = k.coerceIn(-45, 45)
        deltas[mask] = hh to kk
        vm.send(Cmd.joint(mask, hh, kk, transition))
    }

    SectionCard("Joint target", subtitle = "Joint moves are added on top of the IK standing pose (\$JNT)") {
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            FilterChip(selected = target == 0, onClick = { target = 0 }, label = { Text("Individual (${Legs.maskName(selectedMask)})", fontSize = 12.sp) })
            listOf(Legs.ALL to "All", Legs.FRONT to "Front", Legs.REAR to "Rear", Legs.DIAG_A to "Diagonal A", Legs.DIAG_B to "Diagonal B").forEach { (m, n) ->
                FilterChip(selected = target == m, onClick = { target = m; setMask(m) }, label = { Text(n, fontSize = 12.sp) })
            }
        }
    }
    SectionCard("Hip · ${Legs.maskName(mask)}", subtitle = "Swings the thigh forward / backward", accent = Bms.Front) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            BigCommandButton("Hip back", Icons.Filled.West, Modifier.weight(1f), sub = "-$stepDeg°") { apply(dh - stepDeg, dk) }
            BigCommandButton("Hip fwd", Icons.Filled.East, Modifier.weight(1f), sub = "+$stepDeg°") { apply(dh + stepDeg, dk) }
        }
        ValueSlider("Hip offset", dh, -45..45, step = stepDeg, display = { "%+d°".format(it) }, onCommit = { apply(it, dk) })
    }
    SectionCard("Knee · ${Legs.maskName(mask)}", subtitle = "Bends / straightens the knee", accent = Bms.Rear) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            BigCommandButton("Knee lift", Icons.Filled.ArrowUpward, Modifier.weight(1f), sub = "bend more", color = Bms.Amber) { apply(dh, dk - stepDeg) }
            BigCommandButton("Knee lower", Icons.Filled.ArrowDownward, Modifier.weight(1f), sub = "straighten") { apply(dh, dk + stepDeg) }
        }
        ValueSlider("Knee offset", dk, -45..45, step = stepDeg, display = { "%+d°".format(it) }, onCommit = { apply(dh, it) })
    }
    SectionCard("Options") {
        ValueSlider("Nudge step", stepDeg, 1..15, display = { "$it°" }, onCommit = { stepDeg = it })
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { apply(0, 0) }) { Text("Reset joints") }
            OutlinedButton(onClick = { deltas.clear(); vm.send(Cmd.neutral(transition)) }) { Text("All legs neutral") }
        }
        Column { Text("Servo limits from Robot Parameters always apply.", color = Bms.Muted, fontSize = 12.sp) }
    }
}
