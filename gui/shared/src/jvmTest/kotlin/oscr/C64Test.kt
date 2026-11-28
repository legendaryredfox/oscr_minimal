// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import oscr.cli.parseArgs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Commodore 64 (F-20, D257): sistema 36, mapper e KB, com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_c64.py e pc-tests/test_c64.cpp. */
class C64Test {
    @Test fun idEExtensao() {
        assertEquals(36, CartSystem.C64.id); assertEquals(".bin", CartSystem.C64.ext)
        val ids = CartSystem.entries.map { it.id }
        assertEquals(ids.size, ids.toSet().size)
        assertTrue(CartSystem.entries.filter { it != CartSystem.MOCK }.all { it.id <= 63 })
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "c64" })

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("mapper", "prg"), OPTIONS["c64"])
        val a = parseArgs(listOf("dump", "-s", "c64", "--mapper", "5", "--prg", "128"))
        assertEquals("5", a.opts["mapper"]); assertEquals("128", a.opts["prg"])
        assertTrue(CartSystem.C64.needsAdapter)
    }

    @Test fun mappersETamanhos() {
        assertEquals((0..21).toList(), C64.MAPPERS.map { it.id })
        assertNull(Rules.c64(0, 8)); assertNull(Rules.c64(0, 16)); assertNull(Rules.c64(0, 4))
        assertNull(Rules.c64(5, 32)); assertNull(Rules.c64(5, 512)); assertNull(Rules.c64(19, 64))
        assertNull(Rules.c64(1, 32)); assertNull(Rules.c64(1, 0)); assertNull(Rules.c64(18, 20)); assertNull(Rules.c64(15, 512))
        assertNotNull(Rules.c64(0, 12)); assertNotNull(Rules.c64(0, 0)); assertNotNull(Rules.c64(5, 16)); assertNotNull(Rules.c64(19, 256))
        assertNotNull(Rules.c64(1, 16)); assertNotNull(Rules.c64(22, 8))
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            val hint = I18n.t(l, S.C64_HINT)
            assertTrue(hint.contains("Commodore64.cpp") && (hint.contains("5 V") || hint.contains("5 В")) && hint.contains("c64.json"), "$l")
            assertTrue(I18n.t(l, S.V_C64_SIZE).contains("512"), "$l")
            assertTrue(I18n.t(l, S.C64_MAPPER).contains("Commodore 64"), "$l")
        }
    }
}

/** Busca do jogo do Commodore 64 (D258): a base do projeto, as regras de tamanho e a escolha, iguais às de host/tests/test_c64.py. */
class C64GamesTest {
    @Test fun baseInteira() {
        assertEquals(292, C64Games.all.size)
        assertTrue(C64Games.all.any { it.crc32 == null })                      // registros sem CRC32 também entram
        assertEquals("Wonder Boy", C64Games.byCrc(0x83F069BB.toInt())?.name)
    }

    @Test fun tamanhoPelasRegrasDoFirmware() {
        val f = C64Games.all.first { it.name == "C64-FORTH" }
        assertEquals(16, f.kb); assertTrue(f.rounded)
        val w = C64Games.all.first { it.name == "Wonder Boy" }
        assertEquals(5, w.mapper); assertEquals(64, w.kb); assertFalse(w.rounded)
        assertTrue(C64Games.all.filter { !it.rounded }.all { Rules.c64(it.mapper, it.kb) == null })   // o que a base pede, o firmware aceita
        assertNull(Rules.c64(f.mapper, f.kb))
    }

    @Test fun buscaEEscolha() {
        assertEquals(listOf("Wonder Boy"), C64Db.search(C64Games.all, "wonder boy").map { it.name })
        assertTrue(C64Db.search(C64Games.all, "  ").isEmpty())
        assertEquals("Wonder Boy", C64Db.pick(C64Games.all, "wonder BOY").first?.name)
        val (none, empty) = C64Db.pick(C64Games.all, "zzzz-nao-existe"); assertNull(none); assertTrue(empty.isEmpty())
        val (amb, cands) = C64Db.pick(C64Games.all, "a"); assertNull(amb); assertTrue(cands.size > 1)
        assertEquals(cands.size, cands.map { it.mapper to it.kb }.toSet().size)
    }

    @Test fun cliPreencheMapperETamanho() {
        assertEquals(5, oscr.cli.c64Game("Wonder Boy").mapper)
        for (l in Lang.entries) assertTrue(I18n.t(l, S.C64_SEARCH).contains("c64.json"), "$l")
    }
}
