package com.booleanrobotics.motionstudio

import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionRecorder
import com.booleanrobotics.motionstudio.motion.MotionStep
import com.booleanrobotics.motionstudio.motion.RecEvent
import com.booleanrobotics.motionstudio.motion.TimingMode
import com.booleanrobotics.motionstudio.protocol.Cmd
import com.booleanrobotics.motionstudio.protocol.Legs
import com.booleanrobotics.motionstudio.protocol.ParamDefs
import com.booleanrobotics.motionstudio.protocol.Reply
import com.booleanrobotics.motionstudio.robot.RobotMode
import com.booleanrobotics.motionstudio.robot.RobotModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CoreLogicTest {

    @Test fun probeHasNoLegacyLetters() {
        // The firmware probe must never contain a letter the original firmware reacts to.
        assertTrue(Cmd.PROBE.none { it.isLetter() })
    }

    @Test fun legacyCommandsMatchSpec() {
        assertEquals(setOf("F", "B", "E", "L", "S", "Q", "P", "H", "K", "M", "n"), Cmd.LEGACY_SINGLE)
        assertEquals("J255", Cmd.height(999))
        assertEquals("G0", Cmd.pitch(-4))
    }

    @Test fun parsesReplies() {
        assertEquals(Reply.Param("L1", 55, 20, 250), Reply.parse("@P L1 55 20 250"))
        val st = Reply.parse("@ST m=1 h=141 p=-25 r=0 pu=1 nz=90 sw=0") as Reply.Status
        assertEquals(1, st.mode); assertEquals(-25, st.pitchTenths); assertTrue(st.pump)
        assertTrue(Reply.parse("@INFO BOOLEAN-DOG 2.0 params=60") is Reply.Info)
        assertTrue(Reply.parse("@INFO SOMETHING-ELSE") is Reply.Other)
        assertEquals(Reply.ListEnd, Reply.parse("@END LIST"))
    }

    @Test fun legMasks() {
        assertEquals(listOf(Legs.FL, Legs.BR), Legs.legsIn(Legs.DIAG_A))
        assertEquals(listOf(Legs.FR, Legs.BL), Legs.legsIn(Legs.DIAG_B))
    }

    @Test fun simAnswersProbeAndList() {
        val m = RobotModel()
        assertTrue(m.apply("\$?", 0).single().startsWith("@INFO BOOLEAN-DOG"))
        val list = m.apply("\$LIST", 0)
        assertEquals(ParamDefs.ALL.size + 1, list.size)
        assertEquals("@END LIST", list.last())
    }

    @Test fun heightAndPitchParsing() {
        val m = RobotModel()
        m.apply("J200", 0)
        assertEquals(200, m.heightVal)
        // concatenated legacy commands like a phone app might send
        m.apply("J100G128", 0)
        assertEquals(100, m.heightVal)
        assertEquals(0f, m.pitchDeg, 0.01f)
    }

    @Test fun unsafePostureIsRejected() {
        val m = RobotModel()
        m.apply("J255", 0)                          // highest
        val r = m.apply("G255", 0)                  // + max pitch would push front legs past zMax
        assertTrue(r.single().startsWith("@ERR posture"))
        assertEquals(0f, m.pitchDeg, 0.01f)
        m.apply("J128", 0)
        assertTrue(m.apply("G255", 0).single().startsWith("@EV"))
        assertEquals(15f, m.pitchDeg, 0.01f)
    }

    @Test fun pitchStepCommands() {
        val m = RobotModel()
        m.apply("J128", 0)
        m.apply("Q", 0); m.apply("Q", 0)
        assertEquals(4f, m.pitchDeg, 0.01f)
        m.apply("P", 0)
        assertEquals(2f, m.pitchDeg, 0.01f)
    }

    @Test fun gaitAndStop() {
        val m = RobotModel()
        m.apply("F", 0)
        assertEquals(RobotMode.TROT_F, m.mode)
        m.tick(1000)
        val lifted = m.snapshot().legs.count { it.lift > 0.5f }
        assertTrue("diagonal pair should be in the air during trot", lifted in 0..2)
        m.apply("S", 1000)
        assertEquals(RobotMode.STAND, m.mode)
        m.tick(3000)
        assertTrue(m.snapshot().legs.all { it.lift < 0.01f && it.reachable })
    }

    @Test fun trotLiftsOnlyDiagonalPairs() {
        val m = RobotModel()
        m.apply("F", 0)
        for (t in 0L..3000L step 20L) {
            m.tick(t)
            val up = m.snapshot().legs.mapIndexedNotNull { i, l -> if (l.lift > 0.5f) i else null }.toSet()
            assertTrue("unexpected lifted set $up at $t", up.isEmpty() || up == setOf(0, 3) || up == setOf(1, 2))
        }
    }

    @Test fun crawlLiftsOneLegAtATime() {
        val m = RobotModel()
        m.apply("E", 0)
        for (t in 0L..6000L step 20L) {
            m.tick(t)
            assertTrue(m.snapshot().legs.count { it.lift > 0.5f } <= 1)
        }
    }

    @Test fun pumpAndNozzle() {
        val m = RobotModel()
        m.apply("M", 0); assertTrue(m.pump)
        m.apply("n", 0); assertFalse(m.pump)
        m.apply("H", 0)                // default nzMode 2 = auto sweep
        assertTrue(m.sweep)
        m.tick(20_000)
        val a = m.nozzle
        assertTrue(a in 30f..150f)
        m.apply("\$NZH", 20_000)
        assertFalse(m.sweep)
    }

    @Test fun legCommandValidatesReach() {
        val m = RobotModel()
        assertEquals("@OK LEG", m.apply("\$LEG 1 0 25 0", 0).single())
        assertEquals(RobotMode.MANUAL, m.mode)
        assertEquals("@ERR reach", m.apply("\$LEG 1 300 0 0", 0).single())
    }

    @Test fun setParamClampsAndRoundTrips() {
        val m = RobotModel()
        assertEquals("@P FLh_off 90 -90 90", m.apply("\$SET FLh_off 500", 0).single())
        m.apply("\$SAVE", 0)
        m.apply("\$SET FLh_off 3", 0)
        m.apply("\$LOAD", 0)
        assertEquals(90, m.params["FLh_off"])
        assertEquals("@ERR param", m.apply("\$SET nope 1", 0).single())
    }

    @Test fun recorderCompactsSliderBursts() {
        val ev = listOf(
            RecEvent("F", 0), RecEvent("S", 1000),
            RecEvent("J100", 1500), RecEvent("J110", 1570), RecEvent("J120", 1640),
            RecEvent("H", 3000),
        )
        val steps = MotionRecorder.toSteps(ev, 4000, compact = true)
        assertEquals(listOf("F", "S", "J120", "H"), steps.map { it.command })
        assertEquals(1000, steps[0].holdMs)
        assertEquals(140, steps[2].transitionMs)
        assertEquals(3000 - 1640, steps[2].holdMs)
        assertEquals(1000, steps[3].holdMs)
        assertEquals(6, MotionRecorder.toSteps(ev, 4000, compact = false).size)
    }

    @Test fun globalTimingOverridesSteps() {
        val m = Motion(
            timingMode = TimingMode.GLOBAL, globalTransitionMs = 100, globalHoldMs = 400, repeat = 2,
            steps = listOf(MotionStep(command = "F", transitionMs = 5000, holdMs = 5000, repeat = 3)),
        )
        assertEquals((100 + 400) * 3L * 2, m.durationMs())
    }

    @Test fun standPoseMatchesFirmware() {
        // Values printed by firmware/test/host_test.cpp for the default parameters.
        val m = RobotModel()
        m.tick(100)
        val s = m.snapshot().servo
        assertEquals(41.4f, s[0], 0.2f); assertEquals(88.1f, s[1], 0.2f)
        assertEquals(138.5f, s[2], 0.2f); assertEquals(91.8f, s[3], 0.2f)
    }

    @Test fun paramTableMirrorsFirmware() {
        // Parse firmware/BooleanRobotDog/Params.h and compare with ParamDefs.
        val f = listOf("../../firmware/BooleanRobotDog/Params.h", "../firmware/BooleanRobotDog/Params.h")
            .map { java.io.File(it) }.firstOrNull { it.exists() } ?: error("firmware Params.h not found")
        val text = f.readText()
        val names = mutableListOf<String>()
        Regex("""JOINT_PARAMS\(X, (\w+),\s*(-?\d)\)""").findAll(text).forEach { mr ->
            val j = mr.groupValues[1]
            names += listOf("${j}_off", "${j}_dir", "${j}_min", "${j}_max")
        }
        Regex("""X\((\w+), (-?\d+), (-?\d+), (-?\d+)\)""").findAll(text).forEach { mr ->
            val n = mr.groupValues[1]
            if (n.startsWith("J##")) return@forEach
            names += n
            val d = ParamDefs.find(n) ?: error("param $n missing in app")
            assertEquals("min $n", mr.groupValues[2].toInt(), d.min)
            assertEquals("max $n", mr.groupValues[3].toInt(), d.max)
            assertEquals("default $n", mr.groupValues[4].toInt(), d.default)
        }
        assertEquals(ParamDefs.ALL.map { it.name }, names)
    }
}
