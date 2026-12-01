package com.booleanrobotics.motionstudio.motion

import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.robot.CmdSource
import com.booleanrobotics.motionstudio.robot.SentCommand
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

enum class RecStatus { IDLE, RECORDING, PAUSED, STOPPED }

data class RecEvent(val command: String, val atMs: Long)

data class RecorderState(
    val status: RecStatus = RecStatus.IDLE,
    val elapsedMs: Long = 0,
    val events: List<RecEvent> = emptyList(),
)

/**
 * Records the actual robot commands the user sends (from any screen), with
 * timestamps on a pause-aware timeline. Playback commands are never recorded.
 */
class MotionRecorder(private val sent: Flow<SentCommand>, private val scope: CoroutineScope) {
    private val _state = MutableStateFlow(RecorderState())
    val state: StateFlow<RecorderState> = _state.asStateFlow()

    private var collectJob: Job? = null
    private var clockJob: Job? = null
    private var accumulated = 0L
    private var segmentStart = 0L

    private fun now() = System.currentTimeMillis()
    private fun elapsed(): Long = accumulated + if (_state.value.status == RecStatus.RECORDING) now() - segmentStart else 0

    fun start() {
        accumulated = 0
        segmentStart = now()
        _state.value = RecorderState(RecStatus.RECORDING)
        collectJob?.cancel()
        collectJob = scope.launch {
            sent.collect { sc ->
                if (sc.source == CmdSource.USER && _state.value.status == RecStatus.RECORDING) {
                    val t = elapsed()
                    _state.update { it.copy(events = it.events + RecEvent(sc.cmd, t)) }
                }
            }
        }
        clockJob?.cancel()
        clockJob = scope.launch {
            while (isActive) { _state.update { it.copy(elapsedMs = elapsed()) }; delay(100) }
        }
    }

    fun pause() {
        if (_state.value.status != RecStatus.RECORDING) return
        accumulated = elapsed()
        _state.update { it.copy(status = RecStatus.PAUSED, elapsedMs = accumulated) }
    }

    fun resume() {
        if (_state.value.status != RecStatus.PAUSED) return
        segmentStart = now()
        _state.update { it.copy(status = RecStatus.RECORDING) }
    }

    fun stop() {
        if (_state.value.status != RecStatus.RECORDING && _state.value.status != RecStatus.PAUSED) return
        val total = elapsed()
        accumulated = total
        collectJob?.cancel(); clockJob?.cancel()
        _state.update { it.copy(status = RecStatus.STOPPED, elapsedMs = total) }
    }

    fun discard() {
        collectJob?.cancel(); clockJob?.cancel()
        _state.value = RecorderState()
    }

    fun removeEvent(index: Int) = _state.update { s -> s.copy(events = s.events.filterIndexed { i, _ -> i != index }) }

    companion object {
        private val SLIDER = listOf(Regex("J\\d+"), Regex("G\\d+"), Regex("\\\$ROLL \\d+"))
        private fun sliderKind(c: String) = SLIDER.indexOfFirst { it.matches(c) }

        /**
         * Convert recorded events to timeline steps. Each step holds until the next
         * command. With [compact], a burst of slider values (J/G/ROLL) becomes one
         * step whose transition time covers the burst, which the player re-creates
         * by interpolation.
         */
        fun toSteps(events: List<RecEvent>, totalMs: Long, compact: Boolean): List<MotionStep> {
            if (events.isEmpty()) return emptyList()
            data class Grp(val cmd: String, val start: Long, val end: Long)
            val groups = mutableListOf<Grp>()
            for (e in events) {
                val last = groups.lastOrNull()
                val k = sliderKind(e.command)
                if (compact && last != null && k >= 0 && sliderKind(last.cmd) == k && e.atMs - last.end < 400) {
                    groups[groups.size - 1] = last.copy(cmd = e.command, end = e.atMs)
                } else groups += Grp(e.command, e.atMs, e.atMs)
            }
            return groups.mapIndexed { i, g ->
                val nextStart = groups.getOrNull(i + 1)?.start ?: maxOf(totalMs, g.end + 300)
                MotionStep(
                    type = StepType.COMMAND,
                    command = g.cmd,
                    label = Cmd.describe(g.cmd),
                    transitionMs = (g.end - g.start).toInt(),
                    holdMs = (nextStart - g.end).toInt().coerceAtLeast(0),
                )
            }
        }
    }
}
