package com.booleanrobotics.motionstudio

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.booleanrobotics.motionstudio.ui.BmsRoot
import com.booleanrobotics.motionstudio.ui.theme.BmsTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { BmsTheme { BmsRoot() } }
    }
}
