package com.booleanrobotics.motionstudio.link

import com.booleanrobotics.motionstudio.robot.RobotModel
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Simulated robot: commands go into a [RobotModel] that answers like the firmware. */
class SimLink(private val model: RobotModel, private val clock: () -> Long) : RobotLink {
    private val _state = MutableStateFlow<LinkState>(LinkState.Disconnected)
    override val state: StateFlow<LinkState> = _state.asStateFlow()
    override val lines = MutableSharedFlow<String>(extraBufferCapacity = 512)

    fun start() {
        model.reset(clock())
        _state.value = LinkState.Connected("Simulator", "sim")
    }

    override fun send(text: String): Boolean {
        if (_state.value !is LinkState.Connected) return false
        synchronized(model) {
            text.split('\n').filter { it.isNotBlank() }.forEach { cmd ->
                model.apply(cmd, clock()).forEach { lines.tryEmit(it) }
            }
        }
        return true
    }

    override fun disconnect() { _state.value = LinkState.Disconnected }
}
