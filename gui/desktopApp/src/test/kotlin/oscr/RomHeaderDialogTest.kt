// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.ui.test.*
import oscr.cli.Msg
import java.io.File
import kotlin.test.*

/** Diálogo do arquivo de ROM (F-22, D325 e D326): do botão ao arquivo gravado, sem dispositivo. */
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

    private fun ComposeUiTest.abre(rom: File, destino: File?, escolhe: (String) -> File = { rom }, rede: (String) -> ByteArray? = { error("rede sem o usuário pedir") }) {
        check(System.getProperty("oscr.prefs.node") != null) { "o teste mexeria nas preferências do usuário" }
        Prefs.lang = Lang.PT.tag; Prefs.firstRunDone = true
        val deps = GuiDeps(ports = { emptyList() }, open = { _, _ -> error("não pode abrir porta") }, images = { emptyList() }, pickOpen = escolhe, pickSave = { _, _ -> destino }, fetch = rede)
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

    private val png = java.io.ByteArrayOutputStream().also { javax.imageio.ImageIO.write(java.awt.image.BufferedImage(40, 60, 1), "png", it) }.toByteArray()
    private fun ComposeUiTest.clica(texto: String) = onNode(noDialogo(texto) and hasClickAction()).performScrollTo().performClick()

    /** ROM sem cabeçalho editável: guarda na base do usuário, renomeia e baixa a capa; a segunda capa só entra com "Trocar capa". */
    @Test fun nomeCapaEBaseSemCabecalho() = runComposeUiTest {
        UserDb.file().delete()
        val rom = File(dir, "x.sms").also { it.writeBytes(ByteArray(0x9000)) }; val pedidos = java.util.Collections.synchronizedList(ArrayList<String>())
        var imagem = File(dir, "foto.png")
        abre(rom, null, { if (it == t(S.RF_COVER_PICK)) imagem else rom }) { pedidos += it; png }
        mostra(noDialogo(Msg.tIn(Lang.PT, "romhdr.no_header")))
        assertTrue(onAllNodes(noDialogo(t(S.HDR_SAVE))).fetchSemanticsNodes().isEmpty())
        onNode(noDialogo(t(S.RF_NAME)) and hasSetTextAction()).performScrollTo().performTextReplacement("Meu Jogo (USA)")
        clica(t(S.RF_DB_ADD))
        mostra(noDialogo(t(S.RF_DB_REMOVE)))
        assertEquals("Meu Jogo (USA)", UserDb.entries(UserDb.file()).single().name)
        clica(t(S.RF_RENAME))
        waitUntil("renomear", 30_000) { File(dir, "Meu Jogo (USA).sms").exists() }
        assertFalse(rom.exists()); assertTrue(pedidos.isEmpty())                 // a rede só depois do botão
        clica(t(S.RF_COVER_GET))
        val capa = File(dir, "Meu Jogo (USA).png")
        waitUntil("baixar", 30_000) { capa.exists() }
        assertEquals(listOf(RomFiles.coverUrl("Sega_-_Master_System_-_Mark_III", "Meu Jogo (USA)")), pedidos.toList())
        val outra = java.io.ByteArrayOutputStream().also { javax.imageio.ImageIO.write(java.awt.image.BufferedImage(50, 50, 1), "png", it) }.toByteArray()
        imagem.writeBytes(outra)
        clica(t(S.RF_COVER_PICK)); mostra(noDialogo(t(S.RF_COVER_REPLACE)))
        assertContentEquals(png, capa.readBytes())
        clica(t(S.RF_COVER_REPLACE)); waitForIdle()
        assertContentEquals(outra, capa.readBytes())
        clica(t(S.RF_DB_REMOVE)); waitForIdle()
        assertTrue(UserDb.entries(UserDb.file()).isEmpty())
    }
}
