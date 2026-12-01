package com.booleanrobotics.motionstudio.link

import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow

sealed interface LinkState {
    data object Disconnected : LinkState
    data object Searching : LinkState
    data class Connecting(val name: String) : LinkState
    data class Connected(val name: String, val address: String) : LinkState
    data class Error(val message: String) : LinkState

    val label: String
        get() = when (this) {
            Disconnected -> "Disconnected"
            Searching -> "Searching"
            is Connecting -> "Connecting"
            is Connected -> "Connected"
            is Error -> "Communication error"
        }
}

data class BtDevice(val name: String, val address: String, val bonded: Boolean)

/** A byte pipe to the robot: Bluetooth for real hardware or the simulator. */
interface RobotLink {
    val state: StateFlow<LinkState>
    /** Complete text lines received from the robot (without line terminators). */
    val lines: SharedFlow<String>
    /** Queue raw text for sending. Returns false if the link is not connected. */
    fun send(text: String): Boolean
    fun disconnect()
}
