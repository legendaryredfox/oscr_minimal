// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import oscr.cli.parseArgs
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** MSX (F-20, D230): sistema 31, mapper e tamanhos de ROM e SRAM, com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_msx.py e pc-tests/test_msx.cpp. */
class MsxTest {
    @Test fun idEExtensao() {
        assertEquals(31, CartSystem.MSX.id); assertEquals(".rom", CartSystem.MSX.ext)
        val ids = CartSystem.entries.map { it.id }
        assertEquals(ids.size, ids.toSet().size)
    }

    @Test fun saiuDosPlanejados() {
        assertFalse(PLANNED_SYSTEMS.any { it.key == "msx" })
    }

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("mapper", "prg", "ram"), OPTIONS["msx"])
        val a = parseArgs(listOf("save-read", "-s", "msx", "--mapper", "1", "--ram", "8"))
        assertEquals("1", a.opts["mapper"]); assertEquals("8", a.opts["ram"])
        assertTrue(CartSystem.MSX.needsAdapter)
    }

    @Test fun regras() {
        assertNull(Rules.msx(0, 32)); assertNull(Rules.msx(2, 1024)); assertNull(Rules.msx(12, 384)); assertNull(Rules.msx(11, 64))
        assertNotNull(Rules.msx(0, 128)); assertNotNull(Rules.msx(12, 512)); assertNotNull(Rules.msx(11, 32)); assertNotNull(Rules.msx(15, 64))
        assertNull(Rules.msxRam(1, 2)); assertNull(Rules.msxRam(7, 32)); assertNull(Rules.msxRam(5, 16))
        assertNotNull(Rules.msxRam(7, 16)); assertNotNull(Rules.msxRam(0, 8)); assertNotNull(Rules.msxRam(1, 0))
    }

    /** Os KB de cada mapper saem das mesmas faixas de índices de MsxCore.h (tabelas `romSizes` e `ramSizes` do núcleo). */
    @Test fun igualAoFirmware() {
        val h = generateSequence(File("").absoluteFile) { it.parentFile }.map { File(it, "firmware/oscr/include/dumper/MsxCore.h") }.firstOrNull { it.exists() }?.readText()
        assertNotNull(h)
        val rom = listOf(0, 8, 16, 32, 64, 128, 256, 512, 1024); val ram = listOf(0, 2, 8, 16, 32)
        val rows = Regex("""\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\},\s*//\s*(\d+)""").findAll(h).map { it.groupValues.drop(1).map(String::toInt) }.toList()
        assertEquals(15, rows.size)
        for ((lo, hi, rlo, rhi, id) in rows) {
            val m = Msx.mapper(id)!!
            val romKb = when (id) { 12 -> listOf(384); 11 -> listOf(64); else -> (lo..hi).filter { it > 0 }.map { rom[it] } }
            val ramKb = (rlo..rhi).filter { it > 0 }.map { ram[it] }.filterNot { id == 7 && it == 16 }
            assertEquals(romKb, m.rom, "mapper $id"); assertEquals(ramKb, m.ram, "mapper $id")
        }
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.MSX_HINT).contains("MSX.cpp"), "$l")
            assertTrue(I18n.t(l, S.V_MSX_RAM).contains("PAC"), "$l")
            assertTrue(I18n.t(l, S.V_MSX_SIZE).isNotBlank() && I18n.t(l, S.MSX_MAPPER).contains("MSX"), "$l")
        }
    }
}

/** Busca do jogo do MSX (D260): a base do projeto, as regras de tamanho e a escolha, iguais às de host/tests/test_msx.py. */
class MsxGamesTest {
    @Test fun baseInteira() = assertEquals(726, MsxGames.all.size)

    @Test fun tamanhosPelasRegrasDoFirmware() {
        val by = MsxGames.all.associateBy { it.name }
        assertEquals(384, by.getValue("R-Type").romKb)
        assertEquals(1024, by.getValue("Hal Note").romKb); assertEquals(16, by.getValue("Hal Note").ramKb)
        assertEquals(0, by.getValue("PAC").romKb); assertEquals(8, by.getValue("PAC").ramKb)
        for (g in MsxGames.all) {                                  // o que a base pede, o firmware aceita (Msx.kt, igual a MsxCore.h)
            val m = Msx.mapper(g.mapper)!!
            assertTrue((g.romKb == 0 && g.mapper == 11) || g.romKb in m.rom, "$g")
            assertTrue(g.ramKb == 0 || g.ramKb in m.ram, "$g")
        }
    }

    @Test fun buscaEEscolha() {
        assertEquals(listOf("Hal Note"), MsxDb.search(MsxGames.all, "hal note").map { it.name })
        assertEquals(5, MsxDb.pick(MsxGames.all, "HAL NOTE").first?.mapper)
        val (none, empty) = MsxDb.pick(MsxGames.all, "zzzz-nao-existe"); assertNull(none); assertTrue(empty.isEmpty())
        val (amb, cands) = MsxDb.pick(MsxGames.all, "a"); assertNull(amb); assertTrue(cands.size > 1)
        assertEquals(16, oscr.cli.msxGame("Hal Note").ramKb)
        for (l in Lang.entries) assertTrue(I18n.t(l, S.MSX_SEARCH).contains("msx.json"), "$l")
    }
}
