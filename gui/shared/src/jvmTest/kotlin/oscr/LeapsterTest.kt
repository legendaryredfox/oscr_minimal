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

/** LeapFrog Leapster (F-20, D278): sistema 47; ROM de 4, 8 ou 16 MB sempre pelo `--prg`; save com `mapper` 0 (EEPROM) ou 1 (flash). Espelha host/tests/test_leapster.py. */
class LeapsterTest {
    @Test fun idEExtensao() {
        assertEquals(47, CartSystem.LEAPSTER.id); assertEquals(".bin", CartSystem.LEAPSTER.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() {
        assertFalse(PLANNED_SYSTEMS.any { it.key == "leapster" })
        assertFalse(PLANNED_SYSTEMS.any { it.needs3v3 })
    }

    @Test fun opcoes() {
        assertEquals(listOf("mapper", "prg"), OPTIONS["leapster"])
        assertTrue(CartSystem.LEAPSTER.needsAdapter)
    }

    @Test fun tamanho() {
        for (kb in listOf(4096, 8192, 16384)) assertNull(Rules.romSize(CartSystem.LEAPSTER, kb), "$kb")
        for (kb in listOf(0, 2048, 6144, 32768)) assertNotNull(Rules.romSize(CartSystem.LEAPSTER, kb), "$kb")
    }

    @Test fun tempoDoWriteSave() {
        assertEquals(Pair(256, 40_000L), Proto.saveWriteTiming(47, 0, 0))
        assertEquals(Pair(Proto.DEFAULT_BLOCK, null), Proto.saveWriteTiming(47, 1, 0))
        assertEquals(Pair(Proto.DEFAULT_BLOCK, null), Proto.saveWriteTiming(46, 0, 0))
        assertEquals(Pair(128, 40_000L), Proto.saveWriteTiming(47, 0, 128))
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.LEAPSTER_HINT).contains("3") && I18n.t(l, S.LEAPSTER_HINT).contains("16384"), "$l")
            assertTrue(I18n.t(l, S.V_LEAPSTER_SIZE).contains("16384"), "$l")
            assertTrue(I18n.t(l, S.LEAPSTER_EEPROM).contains("2048") && I18n.t(l, S.LEAPSTER_FLASH).contains("512"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.LEAPSTER_HINT), I18n.t(l, S.LEAPSTER_HINT))
        }
    }
}
