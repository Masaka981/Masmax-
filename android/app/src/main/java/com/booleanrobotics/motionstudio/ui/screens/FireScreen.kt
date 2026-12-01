package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDownward
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.PanTool
import androidx.compose.material.icons.filled.SyncAlt
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.ConfirmDialog
import com.booleanrobotics.motionstudio.ui.components.FirmwareBanner
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.RobotSideView
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.ValueSlider
import com.booleanrobotics.motionstudio.ui.theme.Bms

@Composable
fun FireScreen(vm: AppViewModel) {
    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val status by vm.robot.robotStatus.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    vm.robot.firmware.collectAsStateWithLifecycle().value
    val ext = vm.robot.extensionAvailable
    var confirmPump by remember { mutableStateOf(false) }
    val pumpOn = status?.pump ?: snap.pump
    val nzMode = vm.robot.paramOrDefault("nzMode")

    ScreenColumn {
        RobotSideView(snap, if (target == Target.SIM) "SIMULATION" else "COMMANDED STATE PREVIEW", height = 140.dp)

        SectionCard("Pump", subtitle = "Relay-controlled water pump", accent = Bms.Red) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Pump state", color = Bms.Muted, modifier = Modifier.weight(1f))
                Pill(if (pumpOn) "PUMP ON" else "PUMP OFF", if (pumpOn) Bms.Red else Bms.Green, filled = pumpOn)
            }
            if (status == null) Text("State shown is the last command sent (legacy firmware gives no feedback).", color = Bms.Muted, style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(10.dp))
            Button(
                onClick = { vm.send(Cmd.PUMP_OFF) },
                modifier = Modifier.fillMaxWidth().height(64.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Bms.Green, contentColor = Color.Black),
            ) { Text("PUMP OFF  (n)", fontWeight = FontWeight.Black, fontSize = 18.sp) }
            Spacer(Modifier.height(8.dp))
            OutlinedButton(onClick = { confirmPump = true }, modifier = Modifier.fillMaxWidth()) {
                Text("Pump ON (M) — requires confirmation", color = Bms.Red)
            }
            val maxS = vm.robot.paramOrDefault("pumpMaxS")
            Text(
                if (maxS > 0) "Robot turns the pump off automatically after $maxS s." else "No automatic pump time-out set (Robot Parameters → Safety).",
                color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
            )
        }

        SectionCard(
            "Nozzle", subtitle = "Angle ${status?.nozzle ?: snap.nozzleDeg.toInt()}° · " +
                when (nzMode) { 0 -> "H/K step"; 1 -> "H/K move to limit"; else -> "H/K start automatic sweep" },
            accent = Bms.Amber,
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Nozzle up", Icons.Filled.ArrowUpward, Modifier.weight(1f), sub = "H", color = Bms.Amber) { vm.send(Cmd.NOZZLE_UP) }
                BigCommandButton("Nozzle down", Icons.Filled.ArrowDownward, Modifier.weight(1f), sub = "K", color = Bms.Amber) { vm.send(Cmd.NOZZLE_DOWN) }
            }
            Spacer(Modifier.height(10.dp))
            FirmwareBanner(ext)
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                BigCommandButton("Hold", Icons.Filled.PanTool, Modifier.weight(1f), sub = "\$NZH", color = Bms.Violet) { vm.send(Cmd.NOZZLE_HOLD) }
                BigCommandButton(
                    if (snap.nozzleSweep) "Sweep off" else "Sweep on", Icons.Filled.SyncAlt, Modifier.weight(1f),
                    sub = "\$SWEEP", color = Bms.Violet, selected = snap.nozzleSweep,
                ) { vm.send(Cmd.sweep(!snap.nozzleSweep)) }
            }
            Column {
                val lo = vm.robot.paramOrDefault("nzMin"); val hi = vm.robot.paramOrDefault("nzMax")
                ValueSlider(
                    "Aim (absolute)", snap.nozzleDeg.toInt().coerceIn(minOf(lo, hi), maxOf(lo, hi)), minOf(lo, hi)..maxOf(lo, hi),
                    step = 5, color = Bms.Violet, display = { "$it°" },
                    onCommit = { vm.send(Cmd.nozzle(it)) },
                )
            }
        }
    }

    if (confirmPump) ConfirmDialog(
        "Turn the pump ON?",
        "Water will be sprayed from the nozzle. Make sure it is pointed safely and nobody is in front of the robot.",
        confirm = "PUMP ON",
        onDismiss = { confirmPump = false },
        onConfirm = { vm.send(Cmd.PUMP_ON) },
    )
}
