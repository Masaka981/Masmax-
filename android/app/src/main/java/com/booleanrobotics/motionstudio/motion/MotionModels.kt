package com.booleanrobotics.motionstudio.motion

import com.booleanrobotics.motionstudio.protocol.Cmd
import kotlinx.serialization.Serializable

@Serializable
enum class MotionKind(val label: String) { RECORDING("Recording"), SEQUENCE("Sequence"), DANCE("Dance") }

@Serializable
enum class TimingMode(val label: String) { INDIVIDUAL("Individual timing"), GLOBAL("Global timing") }

@Serializable
enum class StepType { COMMAND, MOTION, WAIT }

/**
 * One timeline step.
 *  - COMMAND: one or more robot commands separated by ';' (sent together).
 *  - MOTION:  plays another saved motion (by id).
 *  - WAIT:    does nothing for holdMs.
 * transitionMs = time taken to reach the new state; holdMs = time the state is held.
 */
@Serializable
data class MotionStep(
    val type: StepType = StepType.COMMAND,
    val command: String = "",
    val motionId: Long = 0,
    val label: String = "",
    val transitionMs: Int = 0,
    val holdMs: Int = 500,
    val repeat: Int = 1,
    val note: String = "",
) {
    val commands: List<String> get() = command.split(';').map { it.trim() }.filter { it.isNotEmpty() }
    fun title(resolveMotion: (Long) -> String?): String = when (type) {
        StepType.COMMAND -> label.ifBlank { commands.joinToString(" + ") { Cmd.describe(it) } }
        StepType.MOTION -> "▶ " + (resolveMotion(motionId) ?: "Missing motion #$motionId")
        StepType.WAIT -> label.ifBlank { "Wait" }
    }
}

@Serializable
data class Motion(
    val id: Long = 0,
    val name: String = "Untitled",
    val description: String = "",
    val category: String = "General",
    val kind: MotionKind = MotionKind.SEQUENCE,
    val favorite: Boolean = false,
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis(),
    val timingMode: TimingMode = TimingMode.INDIVIDUAL,
    val globalTransitionMs: Int = 300,
    val globalHoldMs: Int = 700,
    val repeat: Int = 1,
    val loop: Boolean = false,
    val steps: List<MotionStep> = emptyList(),
) {
    fun effective(step: MotionStep) =
        if (timingMode == TimingMode.GLOBAL) step.copy(transitionMs = globalTransitionMs, holdMs = globalHoldMs) else step

    /** Duration of one pass, ignoring nested motions' own length (counted via [nested]). */
    fun durationMs(nested: (Long) -> Long = { 0 }): Long =
        steps.sumOf { s ->
            val e = effective(s)
            val one = when (s.type) {
                StepType.MOTION -> nested(s.motionId) + e.holdMs
                else -> (e.transitionMs + e.holdMs).toLong()
            }
            one * s.repeat.coerceAtLeast(1)
        } * repeat.coerceAtLeast(1)

    val usesPumpOn get() = steps.any { s -> s.commands.any { it == Cmd.PUMP_ON } }
    val usesExtension get() = steps.any { s -> s.commands.any { Cmd.isExtension(it) } }
}

@Serializable
data class LibraryBundle(
    val format: String = "boolean-motion-studio",
    val version: Int = 1,
    val exportedAt: Long = System.currentTimeMillis(),
    val motions: List<Motion> = emptyList(),
    val profiles: List<ParamProfile> = emptyList(),
)

@Serializable
data class ParamProfile(
    val id: Long = 0,
    val name: String,
    val createdAt: Long = System.currentTimeMillis(),
    val values: Map<String, Int>,
)

val DEFAULT_CATEGORIES = listOf("General", "Locomotion", "Posture", "Training", "Firefighting", "Dance", "Demo")
