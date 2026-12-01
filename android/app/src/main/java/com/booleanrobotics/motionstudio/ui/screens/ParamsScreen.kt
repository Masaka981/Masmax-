package com.booleanrobotics.motionstudio.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledTonalIconButton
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
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.ParamDefs
import com.booleanrobotics.motionstudio.robot.RobotMode
import com.booleanrobotics.motionstudio.robot.RobotParam
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.components.ConfirmDialog
import com.booleanrobotics.motionstudio.ui.components.FirmwareBanner
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.theme.Bms
import com.booleanrobotics.motionstudio.ui.theme.MonoValue
import kotlinx.coroutines.launch

@Composable
fun ParamsScreen(vm: AppViewModel) {
    val params by vm.robot.params.collectAsStateWithLifecycle()
    val unsaved by vm.robot.unsavedParams.collectAsStateWithLifecycle()
    val loading by vm.robot.paramsLoading.collectAsStateWithLifecycle()
    val link by vm.robot.linkState.collectAsStateWithLifecycle()
    val snap by vm.robot.snapshot.collectAsStateWithLifecycle()
    val profiles by vm.profiles.collectAsStateWithLifecycle()
    vm.robot.firmware.collectAsStateWithLifecycle().value
    val ext = vm.robot.extensionAvailable
    val scope = rememberCoroutineScope()
    val open = remember { mutableStateMapOf<String, Boolean>() }
    var confirmDefaults by remember { mutableStateOf(false) }
    var editing by remember { mutableStateOf<RobotParam?>(null) }
    var savingProfile by remember { mutableStateOf(false) }

    LaunchedEffect(link, ext) { if (link is LinkState.Connected && ext && params.isEmpty()) vm.robot.requestParams() }

    ScreenColumn {
        FirmwareBanner(ext, text = "Editing robot parameters needs BOOLEAN-DOG firmware 2.x")
        SectionCard(
            "Robot parameters",
            subtitle = "Changes apply live. Press Save to robot to keep them after power-off.",
            trailing = { if (unsaved) Pill("NOT SAVED", Bms.Amber) else if (params.isNotEmpty()) Pill("SAVED", Bms.Green) },
        ) {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.robot.saveParams() }, enabled = params.isNotEmpty()) { Text("Save to robot") }
                OutlinedButton(onClick = { vm.robot.requestParams() }) {
                    if (loading) CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp) else Text("Read")
                }
                OutlinedButton(onClick = { vm.robot.reloadSavedParams() }, enabled = params.isNotEmpty()) { Text("Undo unsaved") }
                OutlinedButton(onClick = { confirmDefaults = true }, enabled = params.isNotEmpty()) { Text("Factory defaults") }
            }
            if (params.isEmpty()) Text(
                if (link is LinkState.Connected) "Tap Read to load the parameter list from the robot." else "Connect to the robot (or start the simulator) first.",
                color = Bms.Muted, modifier = Modifier.padding(top = 8.dp),
            )
        }

        SectionCard("Calibration mode", subtitle = "Every servo goes to 90° + offset so you can trim the offsets", accent = Bms.Amber) {
            Text(
                "1. Enter calibration mode.  2. In Joint calibration, adjust each offset until the thigh is vertical and the shin is at a right angle to the thigh.  " +
                    "3. Check each direction: in normal mode a positive hip move must swing the leg forward — if not, flip direction.  4. Save to robot.",
                color = Bms.Muted, style = MaterialTheme.typography.bodySmall,
            )
            Spacer(Modifier.padding(4.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (snap.mode == RobotMode.CAL) {
                    Button(onClick = { vm.send(Cmd.STOP) }, colors = ButtonDefaults.buttonColors(containerColor = Bms.Amber)) { Text("Exit calibration (S)") }
                } else OutlinedButton(onClick = { vm.send(Cmd.CAL) }, enabled = ext) { Text("Enter calibration") }
            }
        }

        if (params.isNotEmpty()) {
            val grouped = params.values.groupBy { ParamDefs.find(it.name)?.group ?: ParamDefs.G_OTHER }
            ParamDefs.GROUP_ORDER.filter { grouped.containsKey(it) }.forEach { group ->
                val expanded = open[group] ?: (group == ParamDefs.G_JOINT)
                SectionCard(group, trailing = {
                    IconButton(onClick = { open[group] = !expanded }) { Icon(if (expanded) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore, null) }
                }) {
                    if (!expanded) {
                        Text("${grouped[group]?.size} parameters", color = Bms.Muted, fontSize = 12.sp, modifier = Modifier.clickable { open[group] = true })
                    } else if (group == ParamDefs.G_JOINT) {
                        JointTable(params, onSet = { n, v -> vm.robot.setParam(n, v) }, onEdit = { editing = it })
                    } else {
                        val order = ParamDefs.ALL.map { it.name }
                        grouped[group].orEmpty().sortedBy { order.indexOf(it.name).let { i -> if (i < 0) 999 else i } }.forEach { p ->
                            ParamRow(p, onSet = { vm.robot.setParam(p.name, it) }, onEdit = { editing = p })
                        }
                    }
                }
            }
        }

        SectionCard("Profiles in this app", subtitle = "Back up and restore complete parameter sets (calibration data)") {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { savingProfile = true }, enabled = params.isNotEmpty()) { Text("Save current as profile") }
            }
            profiles.forEach { pr ->
                Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(pr.name, color = Bms.Text)
                        Text("${pr.values.size} values", color = Bms.Muted, fontSize = 11.sp)
                    }
                    TextButton(onClick = { vm.robot.applyProfile(pr.values) }, enabled = ext && params.isNotEmpty()) { Text("Apply") }
                    TextButton(onClick = { scope.launch { vm.library.deleteProfile(pr.id) } }) { Text("Delete", color = Bms.Red) }
                }
            }
        }
    }

    if (confirmDefaults) ConfirmDialog(
        "Restore factory defaults?",
        "All offsets, directions, limits and gait settings go back to the firmware defaults (not saved until you press Save to robot). The legs may move.",
        confirm = "Restore", onDismiss = { confirmDefaults = false },
    ) { vm.robot.factoryDefaults() }

    editing?.let { p ->
        var text by remember(p.name) { mutableStateOf(p.value.toString()) }
        val def = ParamDefs.find(p.name)
        AlertDialog(
            onDismissRequest = { editing = null },
            containerColor = Bms.PanelHi,
            title = { Text(def?.label ?: p.name) },
            text = {
                Column {
                    Text("${p.name} · range ${p.min} … ${p.max} ${def?.unit ?: ""}", color = Bms.Muted, fontSize = 12.sp, fontFamily = Bms.Mono)
                    def?.help?.takeIf { it.isNotEmpty() }?.let { Text(it, color = Bms.Muted, fontSize = 12.sp) }
                    OutlinedTextField(text, { text = it }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                }
            },
            confirmButton = {
                TextButton(onClick = { text.trim().toIntOrNull()?.let { vm.robot.setParam(p.name, it) }; editing = null }) { Text("Set") }
            },
            dismissButton = { TextButton(onClick = { editing = null }) { Text("Cancel") } },
        )
    }

    if (savingProfile) {
        var name by remember { mutableStateOf("Calibration ${java.text.SimpleDateFormat("dd MMM HH:mm", java.util.Locale.getDefault()).format(java.util.Date())}") }
        AlertDialog(
            onDismissRequest = { savingProfile = false },
            containerColor = Bms.PanelHi,
            title = { Text("Save profile") },
            text = { OutlinedTextField(name, { name = it }, singleLine = true) },
            confirmButton = {
                TextButton(onClick = {
                    val values = params.mapValues { it.value.value }
                    scope.launch { vm.library.saveProfile(name, values); vm.robot.notify("Profile saved") }
                    savingProfile = false
                }) { Text("Save") }
            },
            dismissButton = { TextButton(onClick = { savingProfile = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun ParamRow(p: RobotParam, onSet: (Int) -> Unit, onEdit: () -> Unit) {
    val def = ParamDefs.find(p.name)
    Row(Modifier.fillMaxWidth().padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).clickable(onClick = onEdit)) {
            Text(def?.label ?: p.name, color = Bms.Text, fontSize = 14.sp)
            Text(p.name + (def?.help?.takeIf { it.isNotEmpty() }?.let { " · $it" } ?: ""), color = Bms.Muted, fontSize = 11.sp, maxLines = 2)
        }
        Stepper(p.value, p.min, p.max, def?.unit ?: "", onSet, onEdit)
    }
}

@Composable
private fun Stepper(value: Int, min: Int, max: Int, unit: String, onSet: (Int) -> Unit, onEdit: () -> Unit, big: Int = 1) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        FilledTonalIconButton(onClick = { onSet((value - big).coerceIn(min, max)) }, modifier = Modifier.size(32.dp)) { Icon(Icons.Filled.Remove, "minus") }
        Text(
            "$value$unit", style = MonoValue, color = Bms.Cyan, textAlign = TextAlign.Center,
            modifier = Modifier.width(64.dp).clickable(onClick = onEdit),
        )
        FilledTonalIconButton(onClick = { onSet((value + big).coerceIn(min, max)) }, modifier = Modifier.size(32.dp)) { Icon(Icons.Filled.Add, "plus") }
    }
}

@Composable
private fun JointTable(params: Map<String, RobotParam>, onSet: (String, Int) -> Unit, onEdit: (RobotParam) -> Unit) {
    ParamDefs.JOINTS.forEach { j ->
        val off = params["${j}_off"]; val dir = params["${j}_dir"]; val mn = params["${j}_min"]; val mx = params["${j}_max"]
        Column(Modifier.fillMaxWidth().padding(vertical = 6.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(ParamDefs.jointLabel(j), color = if (j[0] == 'F') Bms.Front else Bms.Rear, modifier = Modifier.weight(1f))
                if (dir != null) {
                    val inv = dir.value < 0
                    TextButton(onClick = { onSet(dir.name, if (inv) 1 else -1) }) {
                        Text(if (inv) "DIR −1 (inverted)" else "DIR +1", color = if (inv) Bms.Amber else Bms.Muted, fontSize = 12.sp)
                    }
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Offset", color = Bms.Muted, fontSize = 12.sp, modifier = Modifier.weight(1f))
                off?.let { Stepper(it.value, it.min, it.max, "°", { v -> onSet(it.name, v) }, { onEdit(it) }) }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Limits", color = Bms.Muted, fontSize = 12.sp, modifier = Modifier.weight(1f))
                mn?.let { Text("${it.value}°", style = MonoValue, color = Bms.Text, modifier = Modifier.clickable { onEdit(it) }.padding(6.dp)) }
                Text("…", color = Bms.Muted)
                mx?.let { Text("${it.value}°", style = MonoValue, color = Bms.Text, modifier = Modifier.clickable { onEdit(it) }.padding(6.dp)) }
            }
        }
    }
    Spacer(Modifier.padding(2.dp))
    Text("Tap a value to type it. Limits protect the linkage: the robot never drives a servo past them.", color = Color.Gray, fontSize = 11.sp)
}
