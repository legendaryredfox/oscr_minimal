// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

enum class CheckStatus { OK, MISMATCH, NA }

/** Resultado da verificação do checksum do cabeçalho (Mega Drive, SNES, GBA, Game Boy). Igual a host/oscr_host/verify.py. */
data class Check(val status: CheckStatus, val name: String = "", val expected: Int = 0, val computed: Int = 0) {
    fun hex(v: Int) = (v and 0xFFFF).toString(16).uppercase().padStart(4, '0')
}

private fun ByteArray.sumRange(from: Int, to: Int): Long { var s = 0L; for (i in from until to) s += this[i].toLong() and 0xFF; return s }

/** Vale a soma até o fim da ROM que o cabeçalho declara, a que o console confere (uma flash maior que o jogo sobra com $FF), ou a do arquivo todo. */
private fun md(d: ByteArray): Check {
    if (d.size < 0x200 || !RomHeader.hasSega(d)) return Check(CheckStatus.NA)
    val exp = (d.u8(0x18E) shl 8) or d.u8(0x18F); val total = RomHeader.mdSum(d)
    return Check(if (exp == total || exp == RomHeader.mdSum(d, whole = true)) CheckStatus.OK else CheckStatus.MISMATCH, "Mega Drive", exp, total)
}

private fun gba(d: ByteArray): Check {
    if (d.size < 0xC0 || d.u8(4) != 0x24 || d.u8(5) != 0xFF || d.u8(6) != 0xAE || d.u8(7) != 0x51) return Check(CheckStatus.NA)
    val comp = (-(d.sumRange(0xA0, 0xBD).toInt() + 0x19)) and 0xFF
    return Check(if (comp == d.u8(0xBD)) CheckStatus.OK else CheckStatus.MISMATCH, "GBA", d.u8(0xBD), comp)
}

private fun gb(d: ByteArray): Check {
    if (d.size < 0x150 || d.u8(0x104) != 0xCE || d.u8(0x105) != 0xED || d.u8(0x106) != 0x66 || d.u8(0x107) != 0x66) return Check(CheckStatus.NA)   // logo da Nintendo
    var x = 0
    for (i in 0x134 until 0x14D) x = (x - d.u8(i) - 1) and 0xFF
    return Check(if (x == d.u8(0x14D)) CheckStatus.OK else CheckStatus.MISMATCH, "Game Boy", d.u8(0x14D), x)
}

private fun snes(d: ByteArray): Check {
    val pos = RomHeader.snesBase(d)?.takeIf { RomHeader.snesValid(d, it) } ?: return Check(CheckStatus.NA)
    val total = RomHeader.snesSum(d) ?: return Check(CheckStatus.NA)
    val chk = d.u16(pos + 0x1E)
    return Check(if (total == chk) CheckStatus.OK else CheckStatus.MISMATCH, "SNES", chk, total)
}

fun verifyRom(system: CartSystem, data: ByteArray): Check = when (system) {
    CartSystem.MD -> md(data)
    CartSystem.GBA -> gba(data)
    CartSystem.SNES -> snes(data)
    CartSystem.GB -> gb(data)
    else -> Check(CheckStatus.NA)
}

/** H-8: status do `DETECT` que, antes de um `DUMP_ROM`, indicam slot vazio, erro ou cartucho de outro sistema (os slots dividem o barramento: um SNES no
 *  slot dele respondia ao `DETECT` do Mega Drive). 2 (sem `DETECT`) e 5 (índice do GB Smart) não contam. Igual a detect_suspect em verify.py. */
val DETECT_SUSPECT = setOf(1, 3, 4)
fun detectSuspect(status: Int): Boolean = status in DETECT_SUSPECT

/** Tipo de save do GBA achado na ROM (mesma numeração do OSCR e do campo "tipo de save"). Igual a gba_save_hint em verify.py. */
data class GbaSaveHint(val type: Int, val label: String, val tag: String)

private val gbaSaveIds = listOf(
    Triple("FLASH1M_V", 5, "Flash 128 KB"),
    Triple("FLASH512_V", 4, "Flash 64 KB"),
    Triple("FLASH_V", 4, "Flash 64 KB"),
    Triple("EEPROM_V", 2, "EEPROM 512 B / 8 KB"),
    Triple("SRAM_F_V", 3, "FRAM 32 KB"),
    Triple("SRAM_V", 3, "SRAM 32 KB"),
)

private fun ByteArray.indexOfAscii(s: String): Int {
    val n = s.length
    outer@ for (i in 0..size - n) {
        for (j in 0 until n) if (this[i + j] != s[j].code.toByte()) continue@outer
        return i
    }
    return -1
}

fun gbaSaveHint(rom: ByteArray): GbaSaveHint? {
    for ((needle, code, label) in gbaSaveIds) {
        val i = rom.indexOfAscii(needle)
        if (i >= 0) {
            var end = i + needle.length
            while (end < rom.size && end - i < 20 && rom[end] in 0x30..0x39) end++
            return GbaSaveHint(code, label, String(CharArray(end - i) { (rom[i + it].toInt() and 0xFF).toChar() }))
        }
    }
    return null
}

/** Compara duas leituras da mesma ROM (`dump --twice`, D125): (bytes diferentes, deslocamento do primeiro). Tamanhos diferentes contam o excesso; sem diferença nos bytes comuns, o primeiro é o fim do menor. Iguais: (0, -1). */
fun diffSummary(a: ByteArray, b: ByteArray): Pair<Int, Int> {
    val n = minOf(a.size, b.size)
    var count = 0; var first = -1
    for (i in 0 until n) if (a[i] != b[i]) { count++; if (first < 0) first = i }
    if (a.size != b.size && first < 0) first = n
    return (count + kotlin.math.abs(a.size - b.size)) to first
}
