// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.*
import oscr.cli.SimDevice
import java.io.File
import java.util.concurrent.CopyOnWriteArrayList
import kotlin.test.*

/**
 * O que a janela mostra durante "Gravar ROM": a etapa, a barra (em movimento quando não há porcentagem) e o tempo decorrido. O dispositivo é o simulado,
 * com um freio: a resposta escolhida fica retida, como o firmware ocupado identificando ou apagando o chip.
 */
@OptIn(ExperimentalTestApi::class)
class RomWriteProgressTest {
    private val lang = Lang.PT
    private fun t(k: S) = I18n.t(lang, k)
    private fun f(k: S, vararg a: Any) = I18n.f(lang, k, *a)

    /** Entrega um quadro por vez e retém o primeiro para o qual `segura(comando, quadro)` for verdadeiro. */
    private class Freio(val dev: Transport) : Transport {
        private val pedidos = FrameDecoder(); private val respostas = FrameDecoder()
        private val fila = ArrayDeque<Frame>(); private var sobra = ByteArray(0)
        @Volatile private var comando = 0
        @Volatile var segura: (Int, Frame) -> Boolean = { _, _ -> false }
        override fun write(data: ByteArray) {
            for (q in pedidos.feed(data)) if (q.type in COMANDOS) comando = q.type
            dev.write(data)
        }
        override fun read(max: Int, timeoutMs: Long): ByteArray {
            if (sobra.isEmpty()) {
                fila += respostas.feed(dev.read(1 shl 20, 0))
                val q = fila.firstOrNull()
                if (q == null || segura(comando, q)) { Thread.sleep(2); return ByteArray(0) }
                fila.removeFirst(); sobra = encodeFrame(q.type, q.seq, q.payload)
            }
            val n = minOf(max, sobra.size); val r = sobra.copyOfRange(0, n); sobra = sobra.copyOfRange(n, sobra.size); return r
        }
        override fun close() {}
        override val isOpen get() = true
        companion object { val COMANDOS = setOf(Proto.T_INFO, Proto.T_DETECT, Proto.T_DUMP_ROM, Proto.T_WRITE_ROM) }
    }

    private val rom = ByteArray(64 * 1024) { ((it * 7 + (it shr 8)) and 0xFF).toByte() }
    private val arquivo = File.createTempFile("jogo", ".md").apply { deleteOnExit(); writeBytes(rom) }

    private fun ComposeUiTest.existe(m: SemanticsMatcher) = onAllNodes(m).fetchSemanticsNodes().isNotEmpty()
    private fun ComposeUiTest.espera(texto: String) = waitUntil("aparecer: $texto", 30_000) { existe(hasText(texto)) }
    /** A barra tem o nome da etapa; null = em movimento, sem porcentagem. */
    private fun ComposeUiTest.barra(etapa: S): Float? {
        val no = onNode(SemanticsMatcher.keyIsDefined(SemanticsProperties.ProgressBarRangeInfo) and hasContentDescription(t(etapa))).fetchSemanticsNode()
        val faixa = no.config.getOrNull(SemanticsProperties.ProgressBarRangeInfo)
        return if (faixa == ProgressBarRangeInfo.Indeterminate) null else faixa!!.current
    }
    private fun ComposeUiTest.esperaBarra(etapa: S, comPorcentagem: Boolean) = waitUntil("barra em $etapa", 30_000) {
        existe(hasText(t(etapa))) && existe(hasContentDescription(t(etapa))) && (barra(etapa) != null) == comPorcentagem
    }

    @Test fun cadaEtapaDaGravacaoAparece() = runComposeUiTest {
        check(System.getProperty("oscr.prefs.node") != null) { "o teste mexeria nas preferências do usuário" }
        Prefs.lang = lang.tag; Prefs.board = ""; Prefs.port = "ttyOSCRteste"; Prefs.baud = 1_000_000; Prefs.firstRunDone = true; Prefs.beepDone = false
        Prefs.system = "MD"; Prefs.verifyRom = true
        val sim = SimDevice(rom = rom, voltSelect = true, cartNeeds5v = true, mdFlashName = "S29GL064N 017E1001", mdFlashReach = 8 shl 20)
        val freio = Freio(sim); val nomes = CopyOnWriteArrayList<String>()               // nome sugerido em cada "Salvar como"
        try {
            setContent { App(deps = GuiDeps(ports = { listOf(PortInfo("ttyOSCRteste", "Arduino Mega 2560")) }, open = { _, _ -> freio }, pickOpen = { arquivo }, pickSave = { _, n -> nomes += n; null })) }
            onNode(hasText(t(S.CONNECT)) and hasClickAction()).performScrollTo().performClick()
            waitUntil("conectar", 30_000) { existe(hasText(t(S.DISCONNECT)) and hasClickAction()) }

            // o jogo que está no cartucho antes da gravação dá nome à leitura
            fun clica(k: S) { val m = hasText(t(k)) and hasClickAction() and !hasAnyAncestor(isDialog()); waitUntil("$k livre", 30_000) { existe(m and isEnabled()) }; onNode(m).performScrollTo().performClick() }
            clica(S.DETECT); waitUntil("detectar", 30_000) { existe(hasText("SIM CART", substring = true)) }
            clica(S.DUMP_ROM); waitUntil("primeira leitura", 30_000) { nomes.size == 1 }
            assertContains(nomes[0], "SIM CART")

            // identificação do chip, antes da confirmação: etapa na tela, barra em movimento e o botão travado
            val gravar = hasText(t(S.WRITE_ROM)) and hasClickAction() and !hasAnyAncestor(isDialog())
            freio.segura = { cmd, _ -> cmd == Proto.T_DETECT }
            waitUntil("o botão Gravar ROM", 30_000) { existe(gravar and isEnabled()) }
            onNode(gravar).performScrollTo().performClick()
            esperaBarra(S.STAGE_IDENT_CHIP, comPorcentagem = false)
            onNode(gravar).assertIsNotEnabled()
            assertFalse(existe(isDialog()))
            freio.segura = { cmd, q -> cmd == Proto.T_WRITE_ROM && q.type == Proto.T_D_ACK }
            espera(t(S.CONFIRM_ROM_TITLE))
            onNode(hasText(t(S.WRITE_ROM)) and hasClickAction() and hasAnyAncestor(isDialog())).performClick()

            // apagando: sem porcentagem, com o relógio andando
            esperaBarra(S.STAGE_ERASING, comPorcentagem = false)
            espera(f(S.ELAPSED, "0:01"))

            // gravando: porcentagem
            freio.segura = { cmd, q -> cmd == Proto.T_WRITE_ROM && q.type == Proto.T_D_ACK && q.payload.u32(0) >= 32 * 1024 }
            esperaBarra(S.STAGE_WRITING_ROM, comPorcentagem = true)
            waitUntil("metade gravada", 30_000) { barra(S.STAGE_WRITING_ROM)!! >= 0.45f }

            // conferindo: a etapa não volta para "gravando" com o aviso de leitura do firmware
            freio.segura = { cmd, q -> cmd == Proto.T_DUMP_ROM && q.type == Proto.T_DATA && q.payload.u32(0) >= 32 * 1024 }
            esperaBarra(S.STAGE_VERIFYING_ROM, comPorcentagem = true)
            assertFalse(existe(hasText(t(S.STAGE_WRITING_ROM))))

            freio.segura = { _, _ -> false }
            waitUntil("terminar", 30_000) { existe(hasText(t(S.STAGE_IDLE))) }
            assertContentEquals(rom, sim.writtenRom)
            assertEquals(0f, barra(S.STAGE_IDLE))
            assertFalse(existe(hasText(f(S.ELAPSED, ""), substring = true)))

            // depois de gravar, o nome do jogo antigo não vale mais
            clica(S.DUMP_ROM); waitUntil("segunda leitura", 30_000) { nomes.size == 2 }
            assertFalse("SIM CART" in nomes[1], nomes[1])
        } finally { Prefs.system = "SNES" }
    }

    /** Programa recompilado com a janela aberta: a classe que faltava carregar não existe mais. Antes, o erro fechava o app no fim da conferência. */
    @Test fun arquivosDoProgramaTrocadosNaoFechamAJanela() = runComposeUiTest {
        check(System.getProperty("oscr.prefs.node") != null) { "o teste mexeria nas preferências do usuário" }
        Prefs.lang = lang.tag; Prefs.board = ""; Prefs.port = "ttyOSCRteste"; Prefs.firstRunDone = true; Prefs.beepDone = false
        val freio = Freio(SimDevice())
        setContent { App(deps = GuiDeps(ports = { listOf(PortInfo("ttyOSCRteste", "Arduino Mega 2560")) }, open = { _, _ -> freio })) }
        onNode(hasText(t(S.CONNECT)) and hasClickAction()).performScrollTo().performClick()
        val detectar = hasText(t(S.DETECT)) and hasClickAction() and isEnabled()
        waitUntil("conectar", 30_000) { existe(detectar) }
        freio.segura = { cmd, _ -> if (cmd == Proto.T_DETECT) throw NoClassDefFoundError("oscr/VerifyResult") else false }
        onNode(detectar).performScrollTo().performClick()
        espera(t(S.ERR_PREFIX) + ": " + t(S.ERR_APP_REPLACED))
        waitUntil("botões livres", 30_000) { existe(detectar) }
    }
}
