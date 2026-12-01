package com.booleanrobotics.motionstudio.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.booleanrobotics.motionstudio.BmsApp
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.MotionRecorder
import com.booleanrobotics.motionstudio.motion.StepType
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.Legs
import com.booleanrobotics.motionstudio.robot.Target
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

/** Shared ViewModel: thin layer that exposes the app services to Compose screens. */
class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val c = (app as BmsApp).container
    val robot = c.robot
    val settings = c.settings
    val library = c.library
    val player = c.player
    val recorder = c.recorder

    val motions = library.motions.stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())
    val profiles = library.profiles.stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())

    fun estop() {
        player.stop(sendStop = false)
        robot.emergencyStop()
    }

    fun send(cmd: String) = robot.sendUser(cmd)

    fun motionName(id: Long) = motions.value.firstOrNull { it.id == id }?.name

    // ------------------------------------------------------------ library
    fun save(m: Motion, done: (Long) -> Unit = {}) = viewModelScope.launch { done(library.save(m)) }
    fun delete(id: Long) = viewModelScope.launch {
        val users = motions.value.filter { m -> m.steps.any { it.type == StepType.MOTION && it.motionId == id } }
        library.delete(id)
        if (users.isNotEmpty()) robot.notify("Note: used by ${users.joinToString { it.name }} — those steps now show as missing")
    }
    fun duplicate(id: Long) = viewModelScope.launch { library.duplicate(id) }
    fun rename(id: Long, name: String) = viewModelScope.launch { library.rename(id, name) }
    fun favorite(id: Long, fav: Boolean) = viewModelScope.launch { library.setFavorite(id, fav) }

    fun saveRecording(name: String, description: String, category: String, compact: Boolean, done: (Long) -> Unit) {
        val st = recorder.state.value
        val steps = MotionRecorder.toSteps(st.events, st.elapsedMs, compact)
        save(Motion(name = name, description = description, category = category, kind = MotionKind.RECORDING, steps = steps)) {
            recorder.discard(); done(it)
        }
    }

    /** True when a routine needs a safety confirmation before running on the real robot. */
    fun needsConfirmation(m: Motion): String? {
        if (robot.target.value == Target.SIM || !settings.value.confirmRoutines) return null
        val reasons = mutableListOf<String>()
        if (m.usesPumpOn) reasons += "turns the PUMP ON"
        val multiLift = m.steps.any { s ->
            s.commands.any { c ->
                val p = c.split(' ')
                c.startsWith("\$LEG") && (p.getOrNull(3)?.toIntOrNull() ?: 0) > 0 &&
                    Legs.legsIn(p.getOrNull(1)?.toIntOrNull() ?: 0).size >= 2
            }
        }
        if (multiLift) reasons += "lifts two or more legs at once (robot may tip over)"
        if (m.steps.any { s -> s.commands.any { it in setOf(Cmd.TROT_FORWARD, Cmd.TROT_BACKWARD, Cmd.CRAWL_FORWARD, Cmd.CRAWL_BACKWARD) } })
            reasons += "makes the robot walk"
        if (m.loop) reasons += "loops until you press STOP"
        return if (reasons.isEmpty()) null else "This routine " + reasons.joinToString(", ") + "."
    }
}
