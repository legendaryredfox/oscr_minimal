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

/** Texas Instruments TI-99/4A (F-20, D273): sistema 44, uma parte por leitura (mapper 0 a 2 = CROM, 3 a 7 = GROM n), regras iguais a TiCore.h. Espelha host/tests/test_ti99.py e pc-tests/test_ti99.cpp. */
class Ti99Test {
    @Test fun idEExtensao() {
        assertEquals(44, CartSystem.TI99.id); assertEquals(".bin", CartSystem.TI99.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "ti99" })

    @Test fun opcoes() {
        assertEquals(listOf("mapper", "prg"), OPTIONS["ti99"])
        assertTrue(CartSystem.TI99.needsAdapter)
    }

    @Test fun regras() {
        for (kb in listOf(4, 8, 12, 16)) assertNull(Rules.ti99(0, kb), "$kb")
        for (kb in listOf(0, 6, 32)) assertNotNull(Rules.ti99(0, kb), "$kb")
        assertNull(Rules.ti99(1, 0)); assertNull(Rules.ti99(2, 16)); assertNotNull(Rules.ti99(1, 8))
        for (p in 3..7) { assertNull(Rules.ti99(p, 0)); assertEquals(6144, Rules.ti99Bytes(p, 0)) }
        assertNotNull(Rules.ti99(8, 0))
        assertEquals(16384, Rules.ti99Bytes(1, 0)); assertEquals(12288, Rules.ti99Bytes(0, 12))
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.TI99_HINT).contains("TI99.cpp") && I18n.t(l, S.TI99_HINT).contains("48"), "$l")
            assertTrue(I18n.t(l, S.V_TI99_SIZE).contains("16"), "$l")
            assertTrue(I18n.f(l, S.TI99_GROM, 5).contains("5"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.TI99_HINT), I18n.t(l, S.TI99_HINT))
        }
    }
}
