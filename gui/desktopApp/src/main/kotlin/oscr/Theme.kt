// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.platform.Font

/** JetBrains Mono (OFL 1.1, resources/fonts/), nos três pesos que a interface usa. Não tem chinês nem os símbolos dos avisos: esses vêm de uma fonte do sistema. */
private val JetBrainsMono = FontFamily(
    Font("fonts/JetBrainsMono-Regular.ttf", FontWeight.Normal),
    Font("fonts/JetBrainsMono-Medium.ttf", FontWeight.Medium),
    Font("fonts/JetBrainsMono-Bold.ttf", FontWeight.Bold),
)

/** Sem as ligaduras da fonte ("->" viraria uma seta): a GUI mostra nomes, caminhos e bytes, que têm que aparecer como são. */
private fun TextStyle.mono() = copy(fontFamily = JetBrainsMono, fontFeatureSettings = "calt 0")

private val AppTypography = Typography().run {
    Typography(displayLarge.mono(), displayMedium.mono(), displaySmall.mono(), headlineLarge.mono(), headlineMedium.mono(), headlineSmall.mono(),
        titleLarge.mono(), titleMedium.mono(), titleSmall.mono(), bodyLarge.mono(), bodyMedium.mono(), bodySmall.mono(), labelLarge.mono(), labelMedium.mono(), labelSmall.mono())
}

@Composable
fun OscrTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) =
    MaterialTheme(colorScheme = if (dark) darkColorScheme() else lightColorScheme(), typography = AppTypography, content = content)
