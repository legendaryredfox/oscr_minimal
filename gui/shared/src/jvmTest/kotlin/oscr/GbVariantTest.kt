// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import kotlin.test.*

/** Detecção da variante do cartucho repro de Game Boy (D318). Mesmos casos de host/tests/test_gb_variant.py. */
class GbVariantTest {
    private fun rom(type: Int = 0) = ByteArray(32768).also { it[0x147] = type.toByte() }
    private fun reply(saveType: Int, status: Int = 0, name: String = "GBFLASH") = DetectResult(6, status, 0, 0, saveType, name)

    @Test fun variantes() {
        for (code in listOf(1, 2, 3, 6, 7, 8)) assertEquals(code, GbVariant.decide(reply(code), rom()).chip?.code)
        assertNull(GbVariant.decide(reply(0, status = 1), rom(0x19)).chip)
        assertEquals(GbVariant.Result(FlashChip.GB_DIY_MBC3, fromFile = true), GbVariant.decide(reply(254), rom(0x13)))
        assertEquals(GbVariant.Result(FlashChip.GB_DIY_MBC5, fromFile = true), GbVariant.decide(reply(254), rom(0x1B)))
        assertNull(GbVariant.decide(reply(254), rom(1)).chip)
        assertTrue(GbVariant.decide(reply(0, name = "TETRIS"), rom()).oldFirmware)
    }
}
