// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.CRC32

/**
 * NPower GB Memory Module (F-20, D250): a lista de jogos do menu, a extração e o mapeamento de 128 bytes, no PC. Espelha host/oscr_host/gbmem.py.
 * Formato do `GBMemory.py` do FlashGBX (Lesserkuma, GPL-3.0, `ParseMapData`): entradas do menu em 0x1C000 (0x10010 no de 256 Mbit), blocos de 128 KB.
 * Fica no jvmMain porque os títulos são Shift-JIS.
 */
object GbMem {
    const val SID = 34
    const val MAPPER_ROM = 0
    const val MAPPER_MAP = 1
    const val ROM_BYTES = 1048576
    const val BLOCK = 128 * 1024

    private class Layout(val first: Int, val step: Int, val charset: String)
    private val MENUS = mapOf(
        "NP M-MENU MENU" to Layout(0x1C000, 0x200, "Shift_JIS"),
        "GBMEM-MENU MMSA" to Layout(0x1C000, 0x200, "UTF-8"),
        "DMG MULTI MENU" to Layout(0x1C000, 0x800, "Shift_JIS"),
        "GBMEM-MENU 256M" to Layout(0x10010, 0x160, "UTF-8"),
    )

    data class Game(val index: Int, val title: String, val gameCode: String, val offset: Int, val size: Int, val crc32: String, val cgb: Boolean, val complete: Boolean)

    fun headerTitle(rom: ByteArray, base: Int = 0): String {
        val sb = StringBuilder()
        for (i in 0x134 until 0x144) { val b = rom.getOrNull(base + i)?.toInt()?.and(0xFF) ?: break; if (b !in 0x20 until 0x7F) break; sb.append(b.toChar()) }
        return sb.toString().trim()
    }

    fun isBlank(d: ByteArray): Boolean = d.isNotEmpty() && d.all { it == 0xFF.toByte() }

    fun menuKind(rom: ByteArray): String? = headerTitle(rom).takeIf { it in MENUS }

    private fun crc(d: ByteArray, from: Int, to: Int): String = CRC32().apply { update(d, from, to - from) }.value.let { "%08X".format(it) }

    private fun dec(b: ByteArray, from: Int, len: Int, cs: String): String {
        var n = 0
        while (n < len && b[from + n] != 0.toByte()) n++
        while (n > 0 && b[from + n - 1] == 0xFF.toByte()) n--
        return String(b, from, n, charset(cs)).trim()
    }

    private fun sizeFromHeader(rom: ByteArray, off: Int, size: Int): Int {
        if (off + 0x149 > rom.size) return size
        val code = rom[off + 0x148].toInt() and 0xFF
        return if (code <= 8) minOf(size, 32768 shl code) else size
    }

    fun parseMenu(rom: ByteArray): List<Game> {
        if (isBlank(rom) || rom.size < 0x150) return emptyList()
        val kind = menuKind(rom)
        if (kind == null) {
            val size = sizeFromHeader(rom, 0, rom.size)
            return listOf(Game(0, headerTitle(rom), "", 0, size, crc(rom, 0, minOf(size, rom.size)), rom[0x143].toInt() and 0x80 != 0, rom.size >= size))
        }
        val l = MENUS.getValue(kind)
        val out = mutableListOf<Game>()
        for (i in 0 until 8) {
            val pos = l.first + i * l.step
            if (pos + 64 > rom.size) break
            val bb = ByteBuffer.wrap(rom, pos, 7).order(ByteOrder.LITTLE_ENDIAN)
            val idx = bb.get().toInt() and 0xFF; val fOff = bb.get().toInt() and 0xFF; bb.get(); val fSize = bb.short.toInt() and 0xFFFF
            if (idx == 0xFF || fSize == 0 || fSize == 0xFFFF || fOff == 0xFF) continue
            val off = fOff * BLOCK
            val size = sizeFromHeader(rom, off, fSize * BLOCK)
            val end = minOf(off + size, rom.size)
            val title = dec(rom, pos + 19, 44, l.charset).ifEmpty { headerTitle(rom, off) }
            val cgb = off + 0x143 < rom.size && rom[off + 0x143].toInt() and 0x80 != 0
            out += Game(i + 1, title, dec(rom, pos + 7, 12, "US-ASCII"), off, size, crc(rom, minOf(off, end), end), cgb, off + size <= rom.size)
        }
        return out
    }

    fun extract(rom: ByteArray, g: Game): ByteArray = rom.copyOfRange(g.offset, g.offset + g.size)

    /** O mapeamento de 128 bytes: null se curto; `blank` se tudo 0xFF. */
    fun parseMap(m: ByteArray): Map<String, Any?>? {
        if (m.size < 128) return null
        if (isBlank(m)) return linkedMapOf("blank" to true, "num_games" to 0)
        var n = 0
        for (i in 1 until 8) if (!(m[i * 3] == 0xFF.toByte() && m[i * 3 + 1] == 0xFF.toByte() && m[i * 3 + 2] == 0xFF.toByte())) n++
        val bb = ByteBuffer.wrap(m).order(ByteOrder.LITTLE_ENDIAN)
        val fSize = bb.getShort(24).toInt() and 0xFFFF; val bSize = bb.getShort(26).toInt() and 0xFFFF; val writes = bb.getShort(110).toInt() and 0xFFFF
        fun hex(from: Int, len: Int) = (from until from + len).joinToString("") { "%02X".format(m[it].toInt() and 0xFF) }
        return linkedMapOf("blank" to false, "num_games" to n, "title" to dec(m, 40, 44, "Shift_JIS"), "game_code" to dec(m, 28, 12, "US-ASCII"),
            "timestamp" to dec(m, 84, 18, "US-ASCII"), "kiosk_id" to dec(m, 102, 8, "US-ASCII"), "write_count" to writes, "cart_id" to hex(112, 8),
            "mapper_params" to hex(0, 24), "rom_blocks" to fSize, "sram_blocks" to bSize)
    }
}
