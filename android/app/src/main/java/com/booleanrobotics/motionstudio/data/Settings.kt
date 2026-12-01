package com.booleanrobotics.motionstudio.data

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class AppSettings(
    val robotName: String = "BOOLEAN Fire Dog",
    /** Appended after legacy commands. "\n" is safe for parseInt-style firmware. */
    val terminator: String = "\n",
    val confirmUnstable: Boolean = true,
    val confirmRoutines: Boolean = true,
    val estopPumpOff: Boolean = true,
    val heightStep: Int = 8,
    val pitchStep: Int = 8,
    val sliderThrottleMs: Int = 70,
    val assumeV2: Boolean = false,
    val keepAlive: Boolean = true,
    val autoReconnect: Boolean = false,
    val lastDevice: String = "",
    val lastDeviceName: String = "",
)

/** Small key/value settings store (SharedPreferences) exposed as a StateFlow. */
class SettingsStore(context: Context) {
    private val prefs = context.getSharedPreferences("bms_settings", Context.MODE_PRIVATE)
    private val _state = MutableStateFlow(load())
    val state: StateFlow<AppSettings> = _state.asStateFlow()
    val value get() = _state.value

    private fun load() = AppSettings(
        robotName = prefs.getString("robotName", null) ?: AppSettings().robotName,
        terminator = prefs.getString("terminator", null) ?: "\n",
        confirmUnstable = prefs.getBoolean("confirmUnstable", true),
        confirmRoutines = prefs.getBoolean("confirmRoutines", true),
        estopPumpOff = prefs.getBoolean("estopPumpOff", true),
        heightStep = prefs.getInt("heightStep", 8),
        pitchStep = prefs.getInt("pitchStep", 8),
        sliderThrottleMs = prefs.getInt("sliderThrottleMs", 70),
        assumeV2 = prefs.getBoolean("assumeV2", false),
        keepAlive = prefs.getBoolean("keepAlive", true),
        autoReconnect = prefs.getBoolean("autoReconnect", false),
        lastDevice = prefs.getString("lastDevice", "") ?: "",
        lastDeviceName = prefs.getString("lastDeviceName", "") ?: "",
    )

    fun update(f: (AppSettings) -> AppSettings) {
        val s = f(_state.value)
        prefs.edit()
            .putString("robotName", s.robotName)
            .putString("terminator", s.terminator)
            .putBoolean("confirmUnstable", s.confirmUnstable)
            .putBoolean("confirmRoutines", s.confirmRoutines)
            .putBoolean("estopPumpOff", s.estopPumpOff)
            .putInt("heightStep", s.heightStep)
            .putInt("pitchStep", s.pitchStep)
            .putInt("sliderThrottleMs", s.sliderThrottleMs)
            .putBoolean("assumeV2", s.assumeV2)
            .putBoolean("keepAlive", s.keepAlive)
            .putBoolean("autoReconnect", s.autoReconnect)
            .putString("lastDevice", s.lastDevice)
            .putString("lastDeviceName", s.lastDeviceName)
            .apply()
        _state.value = s
    }
}
