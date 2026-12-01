package com.booleanrobotics.motionstudio.robot

import com.booleanrobotics.motionstudio.protocol.ParamDefs
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.math.tan

enum class RobotMode(val code: Int, val label: String) {
    STAND(0, "Standing"),
    TROT_F(1, "Forward trot"),
    TROT_B(2, "Backward trot"),
    CRAWL_F(3, "Forward crawl"),
    CRAWL_B(4, "Backward crawl"),
    MANUAL(5, "Training pose"),
    CAL(6, "Calibration");

    val isGait get() = this in listOf(TROT_F, TROT_B, CRAWL_F, CRAWL_B)

    companion object {
        fun of(code: Int) = entries.firstOrNull { it.code == code } ?: STAND
    }
}

/** One leg as drawn by the visualiser (body frame, mm, z down from hip). */
data class LegPose(
    val footX: Float, val footZ: Float,
    val kneeX: Float, val kneeZ: Float,
    val hipDeg: Float, val kneeDeg: Float,
    val lift: Float,
    val reachable: Boolean,
)

data class RobotSnapshot(
    val mode: RobotMode = RobotMode.STAND,
    val heightVal: Int = 141,
    val pitchDeg: Float = 0f,
    val rollDeg: Float = 0f,
    val pump: Boolean = false,
    val nozzleDeg: Float = 90f,
    val nozzleSweep: Boolean = false,
    val legs: List<LegPose> = emptyList(),
    val servo: List<Float> = List(8) { 90f },
    val bodyLen: Int = 140,
    val bodyWid: Int = 80,
    val l1: Int = 55,
    val l2: Int = 60,
    val legOffsets: List<Pair<Float, Float>> = List(4) { 0f to 0f },
)

private class Tween {
    var a = 0f; var b = 0f; var t0 = 0L; var d = 0L
    fun at(now: Long): Float {
        if (d <= 0) return b
        val e = now - t0
        if (e >= d) return b
        return a + (b - a) * (e.toFloat() / d)
    }
    fun go(to: Float, ms: Long, now: Long) { a = at(now); b = to; t0 = now; d = ms }
    fun set(v: Float) { a = v; b = v; d = 0 }
    val target get() = b
}

private class LegState {
    val x = Tween(); val z = Tween(); val dh = Tween(); val dk = Tween()
    var curX = 0f; var curZ = 0f
}

/**
 * Kotlin port of the BOOLEAN-DOG firmware motion logic.
 *
 * Used two ways:
 *  - as the SIMULATED ROBOT (it also produces the firmware's reply lines), and
 *  - as the "commanded state preview" while driving the real robot.
 * It reproduces the firmware's kinematics and command handling, not the real
 * robot's dynamics (no balance, friction, servo lag or load).
 */
class RobotModel {
    val params: MutableMap<String, Int> = ParamDefs.defaults().toMutableMap()
    private val saved = params.toMutableMap()

    private val legs = List(4) { LegState() }
    var mode = RobotMode.STAND; private set
    var heightVal = 128; private set
    var pitchDeg = 0f; private set
    var rollDeg = 0f; private set
    var pump = false; private set
    var nozzle = 90f; private set
    private var nzTarget = 90f
    var sweep = false; private set
    private var phase = 0f
    private var gaitStart = 0L
    private var lastTick = 0L
    private val servo = FloatArray(8) { 90f }
    private val raw = IntArray(9) { -1 }

    private var pend: Char? = null
    private var pendVal = 0
    private var pendDigits = 0

    private fun p(n: String) = params[n] ?: ParamDefs.find(n)?.default ?: 0

    init { reset(0) }

    fun reset(now: Long) {
        legs.forEach { it.x.set(0f); it.z.set(0f); it.dh.set(0f); it.dk.set(0f); it.curX = 0f; it.curZ = 0f }
        mode = RobotMode.STAND
        pitchDeg = 0f; rollDeg = 0f; pump = false; sweep = false
        heightVal = heightFromZ(p("zDef").toFloat())
        if (!postureOk(bodyZ(), 0f, 0f)) heightVal = 128
        nozzle = p("nzHome").toFloat(); nzTarget = nozzle
        lastTick = now
    }

    // ------------------------------------------------------------ kinematics
    fun bodyZ(hv: Int = heightVal) = p("zMin") + (p("zMax") - p("zMin")) * (hv / 255f)

    fun heightFromZ(z: Float): Int {
        val span = (p("zMax") - p("zMin")).toFloat()
        if (span <= 0) return 128
        return ((z - p("zMin")) / span * 255f + 0.5f).toInt().coerceIn(0, 255)
    }

    private fun legBaseZ(l: Int, zb: Float, pitch: Float, roll: Float): Float {
        val h = p("bodyLen") * 0.5f * tan(pitch * PI.toFloat() / 180f)
        val w = p("bodyWid") * 0.5f * tan(roll * PI.toFloat() / 180f)
        var z = zb
        z += if (l == 0 || l == 1) h else -h
        z += if (l == 0 || l == 2) w else -w
        return z
    }

    private fun reachable(x: Float, z: Float): Boolean {
        val d = sqrt(x * x + z * z)
        return d > abs(p("L1") - p("L2")) + 2f && d < p("L1") + p("L2") - 2f && z > 5f
    }

    fun postureOk(zb: Float, pitch: Float, roll: Float): Boolean {
        val half = p("stepLen") * 0.5f
        val xn = p("xNeu").toFloat()
        for (l in 0..3) {
            val z = legBaseZ(l, zb, pitch, roll)
            if (z < p("zMin") - 0.5f || z > p("zMax") + 0.5f) return false
            if (!reachable(xn + half, z) || !reachable(xn - half, z)) return false
            if (!reachable(xn, z - p("stepHt"))) return false
        }
        return true
    }

    /** Returns (hipDeg, kneeDeg) or null. */
    private fun ik(l: Int, x: Float, z: Float): Pair<Float, Float>? {
        if (!reachable(x, z)) return null
        val l1 = p("L1").toFloat(); val l2 = p("L2").toFloat()
        val d2 = x * x + z * z; val d = sqrt(d2)
        val ck = ((l1 * l1 + l2 * l2 - d2) / (2 * l1 * l2)).coerceIn(-1f, 1f)
        val ca = ((l1 * l1 + d2 - l2 * l2) / (2 * l1 * d)).coerceIn(-1f, 1f)
        val bend = p("${LEG_NAMES[l]}_bend")
        val hip = (atan2(x, z) - bend * acos(ca)) * RAD
        val knee = acos(ck) * RAD
        return hip to knee
    }

    private fun jointToServo(j: Int, logical: Float): Float {
        val n = JOINTS[j]
        val s = 90f + p("${n}_dir") * logical + p("${n}_off")
        return s.coerceIn(p("${n}_min").toFloat(), p("${n}_max").toFloat())
    }

    private fun gaitFoot(ph: Float, swing: Float, dir: Float): Pair<Float, Float> {
        val s = p("stepLen").toFloat(); val h = p("stepHt").toFloat()
        return if (ph < swing) {
            val t = ph / swing
            (-0.5f + t) * s * dir to h * sin(PI.toFloat() * t)
        } else {
            val t = (ph - swing) / (1f - swing)
            (0.5f - t) * s * dir to 0f
        }
    }

    // ------------------------------------------------------------ simulation step
    fun tick(now: Long) {
        val tickMs = p("tickMs").coerceAtLeast(5)
        if (now - lastTick > 2000) lastTick = now - tickMs
        while (now - lastTick >= tickMs) {
            lastTick += tickMs
            step(lastTick, tickMs)
        }
    }

    private fun step(now: Long, tickMs: Int) {
        if (mode.isGait) {
            val period = if (mode == RobotMode.TROT_F || mode == RobotMode.TROT_B) p("trotMs") else p("crawlMs")
            phase += tickMs.toFloat() / period
            if (phase >= 1f) phase -= 1f
        }
        // nozzle
        val lo = min(p("nzMin"), p("nzMax")).toFloat(); val hi = max(p("nzMin"), p("nzMax")).toFloat()
        nzTarget = nzTarget.coerceIn(lo, hi)
        if (sweep && abs(nozzle - nzTarget) < 0.5f) nzTarget = if (abs(nzTarget - hi) < 0.5f) lo else hi
        val sp = p("nzSpeed").toFloat()
        nozzle = if (nozzle < nzTarget) min(nozzle + sp, nzTarget) else max(nozzle - sp, nzTarget)
        // pump timeout
        if (pump && p("pumpMaxS") > 0 && now - pumpSince > p("pumpMaxS") * 1000L) pump = false
        computeLegs(now)
    }

    private var pumpSince = 0L
    private var poses: List<LegPose> = emptyList()

    private fun computeLegs(now: Long) {
        if (mode == RobotMode.CAL) {
            for (j in 0..7) servo[j] = if (raw[j] >= 0) raw[j].toFloat() else jointToServo(j, 0f)
        }
        val zb = bodyZ()
        var ramp = 1f; var dir = 1f; var swing = 0.5f; var ofs = TROT_OFS
        if (mode.isGait) {
            val period = if (mode == RobotMode.TROT_F || mode == RobotMode.TROT_B) p("trotMs") else p("crawlMs")
            ramp = ((now - gaitStart) / (period * 0.5f)).coerceIn(0f, 1f)
            dir = if (mode == RobotMode.TROT_B || mode == RobotMode.CRAWL_B) -1f else 1f
            if (mode == RobotMode.CRAWL_F || mode == RobotMode.CRAWL_B) { swing = 0.25f; ofs = CRAWL_OFS }
        }
        val l1 = p("L1").toFloat()
        poses = (0..3).map { l ->
            val L = legs[l]
            var ox = L.x.at(now); var oz = L.z.at(now)
            if (mode.isGait) {
                var ph = phase + ofs[l]; if (ph >= 1f) ph -= 1f
                val (gx, gz) = gaitFoot(ph, swing, dir)
                ox += gx * ramp; oz += gz * ramp
            }
            if (mode == RobotMode.CAL) { ox = 0f; oz = 0f }
            L.curX = ox; L.curZ = oz
            val fx = p("xNeu") + ox
            val fz = legBaseZ(l, zb, pitchDeg, rollDeg) - oz
            val sol = ik(l, fx, fz)
            if (sol == null) {
                // keep last pose, mark unreachable
                val prev = poses.getOrNull(l)
                prev?.copy(reachable = false) ?: LegPose(fx, fz, 0f, fz / 2, 0f, 90f, oz, false)
            } else {
                val hip = sol.first + L.dh.at(now)
                val knee = sol.second + L.dk.at(now)
                if (mode != RobotMode.CAL) {
                    servo[l * 2] = jointToServo(l * 2, hip)
                    servo[l * 2 + 1] = jointToServo(l * 2 + 1, knee - 90f)
                }
                // forward kinematics for drawing (includes joint deltas)
                val bend = p("${LEG_NAMES[l]}_bend")
                val hr = hip / RAD
                val kx = l1 * sin(hr); val kz = l1 * cos(hr)
                val shin = (hip + bend * (180f - knee)) / RAD
                val l2 = p("L2").toFloat()
                LegPose(kx + l2 * sin(shin), kz + l2 * cos(shin), kx, kz, hip, knee, oz, true)
            }
        }
    }

    fun snapshot() = RobotSnapshot(
        mode, heightVal, pitchDeg, rollDeg, pump, nozzle, sweep,
        poses, servo.toList(), p("bodyLen"), p("bodyWid"), p("L1"), p("L2"),
        legs.map { it.x.target to it.z.target },
    )

    // ------------------------------------------------------------ actions
    private fun freeze() = legs.forEach { it.x.set(it.curX); it.z.set(it.curZ) }

    private fun leaveCal() { if (mode == RobotMode.CAL) raw.fill(-1) }

    private fun stopHome(ms: Long, now: Long) {
        leaveCal()
        if (mode.isGait) freeze()
        legs.forEach { it.x.go(0f, ms, now); it.z.go(0f, ms, now); it.dh.go(0f, ms, now); it.dk.go(0f, ms, now) }
        mode = RobotMode.STAND; phase = 0f
    }

    private fun startGait(m: RobotMode, now: Long) {
        if (mode == m) return
        leaveCal()
        if (mode.isGait) freeze()
        val period = if (m == RobotMode.TROT_F || m == RobotMode.TROT_B) p("trotMs") else p("crawlMs")
        legs.forEach {
            it.x.go(0f, period / 2L, now); it.z.go(0f, period / 2L, now)
            it.dh.go(0f, p("trn").toLong(), now); it.dk.go(0f, p("trn").toLong(), now)
        }
        mode = m; phase = 0f; gaitStart = now
    }

    private fun enterManual() { leaveCal(); if (mode.isGait) freeze(); mode = RobotMode.MANUAL }

    private fun setPump(on: Boolean, now: Long) { pump = on; pumpSince = now }

    /**
     * Feed one command exactly as it would be sent over Bluetooth.
     * Returns the reply lines the firmware would print.
     */
    fun apply(command: String, now: Long): List<String> {
        val out = mutableListOf<String>()
        val c = command.trim()
        if (c.startsWith("$")) {
            finishPending(out)
            ext(c.drop(1), now, out)
            return out
        }
        for (ch in c) feedChar(ch, now, out)
        finishPending(out)
        return out
    }

    private fun echo() = p("echo") != 0

    private fun feedChar(ch: Char, now: Long, out: MutableList<String>) {
        if (pend != null) {
            if (ch in '0'..'9' && pendDigits < 4) { pendVal = pendVal * 10 + (ch - '0'); pendDigits++; return }
            finishPending(out)
        }
        if (ch == 'J' || ch == 'G') { pend = ch; pendVal = 0; pendDigits = 0; return }
        legacy(ch, now, out)
    }

    private fun finishPending(out: MutableList<String>) {
        val c = pend ?: return
        pend = null
        if (pendDigits == 0) return
        val v = pendVal.coerceIn(0, 255)
        if (c == 'J') {
            val old = heightVal
            heightVal = v
            if (!postureOk(bodyZ(), pitchDeg, rollDeg)) {
                heightVal = old
                if (echo()) out += "@ERR posture J$v"
            } else if (echo()) out += "@EV J$v"
        } else {
            val pm = p("pitchMax").toFloat()
            val deg = ((v - 128) / 127f * pm).coerceIn(-pm, pm)
            if (postureOk(bodyZ(), deg, rollDeg)) { pitchDeg = deg; if (echo()) out += "@EV G$v" }
            else if (echo()) out += "@ERR posture G$v"
        }
    }

    private fun legacy(ch: Char, now: Long, out: MutableList<String>) {
        val ev = { s: String -> if (echo()) out += "@EV $s" }
        when (ch) {
            'F' -> { startGait(RobotMode.TROT_F, now); ev("F") }
            'B' -> { startGait(RobotMode.TROT_B, now); ev("B") }
            'E' -> { startGait(RobotMode.CRAWL_F, now); ev("E") }
            'L' -> { startGait(RobotMode.CRAWL_B, now); ev("L") }
            'S' -> { stopHome(p("trn").toLong(), now); if (p("stopPump") != 0) setPump(false, now); ev("S") }
            'Q', 'P' -> {
                val pm = p("pitchMax").toFloat()
                val target = if (ch == 'Q') min(pitchDeg + p("pitchStep"), pm) else max(pitchDeg - p("pitchStep"), -pm)
                if (postureOk(bodyZ(), target, rollDeg)) { pitchDeg = target; ev("$ch") }
                else if (echo()) out += "@ERR posture $ch"
            }
            'H', 'K' -> {
                val up = ch == 'H'
                val rev = p("nzRev") != 0
                val sign = (if (up) 1f else -1f) * (if (rev) -1f else 1f)
                val upLim = (if (rev) p("nzMin") else p("nzMax")).toFloat()
                val dnLim = (if (rev) p("nzMax") else p("nzMin")).toFloat()
                when (p("nzMode")) {
                    0 -> { sweep = false; nzTarget = nozzle + sign * p("nzStep") }
                    1 -> { sweep = false; nzTarget = if (up) upLim else dnLim }
                    else -> { sweep = true; nzTarget = if (up) upLim else dnLim }
                }
                ev("$ch")
            }
            'M' -> { setPump(true, now); ev("M") }
            'n' -> { setPump(false, now); ev("n") }
            else -> {}
        }
    }

    private fun ext(line: String, now: Long, out: MutableList<String>) {
        val t = line.split(' ', ',').filter { it.isNotEmpty() }
        if (t.isEmpty()) return
        val cmd = t[0].uppercase()
        fun arg(i: Int, def: Int) = t.getOrNull(i)?.toIntOrNull() ?: def
        when (cmd) {
            "?", "INFO" -> out += "@INFO BOOLEAN-DOG 2.0-sim params=${ParamDefs.ALL.size} legs=4 joints=8 nozzle=1 pump=1"
            "PING" -> out += "@PONG"
            "STATUS" -> out += "@ST m=${mode.code} h=$heightVal p=${(pitchDeg * 10).roundToInt()} r=${(rollDeg * 10).roundToInt()} pu=${if (pump) 1 else 0} nz=${nozzle.roundToInt()} sw=${if (sweep) 1 else 0}"
            "JOINTS" -> out += "@J " + servo.joinToString(" ") { it.roundToInt().toString() }
            "LIST" -> {
                ParamDefs.ALL.forEach { out += "@P ${it.name} ${p(it.name)} ${it.min} ${it.max}" }
                out += "@END LIST"
            }
            "GET", "SET" -> {
                val def = t.getOrNull(1)?.let { ParamDefs.find(it) }
                if (def == null) { out += "@ERR param"; return }
                if (cmd == "SET") {
                    val v = t.getOrNull(2)?.toIntOrNull()
                    if (v == null) { out += "@ERR value"; return }
                    params[def.name] = v.coerceIn(def.min, def.max)
                }
                out += "@P ${def.name} ${p(def.name)} ${def.min} ${def.max}"
            }
            "SAVE" -> { saved.clear(); saved.putAll(params); out += "@OK SAVE" }
            "LOAD" -> { params.clear(); params.putAll(saved); out += "@OK LOAD" }
            "DEFAULTS" -> { params.clear(); params.putAll(ParamDefs.defaults()); out += "@OK DEFAULTS" }
            "ROLL" -> {
                val v = arg(1, 128).coerceIn(0, 255)
                val deg = (v - 128) / 127f * p("rollMax")
                if (postureOk(bodyZ(), pitchDeg, deg)) { rollDeg = deg; out += "@EV ROLL $v" } else out += "@ERR posture ROLL"
            }
            "LEG" -> {
                val mask = arg(1, 0) and 0xF
                val x = arg(2, 0).toFloat(); val z = arg(3, 0).toFloat()
                val ms = arg(4, p("trn")).coerceIn(0, 10000).toLong()
                val zb = bodyZ()
                for (l in 0..3) if (mask and (1 shl l) != 0 && !reachable(p("xNeu") + x, legBaseZ(l, zb, pitchDeg, rollDeg) - z)) {
                    out += "@ERR reach"; return
                }
                enterManual()
                for (l in 0..3) if (mask and (1 shl l) != 0) { legs[l].x.go(x, ms, now); legs[l].z.go(z, ms, now) }
                out += "@OK LEG"
            }
            "JNT" -> {
                val mask = arg(1, 0) and 0xF
                val dh = arg(2, 0).coerceIn(-60, 60).toFloat(); val dk = arg(3, 0).coerceIn(-60, 60).toFloat()
                val ms = arg(4, p("trn")).coerceIn(0, 10000).toLong()
                enterManual()
                for (l in 0..3) if (mask and (1 shl l) != 0) { legs[l].dh.go(dh, ms, now); legs[l].dk.go(dk, ms, now) }
                out += "@OK JNT"
            }
            "NEUTRAL" -> { stopHome(arg(1, p("trn")).coerceIn(0, 10000).toLong(), now); out += "@OK NEUTRAL" }
            "NZ" -> { sweep = false; nzTarget = arg(1, p("nzHome")).toFloat(); out += "@OK NZ" }
            "NZH" -> { sweep = false; nzTarget = nozzle; out += "@OK NZH" }
            "SWEEP" -> {
                sweep = arg(1, 1) != 0
                nzTarget = if (sweep) (if (p("nzRev") != 0) p("nzMin") else p("nzMax")).toFloat() else nozzle
                out += "@OK SWEEP"
            }
            "CAL" -> { if (mode.isGait) freeze(); raw.fill(-1); mode = RobotMode.CAL; out += "@OK CAL" }
            "RAW" -> {
                if (mode != RobotMode.CAL) { out += "@ERR RAW needs \$CAL"; return }
                val j = arg(1, -1); val a = arg(2, -1)
                if (j !in 0..8) { out += "@ERR joint"; return }
                raw[j] = if (a < 0) -1 else a.coerceIn(0, 180)
                out += "@OK RAW"
            }
            else -> out += "@ERR unknown"
        }
    }

    /** Align the preview with the state reported by a real robot (@ST). */
    fun syncStatus(s: com.booleanrobotics.motionstudio.protocol.Reply.Status) {
        heightVal = s.height.coerceIn(0, 255)
        pitchDeg = s.pitchTenths / 10f
        rollDeg = s.rollTenths / 10f
        pump = s.pump
        nozzle = s.nozzle.toFloat(); nzTarget = nozzle
        sweep = s.sweep
        val m = RobotMode.of(s.mode)
        if (m.isGait) { mode = m; gaitStart = lastTick - 10_000 } else if (m == RobotMode.STAND) mode = m
    }

    /** Copy parameters reported by a real robot so the preview matches its geometry. */
    fun adoptParams(p: Map<String, Int>) { params.putAll(p) }

    companion object {
        const val RAD = (180.0 / PI).toFloat()
        val LEG_NAMES = listOf("FL", "FR", "BL", "BR")
        val JOINTS = ParamDefs.JOINTS
        val TROT_OFS = floatArrayOf(0f, 0.5f, 0.5f, 0f)
        val CRAWL_OFS = floatArrayOf(0f, 0.5f, 0.75f, 0.25f)
    }
}
