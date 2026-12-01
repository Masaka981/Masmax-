package com.booleanrobotics.motionstudio

import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipeUp
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.isSelectable
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * Smoke test: opens every screen of the app (in simulator mode) and saves a screenshot.
 * A crash in any screen fails the test.
 */
@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class ScreensRenderTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()

    private fun settle(ms: Long = 1500) { rule.mainClock.advanceTimeBy(ms); Thread.sleep(150); rule.mainClock.advanceTimeBy(100) }
    private fun shot(name: String) { settle(); rule.onRoot().captureRoboImage("build/screenshots/$name.png") }
    private fun tap(text: String) { rule.onNode(hasText(text, substring = false)).performClick(); settle() }
    private fun nav(text: String) { rule.onNode(hasText(text) and isSelectable()).performClick(); settle() }
    private fun tapFirst(text: String) { rule.onAllNodes(hasText(text)).onFirst().performClick(); settle() }

    @Test fun everyScreenRenders() {
        rule.mainClock.autoAdvance = false
        settle(1000)
        shot("01_dashboard_disconnected")
        tapFirst("Simulator")
        settle(1500)
        shot("02_dashboard_sim")
        nav("Drive"); rule.onNode(hasText("Forward trot")).performClick(); settle(700); shot("03_drive_trot")
        rule.onRoot().performTouchInput { swipeUp(startY = bottom * 0.85f, endY = top + 10f, durationMillis = 300) }; shot("04_drive_posture")
        nav("Train"); shot("05_train_legs")
        nav("Groups"); shot("06_train_groups")
        nav("Joints"); shot("07_train_joints")
        nav("Studio"); shot("08_studio")
        tap("New dance"); shot("09_dance_editor")
        nav("Studio"); tapFirst("Recorder"); shot("10_recorder")
        nav("More"); shot("11_more")
        tap("Robot parameters"); settle(1500); shot("12_params")
        nav("More"); tap("Firefighting"); shot("13_fire")
        nav("More"); tap("Connection & console"); shot("14_connect")
        nav("More"); tap("Settings"); shot("15_settings")
        nav("More"); tap("Firmware compatibility"); shot("16_compat")
    }
}
