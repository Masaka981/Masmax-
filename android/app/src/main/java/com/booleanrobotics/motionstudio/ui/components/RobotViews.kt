package com.booleanrobotics.motionstudio.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.booleanrobotics.motionstudio.protocol.Legs
import com.booleanrobotics.motionstudio.robot.RobotSnapshot
import com.booleanrobotics.motionstudio.ui.theme.Bms
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.sin

/**
 * Side view of the commanded robot state (left side legs bright, right side dim).
 * It visualises what the firmware is being asked to do — it is not sensor feedback.
 */
@Composable
fun RobotSideView(snap: RobotSnapshot, caption: String, modifier: Modifier = Modifier, height: Dp = 170.dp) {
    Box(modifier.fillMaxWidth().height(height)) {
        Canvas(Modifier.fillMaxWidth().height(height)) {
            drawGrid()
            if (snap.legs.size < 4) return@Canvas
            val reach = (snap.l1 + snap.l2).toFloat()
            val worldW = snap.bodyLen + reach * 1.6f
            val worldH = reach * 1.45f
            val s = minOf(size.width / worldW, size.height / worldH)
            val cx = size.width / 2f
            val hipY = size.height * 0.30f
            val half = snap.bodyLen / 2f
            val groundMm = snap.legs.maxOf { it.footZ + it.lift }.coerceAtLeast(10f)
            // ground
            val gy = hipY + groundMm * s
            drawLine(Bms.Line, Offset(0f, gy + 4), Offset(size.width, gy + 4), 2f)
            rotate(-snap.pitchDeg, Offset(cx, hipY)) {
                fun hip(front: Boolean) = Offset(cx + (if (front) half else -half) * s, hipY)
                // far legs (right side): FR=1, BR=3
                for (l in listOf(1, 3)) drawLeg(snap, l, hip(l < 2), s, 0.35f)
                // body
                drawRoundRect(
                    Bms.PanelHi, Offset(cx - (half + 12) * s, hipY - 16 * s), Size((half * 2 + 24) * s, 26 * s),
                    CornerRadius(8 * s),
                )
                drawRoundRect(
                    Bms.Cyan.copy(alpha = 0.7f), Offset(cx - (half + 12) * s, hipY - 16 * s), Size((half * 2 + 24) * s, 26 * s),
                    CornerRadius(8 * s), style = Stroke(2f),
                )
                // nozzle at the front
                val nz = Offset(cx + (half + 12) * s, hipY - 8 * s)
                val ang = Math.toRadians((snap.nozzleDeg - 90f).toDouble())
                val len = 34 * s
                drawLine(Bms.Amber, nz, Offset(nz.x + (cos(ang) * len).toFloat(), nz.y - (sin(ang) * len).toFloat()), 6f, StrokeCap.Round)
                if (snap.pump) {
                    for (i in 1..4) {
                        val d = len + i * 10 * s
                        drawCircle(Bms.Cyan.copy(alpha = 0.8f - i * 0.15f), 3f + i, Offset(nz.x + (cos(ang) * d).toFloat(), nz.y - (sin(ang) * d).toFloat()))
                    }
                }
                // near legs (left side): FL=0, BL=2
                for (l in listOf(0, 2)) drawLeg(snap, l, hip(l < 2), s, 1f)
            }
        }
        Text(
            caption, color = Bms.Muted, fontSize = 10.sp, letterSpacing = 1.sp,
            modifier = Modifier.align(Alignment.TopStart).padding(6.dp),
        )
        Text(
            "PITCH %+.1f°  ROLL %+.1f°".format(snap.pitchDeg, snap.rollDeg), color = Bms.Muted, fontSize = 10.sp,
            fontFamily = Bms.Mono, modifier = Modifier.align(Alignment.TopEnd).padding(6.dp),
        )
        if (snap.legs.any { !it.reachable }) Text(
            "⚠ out of reach", color = Bms.Red, fontSize = 11.sp, modifier = Modifier.align(Alignment.BottomEnd).padding(6.dp),
        )
    }
}

private fun DrawScope.drawGrid() {
    val step = 24.dp.toPx()
    var x = 0f
    while (x < size.width) { drawLine(Color.White.copy(alpha = 0.03f), Offset(x, 0f), Offset(x, size.height)); x += step }
    var y = 0f
    while (y < size.height) { drawLine(Color.White.copy(alpha = 0.03f), Offset(0f, y), Offset(size.width, y)); y += step }
}

private fun DrawScope.drawLeg(snap: RobotSnapshot, l: Int, hip: Offset, s: Float, alpha: Float) {
    val p = snap.legs[l]
    val col = (if (l < 2) Bms.Front else Bms.Rear).copy(alpha = alpha)
    val knee = Offset(hip.x + p.kneeX * s, hip.y + p.kneeZ * s)
    val foot = Offset(hip.x + p.footX * s, hip.y + p.footZ * s)
    drawLine(col, hip, knee, 9f * alpha + 3f, StrokeCap.Round)
    drawLine(col, knee, foot, 7f * alpha + 3f, StrokeCap.Round)
    drawCircle(Bms.Text.copy(alpha = alpha), 5f, hip)
    drawCircle(Bms.Text.copy(alpha = alpha), 4f, knee)
    drawCircle(if (p.lift > 1f) Bms.Amber.copy(alpha = alpha) else col, 6f, foot)
}

/**
 * Top view with tappable legs. Lifted legs glow amber; selected legs are outlined.
 * Front is at the top of the drawing.
 */
@Composable
fun RobotTopView(
    snap: RobotSnapshot,
    selectedMask: Int,
    modifier: Modifier = Modifier,
    height: Dp = 220.dp,
    onLegTap: (Int) -> Unit = {},
) {
    val tm = rememberTextMeasurer()
    Canvas(
        modifier
            .fillMaxWidth()
            .height(height)
            .pointerInput(Unit) {
                detectTapGestures { pos ->
                    val pts = topLegPoints(Size(size.width.toFloat(), size.height.toFloat()))
                    val idx = pts.indices.minByOrNull { (pts[it] - pos).getDistance() } ?: return@detectTapGestures
                    if ((pts[idx] - pos).getDistance() < size.width / 4f) onLegTap(idx)
                }
            },
    ) {
        drawGrid()
        val pts = topLegPoints(size)
        val bodyW = size.width * 0.26f
        val bodyH = size.height * 0.62f
        val tl = Offset(size.width / 2 - bodyW / 2, size.height / 2 - bodyH / 2)
        drawRoundRect(Bms.PanelHi, tl, Size(bodyW, bodyH), CornerRadius(18f))
        drawRoundRect(Bms.Cyan.copy(alpha = 0.6f), tl, Size(bodyW, bodyH), CornerRadius(18f), style = Stroke(2f))
        // head / nozzle marker
        drawRoundRect(Bms.Amber, Offset(size.width / 2 - 14f, tl.y - 22f), Size(28f, 18f), CornerRadius(6f))
        label(tm, "FRONT", Offset(size.width / 2, tl.y - 34f), Bms.Muted)
        // diagonals
        val dash = PathEffect.dashPathEffect(floatArrayOf(10f, 10f))
        drawLine(Bms.Line, pts[0], pts[3], 2f, pathEffect = dash)
        drawLine(Bms.Line, pts[1], pts[2], 2f, pathEffect = dash)
        for (l in 0..3) {
            val hipPt = Offset(if (l % 2 == 0) tl.x else tl.x + bodyW, if (l < 2) tl.y + 24f else tl.y + bodyH - 24f)
            val col = if (l < 2) Bms.Front else Bms.Rear
            drawLine(col.copy(alpha = 0.6f), hipPt, pts[l], 8f, StrokeCap.Round)
            val lift = snap.legs.getOrNull(l)?.lift ?: 0f
            val offX = snap.legOffsets.getOrNull(l)?.first ?: 0f
            val c = Offset(pts[l].x, pts[l].y - offX * 0.6f)
            val r = 22f + max(0f, lift) * 0.5f
            if (lift > 1f) drawCircle(Bms.Amber.copy(alpha = 0.25f), r + 10f, c)
            drawCircle(if (lift > 1f) Bms.Amber else col, r, c)
            if (selectedMask and (1 shl l) != 0) drawCircle(Color.White, r + 6f, c, style = Stroke(4f))
            label(tm, Legs.NAMES[l], c, Color.Black)
        }
    }
}

private fun topLegPoints(size: Size): List<Offset> {
    val dx = size.width * 0.30f
    val dy = size.height * 0.30f
    val cx = size.width / 2; val cy = size.height / 2
    return listOf(Offset(cx - dx, cy - dy), Offset(cx + dx, cy - dy), Offset(cx - dx, cy + dy), Offset(cx + dx, cy + dy))
}

private fun DrawScope.label(tm: TextMeasurer, text: String, center: Offset, color: Color) {
    val r = tm.measure(text, TextStyle(fontSize = 12.sp, color = color, fontFamily = Bms.Mono))
    drawText(r, topLeft = Offset(center.x - r.size.width / 2f, center.y - r.size.height / 2f))
}
