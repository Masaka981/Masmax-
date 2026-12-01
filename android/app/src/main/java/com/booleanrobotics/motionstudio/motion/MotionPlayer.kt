package com.booleanrobotics.motionstudio.motion

import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.robot.CmdSource
import com.booleanrobotics.motionstudio.robot.RobotRepository
import com.booleanrobotics.motionstudio.robot.SendResult
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlin.coroutines.coroutineContext
import kotlin.math.roundToInt

data class PlayerState(
    val motionId: Long = 0,
    val name: String = "",
    val playing: Boolean = false,
    val paused: Boolean = false,
    val preview: Boolean = false,
    val stepIndex: Int = -1,
    val stepLabel: String = "",
    val pass: Int = 0,
    val elapsedMs: Long = 0,
    val totalMs: Long = 0,
)

/**
 * Plays motions step by step with transition and hold timing.
 *
 * Transition handling (firmware-compatible):
 *  - J / G / $ROLL targets are interpolated by sending intermediate values.
 *  - $LEG / $JNT / $NEUTRAL get the transition time as their duration argument
 *    (the firmware glides the joints itself).
 *  - other commands are sent immediately and the transition time is waited.
 */
class MotionPlayer(
    private val repo: RobotRepository,
    private val lookup: suspend (Long) -> Motion?,
    private val scope: CoroutineScope,
) {
    private val _state = MutableStateFlow(PlayerState())
    val state: StateFlow<PlayerState> = _state.asStateFlow()
    private var job: Job? = null
    private var lastLocomotion: String? = null
    private var elapsedBase = 0L

    init {
        scope.launch {
            repo.linkState.collect { st ->
                if (st !is LinkState.Connected && _state.value.playing && !_state.value.preview) {
                    stop(sendStop = false)
                    repo.notify("Playback stopped: connection lost")
                }
            }
        }
    }

    fun play(motion: Motion, preview: Boolean = false, forceLoop: Boolean? = null) {
        stop(sendStop = false)
        val loop = forceLoop ?: motion.loop
        _state.value = PlayerState(motion.id, motion.name, playing = true, preview = preview)
        job = scope.launch {
            val total = estimate(motion)
            _state.update { it.copy(totalMs = total) }
            elapsedBase = 0
            var pass = 0
            try {
                do {
                    pass++
                    _state.update { it.copy(pass = pass) }
                    runMotion(motion, 0, preview)
                    delay(1) // never spin, even for an empty looping motion
                } while (loop && motion.steps.isNotEmpty() && coroutineContext.isActive)
            } finally {
                _state.update { it.copy(playing = false, paused = false, stepIndex = -1, stepLabel = "") }
            }
        }
    }

    fun pause() {
        if (!_state.value.playing || _state.value.paused) return
        _state.update { it.copy(paused = true) }
        if (lastLocomotion != null) send(Cmd.STOP, _state.value.preview)
    }

    fun resume() {
        if (!_state.value.paused) return
        lastLocomotion?.let { send(it, _state.value.preview) }
        _state.update { it.copy(paused = false) }
    }

    fun stop(sendStop: Boolean = true) {
        val wasPlaying = _state.value.playing
        val preview = _state.value.preview
        job?.cancel()
        job = null
        if (wasPlaying && sendStop) send(Cmd.STOP, preview)
        lastLocomotion = null
        _state.update { it.copy(playing = false, paused = false, stepIndex = -1) }
    }

    private suspend fun estimate(m: Motion, depth: Int = 0): Long {
        if (depth > 4) return 0
        val nested = HashMap<Long, Long>()
        for (s in m.steps) if (s.type == StepType.MOTION && s.motionId !in nested) {
            nested[s.motionId] = lookup(s.motionId)?.let { estimate(it, depth + 1) } ?: 0
        }
        return m.durationMs { nested[it] ?: 0 }
    }

    private suspend fun runMotion(m: Motion, depth: Int, preview: Boolean) {
        repeat(m.repeat.coerceAtLeast(1)) {
            m.steps.forEachIndexed { i, raw ->
                val s = m.effective(raw)
                repeat(s.repeat.coerceAtLeast(1)) {
                    if (depth == 0) _state.update { it.copy(stepIndex = i, stepLabel = raw.title { null }) }
                    when (s.type) {
                        StepType.COMMAND -> runCommands(s, preview)
                        StepType.MOTION -> {
                            val sub = lookup(s.motionId)
                            if (sub != null && depth < 4) runMotion(sub, depth + 1, preview)
                            hold(s.holdMs.toLong())
                        }
                        StepType.WAIT -> hold((s.transitionMs + s.holdMs).toLong())
                    }
                }
            }
        }
    }

    private fun send(cmd: String, preview: Boolean): SendResult = repo.send(cmd, CmdSource.PLAYBACK, preview)

    private suspend fun runCommands(s: MotionStep, preview: Boolean) {
        val tr = s.transitionMs.coerceAtLeast(0)
        val interp = mutableListOf<Interp>()
        for (c in s.commands) {
            when {
                tr > 0 && c.matches(Regex("J\\d{1,3}")) ->
                    interp += Interp("J", repo.model.heightVal, c.drop(1).toInt()) { Cmd.height(it) }
                tr > 0 && c.matches(Regex("G\\d{1,3}")) ->
                    interp += Interp("G", repo.pitchToValue(repo.model.pitchDeg), c.drop(1).toInt()) { Cmd.pitch(it) }
                tr > 0 && c.startsWith("\$ROLL") && repo.extensionAvailable ->
                    interp += Interp("R", repo.rollToValue(repo.model.rollDeg), c.substringAfter(' ').trim().toIntOrNull() ?: 128) { Cmd.roll(it) }
                else -> {
                    val out = withDuration(c, tr)
                    if (c in LOCOMOTION) lastLocomotion = c
                    if (c == Cmd.STOP) lastLocomotion = null
                    send(out, preview)
                }
            }
        }
        if (interp.isEmpty()) { hold(tr.toLong()); return }
        val frames = (tr / FRAME_MS).coerceAtLeast(1)
        val lastSent = HashMap<String, Int>()
        for (f in 1..frames) {
            for (ip in interp) {
                val v = (ip.from + (ip.to - ip.from) * (f.toFloat() / frames)).roundToInt()
                if (lastSent[ip.key] != v) { send(ip.make(v), preview); lastSent[ip.key] = v }
            }
            hold(FRAME_MS.toLong())
        }
    }

    /** Put the transition time into commands that take a duration argument. */
    private fun withDuration(c: String, tr: Int): String {
        if (tr <= 0) return c
        val p = c.split(' ').filter { it.isNotEmpty() }.toMutableList()
        val idx = when (p.firstOrNull()?.uppercase()) {
            "\$LEG", "\$JNT" -> 4
            "\$NEUTRAL" -> 1
            else -> return c
        }
        while (p.size <= idx) p += "0"
        p[idx] = tr.toString()
        return p.joinToString(" ")
    }

    /** Wait ms of timeline time; time spent paused does not count. */
    private suspend fun hold(ms: Long) {
        var left = ms
        while (left > 0) {
            val chunk = minOf(20L, left)
            delay(chunk)
            if (!_state.value.paused) {
                left -= chunk
                elapsedBase += chunk
                _state.update { it.copy(elapsedMs = elapsedBase) }
            }
        }
        while (_state.value.paused) delay(20)
    }

    private class Interp(val key: String, val from: Int, val to: Int, val make: (Int) -> String)

    companion object {
        const val FRAME_MS = 60
        val LOCOMOTION = setOf(Cmd.TROT_FORWARD, Cmd.TROT_BACKWARD, Cmd.CRAWL_FORWARD, Cmd.CRAWL_BACKWARD)
    }
}
