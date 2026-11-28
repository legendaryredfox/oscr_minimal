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
