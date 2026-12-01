package com.booleanrobotics.motionstudio.protocol

/**
 * Mirror of firmware/BooleanRobotDog/Params.h.
 * Used by the simulator and to give friendly labels to parameters read with $LIST.
 * When connected to a real robot, the min/max/value reported by the robot win.
 */
data class ParamDef(
    val name: String,
    val min: Int,
    val max: Int,
    val default: Int,
    val group: String,
    val label: String,
    val unit: String = "",
    val help: String = "",
)

object ParamDefs {
    const val G_JOINT = "Joint calibration"
    const val G_BEND = "Knee bend direction"
    const val G_GEOM = "Geometry"
    const val G_POSTURE = "Posture"
    const val G_GAIT = "Gait"
    const val G_NOZZLE = "Nozzle"
    const val G_SAFETY = "Safety & protocol"
    const val G_OTHER = "Other"

    val GROUP_ORDER = listOf(G_JOINT, G_BEND, G_GEOM, G_POSTURE, G_GAIT, G_NOZZLE, G_SAFETY, G_OTHER)

    val JOINTS = listOf("FLh", "FLk", "FRh", "FRk", "BLh", "BLk", "BRh", "BRk")
    fun jointLabel(j: String): String {
        val leg = Legs.LONG_NAMES[Legs.NAMES.indexOf(j.take(2))]
        return "$leg ${if (j[2] == 'h') "hip" else "knee"}"
    }

    val ALL: List<ParamDef> = buildList {
        for (j in JOINTS) {
            val dir = if (j[1] == 'L') 1 else -1
            val jl = jointLabel(j)
            add(ParamDef("${j}_off", -90, 90, 0, G_JOINT, "$jl offset", "°", "Trim so that servo 90° = neutral (hip: thigh vertical, knee: shin at 90° to thigh)."))
            add(ParamDef("${j}_dir", -1, 1, dir, G_JOINT, "$jl direction", "", "+1 normal, -1 inverted (mirrored servo)."))
            add(ParamDef("${j}_min", 0, 180, 10, G_JOINT, "$jl min", "°", "Lowest servo angle allowed."))
            add(ParamDef("${j}_max", 0, 180, 170, G_JOINT, "$jl max", "°", "Highest servo angle allowed."))
        }
        for (l in Legs.NAMES.indices) {
            add(ParamDef("${Legs.NAMES[l]}_bend", -1, 1, 1, G_BEND, "${Legs.LONG_NAMES[l]} knee bend", "", "+1 knee points backward, -1 forward."))
        }
        add(ParamDef("L1", 20, 250, 55, G_GEOM, "Thigh length", "mm", "Hip axis to knee axis."))
        add(ParamDef("L2", 20, 250, 60, G_GEOM, "Shin length", "mm", "Knee axis to foot tip."))
        add(ParamDef("bodyLen", 40, 500, 140, G_GEOM, "Body length", "mm", "Front hip axis to rear hip axis."))
        add(ParamDef("bodyWid", 20, 400, 80, G_GEOM, "Body width", "mm", "Left hip to right hip."))
        add(ParamDef("xNeu", -80, 80, 0, G_GEOM, "Neutral foot X", "mm", "Foot position forward of the hip when standing."))
        add(ParamDef("zMin", 15, 400, 55, G_POSTURE, "Lowest height (J0)", "mm"))
        add(ParamDef("zMax", 15, 400, 100, G_POSTURE, "Highest height (J255)", "mm"))
        add(ParamDef("zDef", 15, 400, 80, G_POSTURE, "Power-up height", "mm"))
        add(ParamDef("pitchMax", 0, 45, 15, G_POSTURE, "Max pitch (G0/G255)", "°"))
        add(ParamDef("pitchStep", 1, 15, 2, G_POSTURE, "Q/P pitch step", "°"))
        add(ParamDef("rollMax", 0, 45, 10, G_POSTURE, "Max roll", "°"))
        add(ParamDef("stepLen", 0, 150, 40, G_GAIT, "Step length", "mm"))
        add(ParamDef("stepHt", 0, 100, 20, G_GAIT, "Step height", "mm"))
        add(ParamDef("trotMs", 150, 5000, 600, G_GAIT, "Trot cycle", "ms"))
        add(ParamDef("crawlMs", 300, 10000, 2000, G_GAIT, "Crawl cycle", "ms"))
        add(ParamDef("tickMs", 10, 60, 20, G_GAIT, "Servo update period", "ms"))
        add(ParamDef("trn", 0, 5000, 300, G_GAIT, "Default smoothing", "ms", "Glide time for stop and training moves."))
        add(ParamDef("nzMin", 0, 180, 30, G_NOZZLE, "Nozzle min angle", "°"))
        add(ParamDef("nzMax", 0, 180, 150, G_NOZZLE, "Nozzle max angle", "°"))
        add(ParamDef("nzHome", 0, 180, 90, G_NOZZLE, "Nozzle home angle", "°"))
        add(ParamDef("nzMode", 0, 2, 2, G_NOZZLE, "H/K behaviour", "", "0 = step per press, 1 = move to limit, 2 = auto sweep between limits."))
        add(ParamDef("nzStep", 1, 90, 10, G_NOZZLE, "Nozzle step", "°"))
        add(ParamDef("nzSpeed", 1, 30, 2, G_NOZZLE, "Nozzle speed", "°/tick"))
        add(ParamDef("nzRev", 0, 1, 0, G_NOZZLE, "Reverse up/down", "", "1 = 'up' decreases the servo angle."))
        add(ParamDef("pumpMaxS", 0, 900, 0, G_SAFETY, "Pump auto-off", "s", "Pump turns itself off after this time. 0 = never."))
        add(ParamDef("stopPump", 0, 1, 0, G_SAFETY, "STOP also stops pump", "", "1 = the S command also turns the pump off."))
        add(ParamDef("btWdMs", 0, 30000, 0, G_SAFETY, "Link watchdog", "ms", "Stop walking if nothing is received for this long. 0 = off. The app sends a keep-alive every second."))
        add(ParamDef("echo", 0, 1, 1, G_SAFETY, "Feedback lines", "", "1 = robot reports accepted/rejected commands."))
    }

    private val byName = ALL.associateBy { it.name }
    fun find(name: String) = byName[name]
    fun defaults(): Map<String, Int> = ALL.associate { it.name to it.default }
}
