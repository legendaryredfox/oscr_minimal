// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import kotlin.test.*

/** P5 (D160): descobrir o sistema do cartucho só com leituras. Igual ao bloco "detecção automática" de host/tests/test_melhorias_referencia.py. */
class AutoDetectTest {
    private fun run(vararg argv: String, simVolt: Boolean = false, simCart5v: Boolean = false): Triple<Int, String, String> {
        val out = StringBuilder(); val err = StringBuilder()
        val io = CliIo({ out.appendLine(it) }, { err.appendLine(it) }, false, false, { null }, { emptyList() }, { _, _ -> error("sem porta") }, ".", simVolt = simVolt, simCart5v = simCart5v)
        return Triple(Cli.run(argv.toList(), io), out.toString().trim(), err.toString())
    }


    @Test fun ordemEPrimeiroAchado() {
        assertEquals(listOf(CartSystem.N64, CartSystem.GBA, CartSystem.GB, CartSystem.MD, CartSystem.SNES, CartSystem.SMS, CartSystem.NES), AUTO_ORDER)
        assertEquals(CartSystem.NES, AUTO_ORDER.last())                          // o NES por último: o DETECT dele aceita quase qualquer dado
    }

    @Test fun mdSemSegaECandidatoFraco() {                                      // H-11: igual a test_auto_md_sem_sega_e_candidato_fraco do host
        fun pick(st: Map<CartSystem, Int>, sup: Set<Int>? = null): Pair<AutoFound?, List<CartSystem>> {
            val calls = mutableListOf<CartSystem>()
            return autoPick(sup) { s -> calls += s; st[s] ?: 1 } to calls
        }
        val (a, ca) = pick(mapOf(CartSystem.MD to 4, CartSystem.SNES to 0, CartSystem.NES to 0))   // SNES no slot dele: o SNES ganha
        assertEquals(AutoFound(CartSystem.SNES, false), a); assertFalse(CartSystem.NES in ca)
        val (b, cb) = pick(mapOf(CartSystem.MD to 4, CartSystem.NES to 0))                         // pirata de MD: o NES não rouba
        assertEquals(AutoFound(CartSystem.MD, true), b); assertEquals(CartSystem.SMS, cb.last())
        assertEquals(AutoFound(CartSystem.MD, true), pick(mapOf(CartSystem.MD to 4), setOf(CartSystem.MD.id, CartSystem.SNES.id)).first)
        assertNull(pick(mapOf(CartSystem.SNES to 4, CartSystem.GB to 4)).first)                     // status 4 de outro sistema não vale
    }

    @Test fun semCartuchoSaiCom2() {
        val (code, out, _) = run("detect", "-s", "auto", "--simulate", "--json")
        assertEquals(2, code); assertTrue("no_cartridge" in out, out)
    }

    @Test fun comCartuchoAchaOPrimeiroDaOrdem() {                                // o simulador com cartucho de 5 V "responde" em qualquer sistema: o primeiro é o N64
        val (code, out, err) = run("detect", "-s", "auto", "--simulate", "--voltage", "5v", simVolt = true, simCart5v = true)
        assertEquals(0, code, out + err)
    }

    @Test fun gravarExigeSistemaExplicito() {
        for (argv in listOf(listOf("save-write", "-s", "auto", "-i", "x", "--yes"), listOf("rom-write", "-s", "auto", "-i", "x", "--yes"))) {
            val (code, out, _) = run(*argv.toTypedArray(), "--simulate", "--json")
            assertEquals(64, code, out); assertTrue("auto" in out, out)
        }
    }

    /** D319: SNES com mau contato; Mega Drive e SNES em status 4, não escolhe nenhum (nem o NES, que aceita quase tudo). */
    @Test fun mdESnesEmDuvidaNaoEscolheNenhum() {
        val calls = mutableListOf<CartSystem>()
        assertNull(autoPick(null) { s -> calls += s; when (s) { CartSystem.MD, CartSystem.SNES -> 4; CartSystem.NES -> 0; else -> 1 } })
        assertFalse(CartSystem.NES in calls)
    }

    /** D321: com a placa escolhida, a busca não sonda sistema que ela não tem. Igual a test_auto_sonda_so_os_sistemas_da_placa do host. */
    @Test fun sondaSoOsSistemasDaPlaca() {
        val calls = mutableListOf<CartSystem>()
        assertNull(autoPick(autoCandidates(null, "16_bits")) { s -> calls += s; 1 })
        assertEquals(listOf(CartSystem.MD, CartSystem.SNES, CartSystem.SMS), calls)
        assertEquals(setOf(CartSystem.SNES.id), autoCandidates(setOf(CartSystem.GBA.id, CartSystem.SNES.id), "16_bits"))
        assertEquals(emptySet(), autoCandidates(setOf(CartSystem.N64.id), "16_bits"))
        assertEquals(setOf(CartSystem.NES.id), autoCandidates(null, "famicom"))
        assertNull(autoCandidates(emptySet(), null)); assertEquals(setOf(CartSystem.GB.id), autoCandidates(setOf(CartSystem.GB.id), null))
    }
}
