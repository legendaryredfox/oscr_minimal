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

/** PC Engine / TurboGrafx-16 (F-20, D267): sistema 40, modo HuCard ou TurboChip, tamanho detectado ou 1024 KB, Tennokoe Bank, textos nos 4 idiomas. Espelha host/tests/test_pce.py e pc-tests/test_pce.cpp. */
class PceTest {
    @Test fun idEExtensao() {
        assertEquals(40, CartSystem.PCE.id); assertEquals(".pce", CartSystem.PCE.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
        assertTrue(CartSystem.PCE.needsAdapter)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "pce" })

    @Test fun opcoes() {
        assertEquals(listOf("mapper", "prg", "ram"), OPTIONS["pce"])
        assertEquals("3", parseArgs(listOf("save-read", "-s", "pce", "--mapper", "3", "--ram", "2")).opts["mapper"])
    }

    @Test fun regras() {
        for ((m, kb) in listOf(0 to 0, 1 to 0, 0 to 1024, 1 to 1024)) assertNull(Rules.pce(m, kb), "$m $kb")
        for ((m, kb) in listOf(2 to 0, 0 to 512, 1 to 2560)) assertNotNull(Rules.pce(m, kb), "$m $kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.PCE_HINT).contains("#345"), "$l")
            assertTrue(I18n.t(l, S.V_PCE_SIZE).contains("1024"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.PCE_HINT), I18n.t(l, S.PCE_HINT))
        }
    }
}
