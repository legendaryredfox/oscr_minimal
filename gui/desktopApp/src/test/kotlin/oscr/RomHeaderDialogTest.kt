// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.ui.test.*
import oscr.cli.Msg
import java.io.File
import kotlin.test.*

/** Editor de cabeçalho de ROM (F-22, D325): do botão ao arquivo gravado, sem dispositivo. */
@OptIn(ExperimentalTestApi::class)
class RomHeaderDialogTest {
    private fun t(k: S) = I18n.t(Lang.PT, k)
    private fun campo(k: String) = Msg.tIn(Lang.PT, "romhdr.f.$k")
    private val dir = java.nio.file.Files.createTempDirectory("header").toFile()
    @AfterTest fun limpa() { dir.deleteRecursively() }

    private val gba = ByteArray(0x1000).also { b ->
        byteArrayOf(0x24, -1, 0xAE.toByte(), 0x51).copyInto(b, 4); "TESTE".encodeToByteArray().copyInto(b, 0xA0); "ABCE01".encodeToByteArray().copyInto(b, 0xAC); b[0xB2] = 0x96.toByte()
    }.let { RomHeader.write(it, emptyMap()) }
    private val nes = "NES\u001a".encodeToByteArray() + byteArrayOf(2, 1, 0x10, 0) + ByteArray(8 + 40960)

    private fun ComposeUiTest.abre(rom: File, destino: File?) {
        check(System.getProperty("oscr.prefs.node") != null) { "o teste mexeria nas preferências do usuário" }
        Prefs.lang = Lang.PT.tag; Prefs.firstRunDone = true
        val deps = GuiDeps(ports = { emptyList() }, open = { _, _ -> error("não pode abrir porta") }, images = { emptyList() }, pickOpen = { rom }, pickSave = { _, _ -> destino })
        setContent { App(deps = deps) }
        onNode(hasText(t(S.HDR_OPEN)) and hasClickAction()).performScrollTo().performClick()
    }
    private fun noDialogo(texto: String) = hasText(texto) and hasAnyAncestor(isDialog())
    private fun ComposeUiTest.salvar() = onNode(noDialogo(t(S.HDR_SAVE)) and hasClickAction())
    private fun ComposeUiTest.mostra(m: SemanticsMatcher) = waitUntil("aparecer", 30_000) { onAllNodes(m).fetchSemanticsNodes().isNotEmpty() }

    @Test fun trocaOTituloEGravaACopia() = runComposeUiTest {
        val rom = File(dir, "jogo.gba").also { it.writeBytes(gba) }; val out = File(dir, "novo.gba")
        abre(rom, out)
        salvar().assertIsNotEnabled()                                    // nada mudou e o checksum confere
        onNode(noDialogo(campo("title")) and hasSetTextAction()).performScrollTo().performTextReplacement("NOVO")
        salvar().performClick()
        waitUntil("gravar", 30_000) { out.exists() && onAllNodes(isDialog()).fetchSemanticsNodes().isEmpty() }
        assertContentEquals(RomHeader.write(gba, mapOf("title" to "NOVO")), out.readBytes()); assertContentEquals(gba, rom.readBytes())
    }

    @Test fun recusaGravarPorCimaEMostraOErroDoCampo() = runComposeUiTest {
        val rom = File(dir, "jogo.gba").also { it.writeBytes(gba) }
        abre(rom, rom)
        val titulo = onNode(noDialogo(campo("title")) and hasSetTextAction())
        titulo.performScrollTo().performTextReplacement("TITULO COMPRIDO")
        salvar().performClick()
        mostra(noDialogo(Msg.tIn(Lang.PT, "romhdr.text_long", "field" to campo("title"), "n" to 15, "max" to 12)))
        titulo.performScrollTo().performTextReplacement("NOVO")
        salvar().performClick()
        mostra(noDialogo(Msg.tIn(Lang.PT, "romhdr.same_file")))
        assertContentEquals(gba, rom.readBytes())
    }

    @Test fun trocarParaNes2MostraOsCamposNovos() = runComposeUiTest {
        val rom = File(dir, "jogo.nes").also { it.writeBytes(nes) }; val out = File(dir, "novo.nes")
        abre(rom, out)
        assertTrue(onAllNodes(noDialogo(campo("submapper"))).fetchSemanticsNodes().isEmpty())
        onNode(noDialogo("ines") and hasClickAction()).performScrollTo().performClick()
        onNode(hasText("nes2") and hasClickAction()).performClick()
        mostra(noDialogo(campo("submapper")))
        onNode(noDialogo(campo("submapper")) and hasSetTextAction()).performScrollTo().performTextReplacement("3")
        salvar().performClick()
        waitUntil("gravar", 30_000) { out.exists() && onAllNodes(isDialog()).fetchSemanticsNodes().isEmpty() }
        assertContentEquals(RomHeader.write(nes, mapOf("format" to "nes2", "submapper" to "3")), out.readBytes())
    }

    @Test fun arquivoSemCabecalhoNaoAbreODialogo() = runComposeUiTest {
        abre(File(dir, "x.bin").also { it.writeBytes(ByteArray(0x9000)) }, null)
        mostra(hasText(t(S.ERR_PREFIX) + ": " + Msg.tIn(Lang.PT, "romhdr.no_header")))
        assertTrue(onAllNodes(isDialog()).fetchSemanticsNodes().isEmpty())
    }
}
