// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.ui.test.*
import oscr.cli.SimDevice
import java.io.File
import java.util.concurrent.CopyOnWriteArrayList
import kotlin.test.*

/**
 * Diálogos de gravação do firmware na GUI (D131, D162), do clique em Conectar até o resultado. A porta, o avrdude e as imagens são simulados:
 * nada aqui abre uma porta serial nem roda o avrdude.
 */
@OptIn(ExperimentalTestApi::class)
class FirmwareDialogTest {
    private val lang = Lang.PT
    private fun t(k: S) = I18n.t(lang, k)
    private fun f(k: S, vararg a: Any) = I18n.f(lang, k, *a)

    private val porta = "ttyOSCRteste"
    private val placa = "snes@v1.1"                                                  // precisa dos sistemas 1 (SNES) e 7 (flash)
    private val rotulo = BoardPlanner.resolve(placa).label
    private val imagem = FirmwareImage("completa", File("/imagens/oscr-0.2.0-completa.hex"), Triple(0, 2, 0), setOf(1, 2, 7), "0".repeat(64))
    private val velho get() = SimDevice(firmware = Triple(0, 1, 0), systemsMask = 1L shl 2, boardProfile = false)     // só NES
    private val novo get() = SimDevice(firmware = Triple(0, 2, 0), systemsMask = (1L shl 1) or (1L shl 2) or (1L shl 7))

    private class Porta(val dev: Transport) : Transport {
        @Volatile var aberta = true
        override fun write(data: ByteArray) = dev.write(data)
        override fun read(max: Int, timeoutMs: Long): ByteArray = dev.read(max, timeoutMs)
        override fun close() { aberta = false }
        override val isOpen get() = aberta
    }

    /** Ligado à porta, mas sem responder: Arduino vazio ou com outro programa. */
    private class Mudo : Transport {
        override fun write(data: ByteArray) {}
        override fun read(max: Int, timeoutMs: Long): ByteArray { Thread.sleep(minOf(timeoutMs, 20)); return ByteArray(0) }
    }

    /** O computador simulado. `antes` e `depois` são o que responde na porta antes e depois da gravação; `sumida` = quantas aberturas falham depois dela. */
    private inner class Bancada(val antes: Transport, val depois: Transport?, val sumida: Int = 0, val codigo: Int = 0, val avrdude: String? = "/usr/bin/avrdude",
                                val imagens: List<FirmwareImage> = listOf(imagem)) {
        val abertas = CopyOnWriteArrayList<Porta>()
        val comandos = CopyOnWriteArrayList<List<String>>()
        @Volatile var portaLivreAoGravar: Boolean? = null
        @Volatile var falhas = 0
        val deps = GuiDeps(
            ports = { listOf(PortInfo(porta, "Arduino Mega 2560")) },
            open = { p, _ ->
                assertEquals(porta, p)
                val dev = if (comandos.isEmpty()) antes else if (depois == null || falhas < sumida) { falhas++; throw ProtocolError(Fail.OPEN_PORT, p) } else depois
                Porta(dev).also { abertas += it }
            },
            images = { imagens },
            findHex = { File("/projeto/firmware.hex") },
            findAvrdude = { avrdude ?: throw FirmwareException("no_avrdude", "avrdude not found") },
            flash = { cmd, andamento ->
                portaLivreAoGravar = abertas.none { it.aberta }
                comandos += cmd
                andamento("writing", 50); andamento("writing", 100); andamento("verifying", 100)
                codigo to (if (codigo == 0) "avrdude done." else "erro de teste")
            },
        )
    }

    private fun ComposeUiTest.abre(b: Bancada, board: String = placa) {
        check(System.getProperty("oscr.prefs.node") != null) { "o teste mexeria nas preferências do usuário" }
        Prefs.lang = lang.tag; Prefs.board = board; Prefs.port = porta; Prefs.baud = 1_000_000; Prefs.firstRunDone = true; Prefs.beepDone = false
        setContent { App(deps = b.deps) }
    }

    private fun ComposeUiTest.existe(m: SemanticsMatcher) = onAllNodes(m).fetchSemanticsNodes().isNotEmpty()
    private fun ComposeUiTest.espera(texto: String) = waitUntil("aparecer: $texto", 30_000) { existe(hasText(texto)) }
    private fun ComposeUiTest.clicaNoDialogo(texto: String) = onNode(hasText(texto) and hasClickAction() and hasAnyAncestor(isDialog())).performClick()
    private fun ComposeUiTest.semDialogo() = waitUntil("o diálogo fechar", 30_000) { !existe(isDialog()) }
    private fun ComposeUiTest.conecta() = onNode(hasText(t(S.CONNECT)) and hasClickAction()).performScrollTo().performClick()
    private fun ComposeUiTest.conectaEAbreODialogo() { conecta(); espera(f(S.BOARD_CONFIRM_TITLE, rotulo)) }
    private fun erro(s: String) = t(S.ERR_PREFIX) + ": " + s
    private val faltaSnes = I18n.f(Lang.PT, S.BOARD_R_MISSING_SYSTEMS, "snes, flash")

    @Test fun oDialogoDizOQueFaltaEOQueVaiGravarSemGravarNada() = runComposeUiTest {
        val b = Bancada(velho, novo); abre(b)
        conectaEAbreODialogo()
        val motivos = faltaSnes + "; " + t(S.BOARD_R_NO_BOARD).takeIf { BoardPlanner.resolve(placa).voltageSelect }.orEmpty()
        onNode(hasText(f(S.BOARD_CONFIRM_BODY, rotulo, motivos.removeSuffix("; "), "0.2.0", "oscr-0.2.0-completa.hex", porta))).assertExists()
        onNode(hasText(t(S.BOARD_CONFIRM_YES)) and hasAnyAncestor(isDialog())).assertIsEnabled()
        assertTrue(b.comandos.isEmpty())
    }

    @Test fun cancelarNaoGravaEMantemAConexao() = runComposeUiTest {
        val b = Bancada(velho, novo); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.CANCEL)); semDialogo()
        espera(t(S.BOARD_CANCELLED))
        assertTrue(b.comandos.isEmpty()); assertTrue(b.abertas.single().aberta)
        onNode(hasText(t(S.DISCONNECT)) and hasClickAction()).assertExists()
    }

    @Test fun confirmarSoltaAPortaGravaAImagemReconectaEGravaOPerfil() = runComposeUiTest {
        val dev = novo; val b = Bancada(velho, dev, sumida = 2); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.BOARD_CONFIRM_YES))
        espera(f(S.BOARD_PROFILE_SET, rotulo)); semDialogo()
        assertEquals(FirmwareFlash.command("/usr/bin/avrdude", porta, imagem.hex, true), b.comandos.single())
        assertEquals(true, b.portaLivreAoGravar)                                      // a porta tem que estar fechada antes do avrdude
        assertEquals(2, b.falhas)                                                     // o Mega reiniciando: a porta some por um instante
        assertEquals(listOf(0), dev.boardCalls); assertTrue(b.abertas.last().aberta)
        onNode(hasText(t(S.DISCONNECT)) and hasClickAction()).assertExists()
    }

    @Test fun avrdudeQueFalhaMostraOErroEFicaDesconectado() = runComposeUiTest {
        val b = Bancada(velho, novo, codigo = 1); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.BOARD_CONFIRM_YES))
        espera(erro(f(S.FW_FAILED, "erro de teste")))
        assertEquals(1, b.comandos.size); assertEquals(1, b.abertas.size); assertFalse(b.abertas.single().aberta)
    }

    @Test fun semAvrdudeNaoDerrubaAConexao() = runComposeUiTest {
        val b = Bancada(velho, novo, avrdude = null); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.BOARD_CONFIRM_YES))
        espera(erro(t(S.FW_NO_AVRDUDE)))
        assertTrue(b.comandos.isEmpty()); assertTrue(b.abertas.single().aberta)
    }

    @Test fun arduinoQueNaoVoltaDepoisDeGravar() = runComposeUiTest {
        val b = Bancada(velho, null); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.BOARD_CONFIRM_YES))
        espera(erro(t(S.BOARD_FLASH_NO_ANSWER)))
        assertEquals(12, b.falhas); assertEquals(1, b.comandos.size)
    }

    @Test fun firmwareQueContinuaSemServirNaoGravaDeNovo() = runComposeUiTest {
        val b = Bancada(velho, SimDevice(firmware = Triple(0, 2, 0), systemsMask = 1L shl 2)); abre(b)
        conectaEAbreODialogo(); clicaNoDialogo(t(S.BOARD_CONFIRM_YES))
        espera(erro(f(S.BOARD_STILL_MISSING, rotulo, faltaSnes)))
        assertEquals(1, b.comandos.size); assertFalse(existe(isDialog()))
    }

    @Test fun arduinoMudoAbreODialogoEConfirmarConecta() = runComposeUiTest {
        val b = Bancada(Mudo(), novo); abre(b)
        conectaEAbreODialogo()
        onNode(hasText(t(S.BOARD_R_NO_RESPONSE), substring = true) and hasAnyAncestor(isDialog())).assertExists()
        assertTrue(b.abertas.none { it.aberta })
        clicaNoDialogo(t(S.BOARD_CONFIRM_YES)); espera(f(S.BOARD_PROFILE_SET, rotulo))
        assertEquals(1, b.comandos.size)
    }

    @Test fun firmwareQueServeNaoPergunta() = runComposeUiTest {
        val b = Bancada(novo, null); abre(b)
        conecta(); espera(f(S.BOARD_PROFILE_SET, rotulo))
        assertFalse(existe(isDialog())); assertTrue(b.comandos.isEmpty())
    }

    @Test fun semImagemQueSirvaExplicaENaoPergunta() = runComposeUiTest {
        val b = Bancada(velho, null, imagens = emptyList()); abre(b)
        conecta(); waitUntil("a explicação", 30_000) { existe(hasText(t(S.BOARD_R_NO_IMAGE), substring = true)) }
        assertFalse(existe(isDialog())); assertTrue(b.comandos.isEmpty())
    }

    @Test fun cartaoFirmwareCancelarEConfirmar() = runComposeUiTest {
        val b = Bancada(novo, novo); abre(b, board = "")
        val botao = hasText(t(S.FW_FLASH)) and hasClickAction() and !hasAnyAncestor(isDialog())
        onNode(botao).performScrollTo().performClick(); espera(f(S.FW_CONFIRM_BODY, "firmware.hex", porta))
        clicaNoDialogo(t(S.CANCEL)); semDialogo(); assertTrue(b.comandos.isEmpty())
        onNode(botao).performScrollTo().performClick(); espera(t(S.FW_CONFIRM_TITLE))
        clicaNoDialogo(t(S.FW_FLASH)); espera(f(S.FW_DONE, porta))
        assertEquals(FirmwareFlash.command("/usr/bin/avrdude", porta, File("/projeto/firmware.hex"), true), b.comandos.single())
    }
}
