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

/** Funtech Super A'can (F-20, D276): sistema 46; ROM pela assinatura ou `--prg` múltiplo de 512 KB; save com `mapper` 0 (SRAM) ou 1 (UM6650). Espelha host/tests/test_supercan.py. */
class SuperAcanTest {
    @Test fun idEExtensao() {
        assertEquals(46, CartSystem.SUPERCAN.id); assertEquals(".bin", CartSystem.SUPERCAN.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "supercan" })

    @Test fun opcoes() {
        assertEquals(listOf("mapper", "prg"), OPTIONS["supercan"])
        assertTrue(CartSystem.SUPERCAN.needsAdapter)
    }

    @Test fun tamanho() {
        for (kb in listOf(0, 512, 4096, 8192)) assertNull(Rules.romSize(CartSystem.SUPERCAN, kb), "$kb")
        for (kb in listOf(256, 1000, 8704)) assertNotNull(Rules.romSize(CartSystem.SUPERCAN, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.SUPERACAN_HINT).contains("#715") && I18n.t(l, S.SUPERACAN_HINT).contains("UM6650"), "$l")
            assertTrue(I18n.t(l, S.V_SUPERACAN_SIZE).contains("8192"), "$l")
            assertTrue(I18n.t(l, S.SUPERACAN_UM6650).contains("256"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.SUPERACAN_HINT), I18n.t(l, S.SUPERACAN_HINT))
        }
    }

    /** D277: gravação da flash dos repro; mesmas regras de split_acan em romimage.py. */
    @Test fun gravacaoDaFlash() {
        assertEquals(listOf(FlashChip.ACAN_FLASH), FlashChip.forSystem(CartSystem.SUPERCAN))
        assertFalse(FlashChip.ACAN_FLASH in FlashChip.forSystem(CartSystem.MD))
        val (chip, img) = RomImages.prepare(ByteArray(1024 * 1024), FlashChip.ACAN_FLASH)
        assertEquals(FlashChip.ACAN_FLASH, chip); assertEquals(1024, img.prgKb); assertEquals(1, RomImages.chipCode(chip, img))
        for (n in listOf(0, 256 * 1024, 9 * 1024 * 1024)) {
            val e = runCatching { RomImages.splitAcan(ByteArray(n)) }.exceptionOrNull() as? RomImageException
            assertNotNull(e, "$n")
            assertEquals(if (n > RomImages.ACAN_MAX_BYTES) RomImageProblem.ACAN_TOO_BIG else RomImageProblem.ACAN_SIZE, e.problem)
        }
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.ROM_WRITE_HINT_ACAN).contains("512") && I18n.t(l, S.RIMG_ACAN_TOO_BIG).contains("8192"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.ROM_WRITE_HINT_ACAN), I18n.t(l, S.ROM_WRITE_HINT_ACAN))
        }
    }
}
