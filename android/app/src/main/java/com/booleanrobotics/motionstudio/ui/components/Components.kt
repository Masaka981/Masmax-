package com.booleanrobotics.motionstudio.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.Science
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.FilledTonalIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.booleanrobotics.motionstudio.ui.theme.Bms
import com.booleanrobotics.motionstudio.ui.theme.MonoValue
import kotlin.math.roundToInt

@Composable
fun SectionCard(
    title: String,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    accent: Color = Bms.Cyan,
    trailing: @Composable (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(14.dp),
        color = Bms.Panel,
        border = BorderStroke(1.dp, Bms.Line),
    ) {
        Column(Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(width = 3.dp, height = 16.dp).background(accent, RoundedCornerShape(2.dp)))
                Spacer(Modifier.width(8.dp))
                Column(Modifier.weight(1f)) {
                    Text(title.uppercase(), style = MaterialTheme.typography.labelLarge, color = Bms.Text, letterSpacing = 1.2.sp)
                    if (subtitle != null) Text(subtitle, style = MaterialTheme.typography.bodySmall, color = Bms.Muted)
                }
                trailing?.invoke()
            }
            Spacer(Modifier.height(10.dp))
            content()
        }
    }
}

@Composable
fun Pill(text: String, color: Color, modifier: Modifier = Modifier, filled: Boolean = false) {
    Box(
        modifier
            .clip(RoundedCornerShape(50))
            .background(if (filled) color else color.copy(alpha = 0.14f))
            .border(1.dp, color.copy(alpha = 0.6f), RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 3.dp),
    ) {
        Text(text, color = if (filled) Color.Black else color, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
    }
}

@Composable
fun StatusDot(color: Color, modifier: Modifier = Modifier) {
    Box(modifier.size(10.dp).clip(CircleShape).background(color))
}

/** Marks a feature that needs the BOOLEAN-DOG 2.x firmware. */
@Composable
fun FirmwareBanner(available: Boolean, modifier: Modifier = Modifier, text: String = "Requires compatible firmware update") {
    if (available) return
    Row(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .background(Bms.Violet.copy(alpha = 0.12f))
            .border(1.dp, Bms.Violet.copy(alpha = 0.5f), RoundedCornerShape(10.dp))
            .padding(10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Science, null, tint = Bms.Violet, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(8.dp))
        Text("$text — runs in the on-screen preview only.", color = Bms.Violet, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
fun BigCommandButton(
    label: String,
    icon: ImageVector,
    modifier: Modifier = Modifier,
    sub: String? = null,
    selected: Boolean = false,
    color: Color = Bms.Cyan,
    enabled: Boolean = true,
    onClick: () -> Unit,
) {
    val bg = if (selected) color.copy(alpha = 0.22f) else Bms.PanelHi
    Column(
        modifier
            .clip(RoundedCornerShape(14.dp))
            .background(bg)
            .border(if (selected) 2.dp else 1.dp, if (selected) color else Bms.Line, RoundedCornerShape(14.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .defaultMinSize(minHeight = 76.dp)
            .padding(10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Icon(icon, null, tint = if (enabled) color else Bms.Muted, modifier = Modifier.size(28.dp))
        Spacer(Modifier.height(4.dp))
        Text(label, style = MaterialTheme.typography.labelLarge, textAlign = TextAlign.Center, color = if (enabled) Bms.Text else Bms.Muted)
        if (sub != null) Text(sub, style = MaterialTheme.typography.labelSmall, color = Bms.Muted, fontFamily = Bms.Mono)
    }
}

/**
 * Slider with numeric readout and +/- buttons.
 * [onLive] is throttled while dragging; [onCommit] fires when the finger lifts.
 */
@Composable
fun ValueSlider(
    label: String,
    value: Int,
    range: IntRange,
    modifier: Modifier = Modifier,
    step: Int = 1,
    throttleMs: Int = 70,
    display: (Int) -> String = { it.toString() },
    color: Color = Bms.Cyan,
    enabled: Boolean = true,
    onLive: (Int) -> Unit = {},
    onCommit: (Int) -> Unit,
) {
    var dragging by remember { mutableStateOf(false) }
    var local by remember { mutableFloatStateOf(value.toFloat()) }
    var lastSent by remember { mutableLongStateOf(0L) }
    LaunchedEffect(value) { if (!dragging) local = value.toFloat() }
    Column(modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(label, style = MaterialTheme.typography.bodyMedium, color = Bms.Muted, modifier = Modifier.weight(1f))
            Text(display(local.roundToInt()), style = MonoValue, color = color)
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            FilledTonalIconButton(
                enabled = enabled,
                onClick = { val v = (value - step).coerceIn(range); local = v.toFloat(); onCommit(v) },
            ) { Icon(Icons.Filled.Remove, "decrease") }
            Slider(
                value = local,
                enabled = enabled,
                onValueChange = {
                    dragging = true
                    local = it
                    val now = System.currentTimeMillis()
                    if (now - lastSent >= throttleMs) { lastSent = now; onLive(it.roundToInt()) }
                },
                onValueChangeFinished = { dragging = false; onCommit(local.roundToInt()) },
                valueRange = range.first.toFloat()..range.last.toFloat(),
                modifier = Modifier.weight(1f).padding(horizontal = 4.dp),
            )
            FilledTonalIconButton(
                enabled = enabled,
                onClick = { val v = (value + step).coerceIn(range); local = v.toFloat(); onCommit(v) },
            ) { Icon(Icons.Filled.Add, "increase") }
        }
    }
}

@Composable
fun ConfirmDialog(
    title: String,
    text: String,
    confirm: String = "Continue",
    danger: Boolean = true,
    onDismiss: () -> Unit,
    onConfirm: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = { Text(text) },
        confirmButton = {
            Button(
                onClick = { onConfirm(); onDismiss() },
                colors = if (danger) ButtonDefaults.buttonColors(containerColor = Bms.Red, contentColor = Color.White) else ButtonDefaults.buttonColors(),
            ) { Text(confirm) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
        containerColor = Bms.PanelHi,
    )
}

/** Duration editor: shows seconds, edits in 50 ms steps with quick presets. */
@Composable
fun DurationRow(label: String, ms: Int, modifier: Modifier = Modifier, max: Int = 20_000, onChange: (Int) -> Unit) {
    Column(modifier) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(label, color = Bms.Muted, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
            FilledTonalIconButton(onClick = { onChange((ms - 50).coerceIn(0, max)) }, modifier = Modifier.size(34.dp)) {
                Icon(Icons.Filled.Remove, "less")
            }
            Text(fmtMs(ms), style = MonoValue, color = Bms.Cyan, modifier = Modifier.width(78.dp), textAlign = TextAlign.Center)
            FilledTonalIconButton(onClick = { onChange((ms + 50).coerceIn(0, max)) }, modifier = Modifier.size(34.dp)) {
                Icon(Icons.Filled.Add, "more")
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf(0, 250, 500, 1000, 2000, 5000).forEach { p ->
                Text(
                    fmtMs(p),
                    fontSize = 11.sp,
                    color = if (p == ms) Color.Black else Bms.Muted,
                    modifier = Modifier
                        .clip(RoundedCornerShape(6.dp))
                        .background(if (p == ms) Bms.Cyan else Bms.PanelHi)
                        .clickable { onChange(p) }
                        .padding(horizontal = 8.dp, vertical = 4.dp),
                )
            }
        }
    }
}

fun fmtMs(ms: Int): String = if (ms < 1000) "${ms} ms" else "%.2f s".format(ms / 1000f)

fun fmtClock(ms: Long): String {
    val s = ms / 1000
    return "%02d:%02d.%d".format(s / 60, s % 60, (ms % 1000) / 100)
}

@Composable
fun TinyButton(text: String, color: Color = Bms.Cyan, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
        colors = ButtonDefaults.buttonColors(containerColor = color.copy(alpha = 0.18f), contentColor = color),
        shape = RoundedCornerShape(10.dp),
    ) { Text(text, fontSize = 13.sp) }
}
