package com.booleanrobotics.motionstudio.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.Gamepad
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material.icons.filled.Pets
import androidx.compose.material.icons.filled.Theaters
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.booleanrobotics.motionstudio.link.LinkState
import com.booleanrobotics.motionstudio.motion.MotionKind
import com.booleanrobotics.motionstudio.motion.RecStatus
import com.booleanrobotics.motionstudio.robot.Target
import com.booleanrobotics.motionstudio.ui.components.StatusDot
import com.booleanrobotics.motionstudio.ui.components.fmtClock
import com.booleanrobotics.motionstudio.ui.screens.CompatibilityScreen
import com.booleanrobotics.motionstudio.ui.screens.ConnectScreen
import com.booleanrobotics.motionstudio.ui.screens.DashboardScreen
import com.booleanrobotics.motionstudio.ui.screens.DriveScreen
import com.booleanrobotics.motionstudio.ui.screens.EditorScreen
import com.booleanrobotics.motionstudio.ui.screens.FireScreen
import com.booleanrobotics.motionstudio.ui.screens.MoreScreen
import com.booleanrobotics.motionstudio.ui.screens.ParamsScreen
import com.booleanrobotics.motionstudio.ui.screens.RecorderScreen
import com.booleanrobotics.motionstudio.ui.screens.SettingsScreen
import com.booleanrobotics.motionstudio.ui.screens.StudioScreen
import com.booleanrobotics.motionstudio.ui.screens.TrainingScreen
import com.booleanrobotics.motionstudio.ui.theme.Bms

object Routes {
    const val HOME = "home"
    const val DRIVE = "drive"
    const val TRAIN = "train"
    const val STUDIO = "studio"
    const val MORE = "more"
    const val CONNECT = "connect"
    const val FIRE = "fire"
    const val PARAMS = "params"
    const val SETTINGS = "settings"
    const val COMPAT = "compat"
    const val RECORDER = "recorder"
    const val EDITOR = "editor/{id}?kind={kind}"
    fun editor(id: Long, kind: MotionKind = MotionKind.SEQUENCE) = "editor/$id?kind=${kind.name}"
}

private data class Tab(val route: String, val label: String, val icon: ImageVector)

private val TABS = listOf(
    Tab(Routes.HOME, "Home", Icons.Filled.Dashboard),
    Tab(Routes.DRIVE, "Drive", Icons.Filled.Gamepad),
    Tab(Routes.TRAIN, "Train", Icons.Filled.Pets),
    Tab(Routes.STUDIO, "Studio", Icons.Filled.Theaters),
    Tab(Routes.MORE, "More", Icons.Filled.Menu),
)

fun NavHostController.go(route: String) = navigate(route) { launchSingleTop = true }

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BmsRoot(vm: AppViewModel = viewModel()) {
    val nav = rememberNavController()
    val snackbar = remember { SnackbarHostState() }
    val link by vm.robot.linkState.collectAsStateWithLifecycle()
    val target by vm.robot.target.collectAsStateWithLifecycle()
    val rec by vm.recorder.state.collectAsStateWithLifecycle()
    val backStack by nav.currentBackStackEntryAsState()
    val route = backStack?.destination?.route

    LaunchedEffect(Unit) { vm.robot.messages.collect { snackbar.showSnackbar(it) } }

    Scaffold(
        containerColor = Bms.Graphite,
        snackbarHost = { SnackbarHost(snackbar) },
        topBar = {
            TopAppBar(
                colors = TopAppBarDefaults.topAppBarColors(containerColor = Bms.Graphite),
                title = {
                    Column {
                        Text("BOOLEAN", style = MaterialTheme.typography.titleMedium, color = Bms.Cyan, letterSpacing = 3.sp)
                        Text("MOTION STUDIO", fontSize = 10.sp, color = Bms.Muted, letterSpacing = 2.sp)
                    }
                },
                actions = {
                    if (rec.status == RecStatus.RECORDING || rec.status == RecStatus.PAUSED) {
                        Row(
                            Modifier.clip(RoundedCornerShape(8.dp)).clickable { nav.go(Routes.RECORDER) }.padding(6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Icon(Icons.Filled.FiberManualRecord, null, tint = if (rec.status == RecStatus.RECORDING) Bms.Red else Bms.Amber)
                            Text(fmtClock(rec.elapsedMs), fontFamily = Bms.Mono, fontSize = 12.sp, color = Bms.Text)
                        }
                    }
                    ConnectionChip(link, target) { nav.go(Routes.CONNECT) }
                    Spacer(Modifier.width(6.dp))
                    Button(
                        onClick = { vm.estop() },
                        colors = ButtonDefaults.buttonColors(containerColor = Bms.Red, contentColor = Color.White),
                        contentPadding = PaddingValues(horizontal = 12.dp),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.padding(end = 8.dp).height(40.dp),
                    ) { Text("STOP", fontWeight = FontWeight.Black, letterSpacing = 1.sp) }
                },
            )
        },
        bottomBar = {
            NavigationBar(containerColor = Bms.Panel) {
                TABS.forEach { t ->
                    NavigationBarItem(
                        selected = route == t.route,
                        onClick = {
                            // If the tab is already in the back stack (e.g. Studio under the editor), go back to it.
                            if (route != t.route && !nav.popBackStack(t.route, inclusive = false)) nav.navigate(t.route) {
                                popUpTo(Routes.HOME) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = { Icon(t.icon, t.label) },
                        label = { Text(t.label) },
                        colors = NavigationBarItemDefaults.colors(indicatorColor = Bms.Cyan.copy(alpha = 0.2f), selectedIconColor = Bms.Cyan),
                    )
                }
            }
        },
    ) { pad ->
        NavHost(nav, startDestination = Routes.HOME, modifier = Modifier.padding(pad).fillMaxSize()) {
            composable(Routes.HOME) { DashboardScreen(vm, nav) }
            composable(Routes.DRIVE) { DriveScreen(vm) }
            composable(Routes.TRAIN) { TrainingScreen(vm) }
            composable(Routes.STUDIO) { StudioScreen(vm, nav) }
            composable(Routes.MORE) { MoreScreen(nav) }
            composable(Routes.CONNECT) { ConnectScreen(vm) }
            composable(Routes.FIRE) { FireScreen(vm) }
            composable(Routes.PARAMS) { ParamsScreen(vm) }
            composable(Routes.SETTINGS) { SettingsScreen(vm) }
            composable(Routes.COMPAT) { CompatibilityScreen(vm) }
            composable(Routes.RECORDER) { RecorderScreen(vm, nav) }
            composable(
                Routes.EDITOR,
                arguments = listOf(
                    navArgument("id") { type = NavType.LongType },
                    navArgument("kind") { type = NavType.StringType; defaultValue = MotionKind.SEQUENCE.name },
                ),
            ) { e ->
                EditorScreen(
                    vm, nav, e.arguments?.getLong("id") ?: 0L,
                    runCatching { MotionKind.valueOf(e.arguments?.getString("kind") ?: "") }.getOrDefault(MotionKind.SEQUENCE),
                )
            }
        }
    }
}

@Composable
private fun ConnectionChip(link: LinkState, target: Target, onClick: () -> Unit) {
    val (color, text) = when {
        target == Target.SIM && link is LinkState.Connected -> Bms.Violet to "SIM"
        link is LinkState.Connected -> Bms.Green to "LIVE"
        link is LinkState.Connecting -> Bms.Amber to "…"
        link is LinkState.Searching -> Bms.Amber to "SCAN"
        link is LinkState.Error -> Bms.Red to "ERR"
        else -> Bms.Muted to "OFF"
    }
    Row(
        Modifier.clip(RoundedCornerShape(8.dp)).background(color.copy(alpha = 0.12f)).clickable(onClick = onClick)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        StatusDot(color)
        Text(text, color = color, fontSize = 12.sp, fontWeight = FontWeight.Bold)
    }
}
