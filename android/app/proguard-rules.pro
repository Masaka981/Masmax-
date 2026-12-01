# kotlinx.serialization ships its own rules; keep our serializable models explicit.
-keep,includedescriptorclasses class com.booleanrobotics.motionstudio.**$$serializer { *; }
-keepclassmembers class com.booleanrobotics.motionstudio.** { *** Companion; }
-keepclasseswithmembers class com.booleanrobotics.motionstudio.** { kotlinx.serialization.KSerializer serializer(...); }
