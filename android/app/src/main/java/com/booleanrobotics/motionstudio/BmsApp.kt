package com.booleanrobotics.motionstudio

import android.app.Application
import com.booleanrobotics.motionstudio.data.AppDatabase
import com.booleanrobotics.motionstudio.data.LibraryRepository
import com.booleanrobotics.motionstudio.data.SettingsStore
import com.booleanrobotics.motionstudio.motion.MotionPlayer
import com.booleanrobotics.motionstudio.motion.MotionRecorder
import com.booleanrobotics.motionstudio.robot.RobotRepository
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob

/** Manual dependency container: one instance of each service for the whole app. */
class AppContainer(app: Application) {
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    val settings = SettingsStore(app)
    val db = AppDatabase.build(app)
    val library = LibraryRepository(db)
    val robot = RobotRepository(app, settings, scope)
    val player = MotionPlayer(robot, { library.get(it) }, scope)
    val recorder = MotionRecorder(robot.sent, scope)
}

class BmsApp : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
