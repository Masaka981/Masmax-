package com.booleanrobotics.motionstudio.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "motions")
data class MotionEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val name: String,
    val description: String,
    val category: String,
    val kind: String,
    val favorite: Boolean,
    val createdAt: Long,
    val updatedAt: Long,
    val timingMode: String,
    val globalTransitionMs: Int,
    val globalHoldMs: Int,
    val repeat: Int,
    val loop: Boolean,
    val stepsJson: String,
)

@Entity(tableName = "param_profiles")
data class ProfileEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val name: String,
    val createdAt: Long,
    val valuesJson: String,
)

@Dao
interface MotionDao {
    @Query("SELECT * FROM motions ORDER BY favorite DESC, updatedAt DESC")
    fun observeAll(): Flow<List<MotionEntity>>

    @Query("SELECT * FROM motions WHERE id = :id")
    suspend fun get(id: Long): MotionEntity?

    @Query("SELECT * FROM motions")
    suspend fun all(): List<MotionEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(e: MotionEntity): Long

    @Update
    suspend fun update(e: MotionEntity)

    @Query("DELETE FROM motions WHERE id = :id")
    suspend fun delete(id: Long)

    @Query("UPDATE motions SET favorite = :fav WHERE id = :id")
    suspend fun setFavorite(id: Long, fav: Boolean)

    @Query("UPDATE motions SET name = :name, updatedAt = :now WHERE id = :id")
    suspend fun rename(id: Long, name: String, now: Long)
}

@Dao
interface ProfileDao {
    @Query("SELECT * FROM param_profiles ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<ProfileEntity>>

    @Query("SELECT * FROM param_profiles")
    suspend fun all(): List<ProfileEntity>

    @Insert
    suspend fun insert(e: ProfileEntity): Long

    @Query("DELETE FROM param_profiles WHERE id = :id")
    suspend fun delete(id: Long)
}

@Database(entities = [MotionEntity::class, ProfileEntity::class], version = 1, exportSchema = true)
abstract class AppDatabase : RoomDatabase() {
    abstract fun motions(): MotionDao
    abstract fun profiles(): ProfileDao

    companion object {
        fun build(context: Context) =
            Room.databaseBuilder(context, AppDatabase::class.java, "motion_studio.db").build()
    }
}
