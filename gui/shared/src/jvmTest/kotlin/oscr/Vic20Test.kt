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

/** Commodore VIC-20 (F-20, D256): sistema 35, mapa e KB de cada bloco, com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_vic20.py e pc-tests/test_vic20.cpp. */
class Vic20Test {
    @Test fun idEExtensao() {
        assertEquals(35, CartSystem.VIC20.id); assertEquals(".bin", CartSystem.VIC20.ext)
        val ids = CartSystem.entries.map { it.id }
        assertEquals(ids.size, ids.toSet().size)
        assertTrue(CartSystem.entries.filter { it != CartSystem.MOCK }.all { it.id <= 63 })
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "vic20" })

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("mapper", "prg", "chr"), OPTIONS["vic20"])
        val a = parseArgs(listOf("dump", "-s", "vic20", "--mapper", "5", "--prg", "8", "--chr", "8"))
        assertEquals("5", a.opts["mapper"]); assertEquals("8", a.opts["chr"])
        assertTrue(CartSystem.VIC20.needsAdapter)
    }

    @Test fun combinacoes() {
        assertNull(Rules.vic20(7, 8, 0)); assertNull(Rules.vic20(7, 2, 0)); assertNull(Rules.vic20(8, 4, 0)); assertNull(Rules.vic20(6, 4, 0))
        assertNull(Rules.vic20(5, 8, 8)); assertNull(Rules.vic20(5, 4, 8)); assertNull(Rules.vic20(1, 4, 4))
        assertNotNull(Rules.vic20(8, 8, 0)); assertNotNull(Rules.vic20(0, 2, 0)); assertNotNull(Rules.vic20(7, 8, 4)); assertNotNull(Rules.vic20(5, 8, 0)); assertNotNull(Rules.vic20(9, 8, 0))
        assertEquals("\$A000", Vic20.label(7)); assertEquals("\$6000 + \$A000", Vic20.label(5))
    }

    @Test fun tabelaIgualAoNucleo() {
        // a ordem é a da `VIC20MAP` do núcleo (host/tests/test_vic20.py confere contra o VIC20.cpp)
        assertEquals(listOf(0x20, 0x24, 0x2A, 0x46, 0x60, 0x6A, 0x70, 0xA0, 0xB0), Vic20.MAPS)
        assertEquals(7, Vic20.DEFAULT_MAP)
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            val hint = I18n.t(l, S.VIC20_HINT)
            assertTrue(hint.contains("VIC20.cpp") && (hint.contains("5 V") || hint.contains("5 В")), "$l")
            assertTrue(I18n.t(l, S.V_VIC20_SIZE).contains("\$B000"), "$l")
            assertTrue(I18n.t(l, S.VIC20_MAP).contains("VIC-20"), "$l")
        }
    }
}
