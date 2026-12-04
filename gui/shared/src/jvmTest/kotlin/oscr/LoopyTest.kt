// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Casio Loopy (F-20, D274): sistema 45, tamanho da ROM pelo cabeçalho ou `--prg` múltiplo de 512 KB (LoopyCore.h). Espelha host/tests/test_loopy.py. */
class LoopyTest {
    @Test fun idEExtensao() {
        assertEquals(45, CartSystem.LOOPY.id); assertEquals(".bin", CartSystem.LOOPY.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "loopy" })

    @Test fun opcoes() {
        assertEquals(listOf("prg"), OPTIONS["loopy"])
        assertTrue(CartSystem.LOOPY.needsAdapter)
    }

    @Test fun tamanho() {
        for (kb in listOf(0, 512, 1024, 2048, 4096)) assertNull(Rules.romSize(CartSystem.LOOPY, kb), "$kb")
        for (kb in listOf(256, 1000, 8192)) assertNotNull(Rules.romSize(CartSystem.LOOPY, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.LOOPY_HINT).contains("CasioLoopy.cpp") && I18n.t(l, S.LOOPY_HINT).contains("46"), "$l")
            assertTrue(I18n.t(l, S.V_LOOPY_SIZE).contains("4096"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.LOOPY_HINT), I18n.t(l, S.LOOPY_HINT))
        }
    }
}
