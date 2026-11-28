// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** NPower GB Memory Module (F-20, D250): menu e mapeamento no PC. Espelha host/tests/test_gbmem.py. */
class GbMemTest {
    private fun game(title: String, code: Int, cgb: Boolean, fill: Int): ByteArray {
        val g = ByteArray(32768 shl code) { fill.toByte() }
        title.toByteArray().copyInto(g, 0x134)
        g[0x143] = if (cgb) 0x80.toByte() else 0
        g[0x148] = code.toByte()
        return g
    }

    private fun rom(entries: List<Triple<String, Int, Int>>, cgbLast: Boolean = false): ByteArray {
        val r = ByteArray(GbMem.ROM_BYTES) { 0xFF.toByte() }
        "NP M-MENU MENU".toByteArray().copyInto(r, 0x134)
        entries.forEachIndexed { i, (title, blk, code) ->
            val g = game(title, code, cgbLast && i == entries.size - 1, 0x20 + i)
            g.copyInto(r, blk * GbMem.BLOCK)
            val e = ByteBuffer.allocate(63).order(ByteOrder.LITTLE_ENDIAN)
            e.put(i.toByte()); e.put(blk.toByte()); e.put(0); e.putShort(maxOf(1, g.size / GbMem.BLOCK).toShort()); e.putShort(0)
            e.put("DMG-XXXJ".toByteArray().copyOf(12)); e.put(title.toByteArray(charset("Shift_JIS")).copyOf(44))
            e.array().copyInto(r, 0x1C000 + i * 0x200)
        }
        return r
    }

    @Test fun idEPlanejados() {
        assertEquals(34, CartSystem.GBMEM.id)
        assertTrue(PLANNED_SYSTEMS.none { it.key == "gbmem" })
    }

    @Test fun menu() {
        val r = rom(listOf(Triple("TETRIS", 1, 2), Triple("ZELDA DX", 2, 3)), cgbLast = true)
        assertEquals("NP M-MENU MENU", GbMem.menuKind(r))
        val g = GbMem.parseMenu(r)
        assertEquals(listOf("TETRIS", "ZELDA DX"), g.map { it.title })
        assertEquals(listOf(1, 2), g.map { it.index })
        assertEquals(131072, g[0].size); assertEquals(262144, g[1].size); assertTrue(g[1].cgb)
        assertEquals("ZELDA DX", String(GbMem.extract(r, g[1]), 0x134, 8))
    }

    @Test fun tamanhoPeloCabecalhoESemMenu() {
        assertEquals(32768, GbMem.parseMenu(rom(listOf(Triple("SMALL", 1, 0))))[0].size)
        val one = game("POKEMON", 5, false, 0x11)
        val g = GbMem.parseMenu(one)
        assertNull(GbMem.menuKind(one)); assertEquals(1, g.size); assertEquals("POKEMON", g[0].title); assertEquals(0, g[0].index)
        val blank = ByteArray(GbMem.ROM_BYTES) { 0xFF.toByte() }
        assertTrue(GbMem.isBlank(blank)); assertTrue(GbMem.parseMenu(blank).isEmpty())
    }

    @Test fun mapeamento() {
        val m = ByteArray(128) { 0xFF.toByte() }
        assertEquals(true, GbMem.parseMap(m)!!["blank"])
        val b = ByteBuffer.wrap(m).order(ByteOrder.LITTLE_ENDIAN)
        byteArrayOf(0xA8.toByte(), 0, 0, 1, 2, 3, 4, 5, 6).copyInto(m, 0)
        b.putShort(24, 8); b.putShort(26, 0)
        "DMG-AAAJ".toByteArray().copyOf(12).copyInto(m, 28)
        "テスト".toByteArray(charset("Shift_JIS")).copyOf(44).copyInto(m, 40)
        "28/11/202612:00:00".toByteArray().copyInto(m, 84)
        "KIOSK001".toByteArray().copyInto(m, 102)
        b.putShort(110, 3)
        val r = GbMem.parseMap(m)!!
        assertEquals(2, r["num_games"]); assertEquals("テスト", r["title"]); assertEquals("KIOSK001", r["kiosk_id"]); assertEquals(3, r["write_count"])
        assertNull(GbMem.parseMap(ByteArray(10)))
    }
}
