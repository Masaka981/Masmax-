package com.booleanrobotics.motionstudio.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

object Bms {
    val Graphite = Color(0xFF121417)
    val Panel = Color(0xFF1A1D22)
    val PanelHi = Color(0xFF23272E)
    val Line = Color(0xFF353B44)
    val Text = Color(0xFFE5E7EB)
    val Muted = Color(0xFF9AA3AF)
    val Cyan = Color(0xFF22D3EE)
    val Amber = Color(0xFFF59E0B)
    val Green = Color(0xFF22C55E)
    val Red = Color(0xFFEF4444)
    val RedDark = Color(0xFF7F1D1D)
    val Violet = Color(0xFFA78BFA)
    val Front = Color(0xFF38BDF8)   // front legs
    val Rear = Color(0xFFF472B6)    // rear legs
    val Mono = FontFamily.Monospace
}

private val scheme = darkColorScheme(
    primary = Bms.Cyan,
    onPrimary = Color(0xFF00222A),
    secondary = Bms.Amber,
    onSecondary = Color(0xFF2A1700),
    tertiary = Bms.Violet,
    background = Bms.Graphite,
    onBackground = Bms.Text,
    surface = Bms.Panel,
    onSurface = Bms.Text,
    surfaceVariant = Bms.PanelHi,
    onSurfaceVariant = Bms.Muted,
    surfaceContainer = Bms.Panel,
    surfaceContainerHigh = Bms.PanelHi,
    surfaceContainerHighest = Color(0xFF2B3038),
    surfaceContainerLow = Color(0xFF16181C),
    outline = Bms.Line,
    outlineVariant = Color(0xFF2A2F36),
    error = Bms.Red,
)

private val type = Typography().run {
    copy(
        titleLarge = titleLarge.copy(fontWeight = FontWeight.Bold, letterSpacing = 1.sp),
        titleMedium = titleMedium.copy(fontWeight = FontWeight.SemiBold, letterSpacing = 0.5.sp),
        labelSmall = labelSmall.copy(letterSpacing = 1.2.sp),
    )
}

val MonoValue = TextStyle(fontFamily = Bms.Mono, fontWeight = FontWeight.SemiBold, fontSize = 15.sp)

@Composable
fun BmsTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = scheme, typography = type, content = content)
}
