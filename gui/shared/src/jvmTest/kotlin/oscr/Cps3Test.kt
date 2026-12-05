// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

/** Capcom CPS3 (F-20, D280): o sistema 48, os chips do rom-write (a parte no campo `chip`) e a imagem, iguais ao host (host/tests/test_cps3.py). */
class Cps3Test {
    @Test fun sistemaEChips() {
        assertEquals(48, CartSystem.CPS3.id)
        assertEquals(".bin", CartSystem.CPS3.ext)
        assertTrue(CartSystem.CPS3.needsAdapter)
        val chips = FlashChip.forSystem(CartSystem.CPS3)
        assertEquals(listOf("cps3-bios", "cps3-simm128", "cps3-simm64"), chips.map { it.key })
        assertEquals(listOf(0, 1, 2), chips.map { it.code })
        assertEquals(listOf(0, 1, 2), chips.map { it.mapper })
        assertTrue(chips.all { it.accessory && it.backupCode == it.code })      // backup antes de apagar: a BIOS e os SIMMs não têm outra cópia
        assertTrue(PLANNED_SYSTEMS.isEmpty())
    }

    @Test fun imagem() {
        assertEquals(512, RomImages.splitCps3(ByteArray(0x80000)).prgKb)
        assertFailsWith<RomImageException> { RomImages.splitCps3(ByteArray(0)) }
        assertFailsWith<RomImageException> { RomImages.splitCps3(ByteArray(1000)) }
        assertFailsWith<RomImageException> { RomImages.splitCps3(ByteArray(16 * 1024 * 1024 + 512)) }
        val (chip, _) = RomImages.prepare(ByteArray(4096), FlashChip.CPS3_SIMM64)
        assertEquals(FlashChip.CPS3_SIMM64, chip)
    }
}
