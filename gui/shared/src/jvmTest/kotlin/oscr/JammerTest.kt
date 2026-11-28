// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import oscr.cli.parseArgs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Bandai Little Jammer (F-20, D263): sistema 37, tamanho de 1, 2 ou 4 MB, com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_jammer.py e pc-tests/test_lj.cpp. */
class JammerTest {
    @Test fun idEExtensao() {
        assertEquals(37, CartSystem.JAMMER.id); assertEquals(".bin", CartSystem.JAMMER.ext)
        val ids = CartSystem.entries.map { it.id }
        assertEquals(ids.size, ids.toSet().size)
    }

    @Test fun saiuDosPlanejados() {
        assertFalse(PLANNED_SYSTEMS.any { it.key == "jammer" })
        assertTrue(PLANNED_SYSTEMS.any { it.key == "jammerpro" })
    }

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("prg"), OPTIONS["jammer"])
        assertEquals("4096", parseArgs(listOf("dump", "-s", "jammer", "--prg", "4096")).opts["prg"])
        assertTrue(CartSystem.JAMMER.needsAdapter)
    }

    @Test fun tamanhos() {
        for (kb in listOf(1024, 2048, 4096)) assertNull(Rules.romSize(CartSystem.JAMMER, kb), "$kb")
        for (kb in listOf(0, 512, 3072, 8192)) assertNotNull(Rules.romSize(CartSystem.JAMMER, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.JAMMER_HINT).contains("LittleJammer.cpp"), "$l")
            assertTrue(I18n.t(l, S.V_JAMMER_SIZE).contains("4096"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.JAMMER_HINT), I18n.t(l, S.JAMMER_HINT))
        }
    }
}
