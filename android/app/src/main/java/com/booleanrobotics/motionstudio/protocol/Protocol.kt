package com.booleanrobotics.motionstudio.protocol

/**
 * Command protocol for the robot dog.
 *
 * LEGACY commands are the single-character commands of the original firmware and
 * are always available. EXTENSION commands start with '$' and only exist in the
 * BOOLEAN-DOG firmware 2.x. The app never sends an extension command to a robot
 * whose firmware has not answered the "$?" probe (the probe contains no letters,
 * so an old firmware cannot misinterpret it as a movement command).
 */
object Cmd {
    const val TROT_FORWARD = "F"
    const val TROT_BACKWARD = "B"
    const val CRAWL_FORWARD = "E"
    const val CRAWL_BACKWARD = "L"
    const val STOP = "S"
    const val PITCH_UP = "Q"
    const val PITCH_DOWN = "P"
    const val NOZZLE_UP = "H"
    const val NOZZLE_DOWN = "K"
    const val PUMP_ON = "M"
    const val PUMP_OFF = "n"

    fun height(v: Int) = "J${v.coerceIn(0, 255)}"
    fun pitch(v: Int) = "G${v.coerceIn(0, 255)}"

    // ---- Extension (firmware 2.x) ----
    const val PROBE = "\$?"
    const val PING = "\$PING"
    const val STATUS = "\$STATUS"
    const val LIST = "\$LIST"
    const val SAVE = "\$SAVE"
    const val LOAD = "\$LOAD"
    const val DEFAULTS = "\$DEFAULTS"
    const val CAL = "\$CAL"
    const val NOZZLE_HOLD = "\$NZH"

    fun roll(v: Int) = "\$ROLL ${v.coerceIn(0, 255)}"
    fun set(name: String, value: Int) = "\$SET $name $value"
    fun leg(mask: Int, x: Int, z: Int, ms: Int) = "\$LEG $mask $x $z $ms"
    fun joint(mask: Int, dHip: Int, dKnee: Int, ms: Int) = "\$JNT $mask $dHip $dKnee $ms"
    fun neutral(ms: Int) = "\$NEUTRAL $ms"
    fun nozzle(angle: Int) = "\$NZ ${angle.coerceIn(0, 180)}"
    fun sweep(on: Boolean) = "\$SWEEP ${if (on) 1 else 0}"
    fun raw(joint: Int, angle: Int) = "\$RAW $joint $angle"

    fun isExtension(cmd: String) = cmd.startsWith("$")

    val LEGACY_SINGLE = setOf("F", "B", "E", "L", "S", "Q", "P", "H", "K", "M", "n")

    /** Human readable label for a command (used in recorder, timeline, console). */
    fun describe(cmd: String): String {
        val c = cmd.trim()
        return when {
            c == TROT_FORWARD -> "Forward trot"
            c == TROT_BACKWARD -> "Backward trot"
            c == CRAWL_FORWARD -> "Forward crawl"
            c == CRAWL_BACKWARD -> "Backward crawl"
            c == STOP -> "Stop / home"
            c == PITCH_UP -> "Pitch up step"
            c == PITCH_DOWN -> "Pitch down step"
            c == NOZZLE_UP -> "Nozzle up"
            c == NOZZLE_DOWN -> "Nozzle down"
            c == PUMP_ON -> "PUMP ON"
            c == PUMP_OFF -> "Pump off"
            c.startsWith("J") -> "Body height ${c.drop(1)}"
            c.startsWith("G") -> "Body pitch ${c.drop(1)}"
            c.startsWith("\$ROLL") -> "Body roll ${c.substringAfter(' ')}"
            c.startsWith("\$LEG") -> describeLeg(c)
            c.startsWith("\$JNT") -> describeJoint(c)
            c.startsWith("\$NEUTRAL") -> "All legs neutral"
            c.startsWith("\$NZH") -> "Nozzle hold"
            c.startsWith("\$NZ") -> "Nozzle angle ${c.substringAfter(' ')}°"
            c.startsWith("\$SWEEP") -> if (c.endsWith("1")) "Nozzle sweep on" else "Nozzle sweep off"
            else -> c
        }
    }

    private fun describeLeg(c: String): String {
        val p = c.split(' ')
        val mask = p.getOrNull(1)?.toIntOrNull() ?: 0
        val x = p.getOrNull(2)?.toIntOrNull() ?: 0
        val z = p.getOrNull(3)?.toIntOrNull() ?: 0
        return "${Legs.maskName(mask)} foot x=$x z=$z"
    }

    private fun describeJoint(c: String): String {
        val p = c.split(' ')
        val mask = p.getOrNull(1)?.toIntOrNull() ?: 0
        return "${Legs.maskName(mask)} hip ${p.getOrNull(2)}° knee ${p.getOrNull(3)}°"
    }
}

/** Leg indices and bit masks shared with the firmware. */
object Legs {
    const val FL = 0
    const val FR = 1
    const val BL = 2
    const val BR = 3
    val NAMES = listOf("FL", "FR", "BL", "BR")
    val LONG_NAMES = listOf("Front Left", "Front Right", "Back Left", "Back Right")

    fun bit(leg: Int) = 1 shl leg
    const val ALL = 0b1111
    const val FRONT = 0b0011
    const val REAR = 0b1100
    const val DIAG_A = 0b1001 // FL + BR
    const val DIAG_B = 0b0110 // FR + BL
    const val LEFT = 0b0101
    const val RIGHT = 0b1010

    fun legsIn(mask: Int) = (0..3).filter { mask and bit(it) != 0 }

    fun maskName(mask: Int): String = when (mask) {
        ALL -> "All legs"
        FRONT -> "Front legs"
        REAR -> "Rear legs"
        DIAG_A -> "Diagonal A (FL+BR)"
        DIAG_B -> "Diagonal B (FR+BL)"
        LEFT -> "Left legs"
        RIGHT -> "Right legs"
        else -> legsIn(mask).joinToString("+") { NAMES[it] }.ifEmpty { "No leg" }
    }
}

enum class FirmwareKind { UNKNOWN, LEGACY, BMS_V2 }

/** Parsed reply lines from the firmware. */
sealed interface Reply {
    data class Info(val version: String, val raw: String) : Reply
    data class Param(val name: String, val value: Int, val min: Int, val max: Int) : Reply
    data object ListEnd : Reply
    data class Status(
        val mode: Int, val height: Int, val pitchTenths: Int, val rollTenths: Int,
        val pump: Boolean, val nozzle: Int, val sweep: Boolean,
    ) : Reply
    data class Ok(val what: String) : Reply
    data class Error(val what: String) : Reply
    data class Event(val what: String) : Reply
    data class Joints(val angles: List<Int>) : Reply
    data object Pong : Reply
    data class Other(val raw: String) : Reply

    companion object {
        fun parse(line: String): Reply {
            val l = line.trim()
            val parts = l.split(' ').filter { it.isNotEmpty() }
            return when (parts.firstOrNull()) {
                "@INFO" -> if (parts.getOrNull(1) == "BOOLEAN-DOG") Info(parts.getOrElse(2) { "?" }, l) else Other(l)
                "@P" -> {
                    val v = parts.drop(2).map { it.toIntOrNull() }
                    if (parts.size >= 5 && v.all { it != null }) Param(parts[1], v[0]!!, v[1]!!, v[2]!!) else Other(l)
                }
                "@END" -> if (parts.getOrNull(1) == "LIST") ListEnd else Other(l)
                "@ST" -> {
                    val kv = parts.drop(1).mapNotNull {
                        val i = it.indexOf('=')
                        if (i > 0) it.substring(0, i) to (it.substring(i + 1).toIntOrNull() ?: 0) else null
                    }.toMap()
                    Status(
                        kv["m"] ?: 0, kv["h"] ?: 0, kv["p"] ?: 0, kv["r"] ?: 0,
                        (kv["pu"] ?: 0) != 0, kv["nz"] ?: 90, (kv["sw"] ?: 0) != 0,
                    )
                }
                "@OK" -> Ok(l.removePrefix("@OK").trim())
                "@ERR" -> Error(l.removePrefix("@ERR").trim())
                "@EV" -> Event(l.removePrefix("@EV").trim())
                "@J" -> Joints(parts.drop(1).mapNotNull { it.toIntOrNull() })
                "@PONG" -> Pong
                else -> Other(l)
            }
        }
    }
}
