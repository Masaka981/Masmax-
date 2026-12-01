package com.booleanrobotics.motionstudio.ui.screens

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.FileDownload
import androidx.compose.material.icons.filled.FileUpload
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.MusicNote
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.StarBorder
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material.icons.filled.ViewTimeline
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.ui.AppViewModel
import com.booleanrobotics.motionstudio.ui.Routes
import com.booleanrobotics.motionstudio.ui.components.BigCommandButton
import com.booleanrobotics.motionstudio.ui.components.ConfirmDialog
import com.booleanrobotics.motionstudio.ui.components.Pill
import com.booleanrobotics.motionstudio.ui.components.SectionCard
import com.booleanrobotics.motionstudio.ui.components.fmtClock
import com.booleanrobotics.motionstudio.ui.go
import com.booleanrobotics.motionstudio.ui.theme.Bms
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun PlayerBar(vm: AppViewModel) {
    val p by vm.player.state.collectAsStateWithLifecycle()
    if (!p.playing) return
    SectionCard(
        if (p.preview) "Previewing · ${p.name}" else "Playing · ${p.name}",
        subtitle = "Step ${p.stepIndex + 1}: ${p.stepLabel}" + if (p.pass > 1) "  ·  pass ${p.pass}" else "",
        accent = if (p.preview) Bms.Violet else Bms.Green,
        trailing = {
            Row {
                if (p.paused) IconButton(onClick = { vm.player.resume() }) { Icon(Icons.Filled.PlayArrow, "resume", tint = Bms.Green) }
                else IconButton(onClick = { vm.player.pause() }) { Icon(Icons.Filled.Pause, "pause", tint = Bms.Amber) }
                IconButton(onClick = { vm.player.stop() }) { Icon(Icons.Filled.Stop, "stop", tint = Bms.Red) }
            }
        },
    ) {
        val frac = if (p.totalMs > 0) ((p.elapsedMs % p.totalMs).toFloat() / p.totalMs) else 0f
        LinearProgressIndicator(progress = { frac }, modifier = Modifier.fillMaxWidth())
        Text("${fmtClock(p.elapsedMs)} / ${fmtClock(p.totalMs)}", fontFamily = Bms.Mono, fontSize = 11.sp, color = Bms.Muted)
    }
}

/** Play with the safety confirmation where needed. */
@Composable
fun rememberSafePlay(vm: AppViewModel): (Motion, Boolean) -> Unit {
    var ask by remember { mutableStateOf<Pair<Motion, String>?>(null) }
    ask?.let { (m, why) ->
        ConfirmDialog("Run on the real robot?", "$why\n\nKeep the STOP button ready.", confirm = "Run", onDismiss = { ask = null }) {
            vm.player.play(m)
        }
    }
    return { m, preview ->
        val why = if (preview) null else vm.needsConfirmation(m)
        if (why != null) ask = m to why else vm.player.play(m, preview)
    }
}

@Composable
fun StudioScreen(vm: AppViewModel, nav: NavHostController) {
    val motions by vm.motions.collectAsStateWithLifecycle()
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var query by rememberSaveable { mutableStateOf("") }
    var kindFilter by rememberSaveable { mutableStateOf<String?>(null) }
    var favOnly by rememberSaveable { mutableStateOf(false) }
    var category by rememberSaveable { mutableStateOf<String?>(null) }
    var renaming by remember { mutableStateOf<Motion?>(null) }
    var deleting by remember { mutableStateOf<Motion?>(null) }
    var exportIds by remember { mutableStateOf<List<Long>?>(null) }
    val play = rememberSafePlay(vm)

    val exporter = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        uri ?: return@rememberLauncherForActivityResult
        val ids = exportIds
        scope.launch {
            runCatching {
                val json = vm.library.exportBundle(ids, includeProfiles = ids == null)
                withContext(Dispatchers.IO) { ctx.contentResolver.openOutputStream(uri)?.use { it.write(json.toByteArray()) } }
            }.onSuccess { vm.robot.notify("Exported") }.onFailure { vm.robot.notify("Export failed: ${it.message}") }
        }
    }
    val importer = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        uri ?: return@rememberLauncherForActivityResult
        scope.launch {
            runCatching {
                val text = withContext(Dispatchers.IO) { ctx.contentResolver.openInputStream(uri)?.use { it.readBytes().decodeToString() } } ?: error("empty file")
                vm.library.importBundle(text)
            }.onSuccess { vm.robot.notify("Imported $it motions") }.onFailure { vm.robot.notify("Import failed: ${it.message}") }
        }
    }
    fun export(ids: List<Long>?, name: String) { exportIds = ids; exporter.launch("$name.bms.json") }

    val categories = motions.map { it.category }.distinct().sorted()
    val shown = motions.filter { m ->
        (query.isBlank() || m.name.contains(query, true) || m.description.contains(query, true) || m.category.contains(query, true)) &&
            (kindFilter == null || m.kind.name == kindFilter) && (!favOnly || m.favorite) && (category == null || m.category == category)
    }

    ScreenColumn {
        PlayerBar(vm)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            BigCommandButton("Recorder", Icons.Filled.FiberManualRecord, Modifier.weight(1f), color = Bms.Red) { nav.go(Routes.RECORDER) }
            BigCommandButton("New sequence", Icons.Filled.ViewTimeline, Modifier.weight(1f)) { nav.go(Routes.editor(0, MotionKind.SEQUENCE)) }
            BigCommandButton("New dance", Icons.Filled.MusicNote, Modifier.weight(1f), color = Bms.Violet) { nav.go(Routes.editor(0, MotionKind.DANCE)) }
        }

        SectionCard("Motion library", subtitle = "${motions.size} saved", trailing = {
            Row {
                IconButton(onClick = { importer.launch(arrayOf("application/json", "text/plain", "*/*")) }) { Icon(Icons.Filled.FileDownload, "import") }
                IconButton(onClick = { export(null, "boolean-library") }) { Icon(Icons.Filled.FileUpload, "export all") }
            }
        }) {
            OutlinedTextField(
                value = query, onValueChange = { query = it }, singleLine = true, modifier = Modifier.fillMaxWidth(),
                leadingIcon = { Icon(Icons.Filled.Search, null) }, placeholder = { Text("Search motions") },
            )
            Row(Modifier.horizontalScroll(rememberScrollState()).padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                FilterChip(selected = kindFilter == null && !favOnly, onClick = { kindFilter = null; favOnly = false }, label = { Text("All") })
                MotionKind.entries.forEach { k ->
                    FilterChip(selected = kindFilter == k.name, onClick = { kindFilter = if (kindFilter == k.name) null else k.name }, label = { Text(k.label + "s") })
                }
                FilterChip(selected = favOnly, onClick = { favOnly = !favOnly }, label = { Text("★ Favorites") })
            }
            if (categories.size > 1) Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                categories.forEach { c -> FilterChip(selected = category == c, onClick = { category = if (category == c) null else c }, label = { Text(c, fontSize = 12.sp) }) }
            }
            if (shown.isEmpty()) Text(
                if (motions.isEmpty()) "Nothing saved yet. Record a movement or build a sequence." else "No motions match.",
                color = Bms.Muted, modifier = Modifier.padding(vertical = 12.dp),
            )
            shown.forEach { m ->
                MotionRow(
                    vm, m,
                    onOpen = { nav.go(Routes.editor(m.id, m.kind)) },
                    onPlay = { play(m, false) },
                    onPreview = { play(m, true) },
                    onRename = { renaming = m },
                    onDuplicate = { vm.duplicate(m.id) },
                    onExport = { export(listOf(m.id), m.name.replace(Regex("[^A-Za-z0-9_-]+"), "_")) },
                    onDelete = { deleting = m },
                )
            }
        }
    }

    renaming?.let { m ->
        var name by remember(m.id) { mutableStateOf(m.name) }
        AlertDialog(
            onDismissRequest = { renaming = null },
            title = { Text("Rename") },
            text = { OutlinedTextField(name, { name = it }, singleLine = true) },
            confirmButton = { TextButton(onClick = { vm.rename(m.id, name.ifBlank { m.name }); renaming = null }) { Text("Save") } },
            dismissButton = { TextButton(onClick = { renaming = null }) { Text("Cancel") } },
            containerColor = Bms.PanelHi,
        )
    }
    deleting?.let { m ->
        ConfirmDialog("Delete \"${m.name}\"?", "This cannot be undone.", confirm = "Delete", onDismiss = { deleting = null }) { vm.delete(m.id) }
    }
}

@Composable
private fun MotionRow(
    vm: AppViewModel,
    m: Motion,
    onOpen: () -> Unit,
    onPlay: () -> Unit,
    onPreview: () -> Unit,
    onRename: () -> Unit,
    onDuplicate: () -> Unit,
    onExport: () -> Unit,
    onDelete: () -> Unit,
) {
    var menu by remember { mutableStateOf(false) }
    val df = remember { SimpleDateFormat("dd MMM yyyy", Locale.getDefault()) }
    Row(Modifier.fillMaxWidth().clickable(onClick = onOpen).padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = { vm.favorite(m.id, !m.favorite) }) {
            Icon(if (m.favorite) Icons.Filled.Star else Icons.Filled.StarBorder, "favorite", tint = if (m.favorite) Bms.Amber else Bms.Muted)
        }
        Column(Modifier.weight(1f)) {
            Text(m.name, color = Bms.Text, style = MaterialTheme.typography.titleSmall)
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Pill(m.kind.label.uppercase(), when (m.kind) { MotionKind.DANCE -> Bms.Violet; MotionKind.RECORDING -> Bms.Red; else -> Bms.Cyan })
                Text("${m.category} · ${m.steps.size} steps · ${fmtClock(m.durationMs())}", color = Bms.Muted, fontSize = 11.sp)
            }
            Text(df.format(Date(m.createdAt)) + if (m.loop) " · loop" else "", color = Bms.Muted, fontSize = 11.sp)
        }
        IconButton(onClick = onPlay) { Icon(Icons.Filled.PlayArrow, "play", tint = Bms.Green) }
        Box {
            IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, "more") }
            DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                DropdownMenuItem(text = { Text("Preview (no robot)") }, onClick = { menu = false; onPreview() })
                DropdownMenuItem(text = { Text("Edit") }, onClick = { menu = false; onOpen() })
                DropdownMenuItem(text = { Text("Rename") }, onClick = { menu = false; onRename() })
                DropdownMenuItem(text = { Text("Duplicate") }, onClick = { menu = false; onDuplicate() })
                DropdownMenuItem(text = { Text("Export") }, onClick = { menu = false; onExport() })
                DropdownMenuItem(text = { Text("Delete", color = Bms.Red) }, onClick = { menu = false; onDelete() })
            }
        }
    }
}
