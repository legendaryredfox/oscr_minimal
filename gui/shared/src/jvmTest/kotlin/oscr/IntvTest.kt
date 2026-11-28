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

/** Mattel Intellivision (F-20, D265): sistema 39, mapper e KB, base do projeto, textos nos 4 idiomas. Espelha host/tests/test_intv.py e pc-tests/test_intv.cpp. */
class IntvTest {
    @Test fun idEExtensao() {
        assertEquals(39, CartSystem.INTELLIVISION.id); assertEquals(".int", CartSystem.INTELLIVISION.ext)
        val ids = CartSystem.entries.map { it.id }
        assertEquals(ids.size, ids.toSet().size)
        assertTrue(CartSystem.INTELLIVISION.needsAdapter)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "intellivision" })

    @Test fun opcoes() {
        assertEquals(listOf("mapper", "prg"), OPTIONS["intellivision"])
        val a = parseArgs(listOf("dump", "-s", "intellivision", "--mapper", "3", "--prg", "48"))
        assertEquals("3", a.opts["mapper"]); assertEquals("48", a.opts["prg"])
    }

    @Test fun mappersETamanhos() {
        assertEquals((0..9).toList(), Intv.MAPPERS.map { it.id })
        assertNull(Rules.intv(0, 8)); assertNull(Rules.intv(0, 32)); assertNull(Rules.intv(1, 48)); assertNull(Rules.intv(3, 48)); assertNull(Rules.intv(5, 24))
        assertNotNull(Rules.intv(0, 48)); assertNotNull(Rules.intv(9, 44)); assertNotNull(Rules.intv(3, 32)); assertNotNull(Rules.intv(10, 16)); assertNotNull(Rules.intv(4, 0))
    }

    @Test fun base() {
        assertEquals(193, IntvGames.all.size)
        assertEquals(5, IntvGames.all.count { it.rounded })
        val (g, c) = IntvDb.pick(IntvGames.all, "dig dug")
        assertEquals("Dig Dug (USA)", g?.name); assertEquals(32, g?.kb); assertTrue(c.isEmpty())
        assertEquals(32, IntvGames.all.first { it.name.startsWith("Triple Challenge") }.kb)
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            val hint = I18n.t(l, S.INTV_HINT)
            assertTrue(hint.contains("Intellivision.cpp") && (hint.contains("5 V") || hint.contains("5 В")), "$l")
            assertTrue(I18n.t(l, S.V_INTV_SIZE).contains("48"), "$l")
            assertTrue(I18n.t(l, S.INTV_SEARCH).contains("int.json"), "$l")
        }
    }
}
