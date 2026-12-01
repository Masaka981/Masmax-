package com.booleanrobotics.motionstudio.data

import com.booleanrobotics.motionstudio.motion.LibraryBundle
import com.booleanrobotics.motionstudio.motion.Motion
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.MotionStep
import com.booleanrobotics.motionstudio.motion.ParamProfile
import com.booleanrobotics.motionstudio.motion.StepType
import com.booleanrobotics.motionstudio.motion.TimingMode
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.builtins.MapSerializer
import kotlinx.serialization.builtins.serializer
import kotlinx.serialization.json.Json

/** Motion library + parameter profiles, persisted with Room. */
class LibraryRepository(private val db: AppDatabase) {

    private val stepsSer = ListSerializer(MotionStep.serializer())
    private val mapSer = MapSerializer(String.serializer(), Int.serializer())

    val motions: Flow<List<Motion>> = db.motions().observeAll().map { list -> list.map { it.toMotion() } }
    val profiles: Flow<List<ParamProfile>> = db.profiles().observeAll().map { list -> list.map { it.toProfile() } }

    suspend fun get(id: Long): Motion? = db.motions().get(id)?.toMotion()

    suspend fun save(m: Motion): Long {
        val e = m.copy(updatedAt = System.currentTimeMillis()).toEntity()
        return if (m.id == 0L) db.motions().insert(e.copy(id = 0)) else { db.motions().update(e); m.id }
    }

    suspend fun delete(id: Long) = db.motions().delete(id)
    suspend fun setFavorite(id: Long, fav: Boolean) = db.motions().setFavorite(id, fav)
    suspend fun rename(id: Long, name: String) = db.motions().rename(id, name, System.currentTimeMillis())

    suspend fun duplicate(id: Long): Long? {
        val m = get(id) ?: return null
        val now = System.currentTimeMillis()
        return save(m.copy(id = 0, name = "${m.name} (copy)", createdAt = now, favorite = false))
    }

    suspend fun saveProfile(name: String, values: Map<String, Int>): Long =
        db.profiles().insert(ProfileEntity(name = name, createdAt = System.currentTimeMillis(), valuesJson = JSON.encodeToString(mapSer, values)))

    suspend fun deleteProfile(id: Long) = db.profiles().delete(id)

    // ------------------------------------------------------------------ import / export
    /** Export the given motions plus every motion they reference (recursively). */
    suspend fun exportBundle(ids: Collection<Long>?, includeProfiles: Boolean): String {
        val all = db.motions().all().map { it.toMotion() }.associateBy { it.id }
        val chosen = LinkedHashMap<Long, Motion>()
        fun add(id: Long, depth: Int) {
            if (depth > 8 || chosen.containsKey(id)) return
            val m = all[id] ?: return
            chosen[id] = m
            m.steps.filter { it.type == StepType.MOTION }.forEach { add(it.motionId, depth + 1) }
        }
        (ids ?: all.keys).forEach { add(it, 0) }
        val profiles = if (includeProfiles) db.profiles().all().map { it.toProfile() } else emptyList()
        return JSON.encodeToString(LibraryBundle.serializer(), LibraryBundle(motions = chosen.values.toList(), profiles = profiles))
    }

    /** Import a bundle; returns number of motions imported. Motion references are re-linked. */
    suspend fun importBundle(text: String): Int {
        val bundle = JSON.decodeFromString(LibraryBundle.serializer(), text)
        require(bundle.format == "boolean-motion-studio") { "Not a BOOLEAN MOTION STUDIO file" }
        val idMap = HashMap<Long, Long>()
        for (m in bundle.motions) idMap[m.id] = save(m.copy(id = 0, steps = emptyList()))
        for (m in bundle.motions) {
            val steps = m.steps.map { s -> if (s.type == StepType.MOTION) s.copy(motionId = idMap[s.motionId] ?: 0) else s }
            save(m.copy(id = idMap.getValue(m.id), steps = steps))
        }
        bundle.profiles.forEach { saveProfile(it.name, it.values) }
        return bundle.motions.size
    }

    // ------------------------------------------------------------------ mapping
    private fun MotionEntity.toMotion() = Motion(
        id, name, description, category,
        runCatching { MotionKind.valueOf(kind) }.getOrDefault(MotionKind.SEQUENCE),
        favorite, createdAt, updatedAt,
        runCatching { TimingMode.valueOf(timingMode) }.getOrDefault(TimingMode.INDIVIDUAL),
        globalTransitionMs, globalHoldMs, repeat, loop,
        runCatching { JSON.decodeFromString(stepsSer, stepsJson) }.getOrDefault(emptyList()),
    )

    private fun Motion.toEntity() = MotionEntity(
        id, name, description, category, kind.name, favorite, createdAt, updatedAt,
        timingMode.name, globalTransitionMs, globalHoldMs, repeat, loop, JSON.encodeToString(stepsSer, steps),
    )

    private fun ProfileEntity.toProfile() =
        ParamProfile(id, name, createdAt, runCatching { JSON.decodeFromString(mapSer, valuesJson) }.getOrDefault(emptyMap()))

    companion object {
        val JSON = Json { ignoreUnknownKeys = true; prettyPrint = true; encodeDefaults = true }
    }
}
