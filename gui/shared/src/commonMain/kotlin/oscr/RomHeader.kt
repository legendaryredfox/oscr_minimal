// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** [code] é a chave da mensagem (`romhdr.<code>` no catálogo das CLIs); [params], os campos dela. */
class HeaderError(val code: String, vararg params: Pair<String, Any?>) : IllegalArgumentException(code) { val params: List<Pair<String, Any?>> = params.toList() }

/** [choices]: valores possíveis, quando a lista é fechada (lista suspensa na GUI). [maxLen]: tamanho do texto em bytes. */
data class HeaderField(val key: String, val value: String, val choices: List<String> = emptyList(), val maxLen: Int = 0)

/** [key]: checksum, header ou global. [computed] null: o tamanho da ROM não permite calcular. */
data class HeaderSum(val key: String, val stored: Int, val computed: Int?, val digits: Int, val ok: Boolean) {
    fun hex(v: Int?): String = v?.toString(16)?.uppercase()?.padStart(digits, '0') ?: "?"
}

/**
 * Cabeçalho de um arquivo de ROM: ver e mudar os campos (F-22, D325). Só no PC, sobre os bytes do arquivo. Espelho de host/oscr_host/romheader.py
 * (os mesmos vetores nos testes). O sistema é reconhecido pelo conteúdo, nunca pela extensão. [write] devolve uma cópia: muda só os campos pedidos e
 * recalcula os checksums. No N64 não há o que recalcular: o CRC1 e o CRC2 cobrem 1 MB a partir de $1000, fora do cabeçalho.
 */
object RomHeader {
    val SYSTEMS = listOf("snes", "nes", "md", "gba", "gb", "n64")

    // ---------------------------------------------------------------- texto e números

    private fun hex2(v: Int) = (v and 0xFF).toString(16).uppercase().padStart(2, '0')

    /** ASCII como está; o resto como \xNN, para nada se perder na ida e volta. O enchimento do fim (espaço e zero) sai. */
    private fun textGet(b: ByteArray, at: Int, size: Int): String {
        var end = at + size
        while (end > at && (b.u8(end - 1) == 0x20 || b.u8(end - 1) == 0)) end--
        return buildString { for (i in at until end) { val c = b.u8(i); if (c in 0x20..0x7E && c != 0x5C) append(c.toChar()) else append("\\x").append(hex2(c)) } }
    }

    private fun isHex(c: Char) = c in '0'..'9' || c in 'a'..'f' || c in 'A'..'F'

    private fun textPut(key: String, text: String, size: Int, pad: Int): ByteArray {
        val out = ArrayList<Byte>()
        var i = 0
        while (i < text.length) {
            val c = text[i]
            if (c == '\\') {
                if (i + 3 >= text.length || text[i + 1] != 'x' || !isHex(text[i + 2]) || !isHex(text[i + 3])) throw HeaderError("text_char", "field" to key)
                out += text.substring(i + 2, i + 4).toInt(16).toByte(); i += 4
                continue
            }
            if (c !in ' '..'~') throw HeaderError("text_char", "field" to key)
            out += c.code.toByte(); i++
        }
        if (out.size > size) throw HeaderError("text_long", "field" to key, "max" to size, "n" to out.size)
        return ByteArray(size) { out.getOrElse(it) { pad.toByte() } }
    }

    /** Decimal ou hexadecimal com 0x, só com algarismos ASCII. */
    private fun number(text: String): Long? {
        val t = text.trim(); val hex = t.startsWith("0x", true)
        val digits = if (hex) t.substring(2) else t
        if (digits.length !in 1..8 || !digits.all { if (hex) isHex(it) else it in '0'..'9' }) return null
        return digits.toLong(if (hex) 16 else 10)
    }

    private fun intPut(key: String, text: String, limit: Int): Int =
        number(text)?.takeIf { it <= limit }?.toInt() ?: throw HeaderError("bad_value", "field" to key, "value" to text, "allowed" to "0-$limit")

    private fun pick(key: String, text: String, choices: List<String>): String =
        text.trim().lowercase().takeIf { it in choices } ?: throw HeaderError("bad_value", "field" to key, "value" to text, "allowed" to choices.joinToString(", "))

    // ---------------------------------------------------------------- campos simples (tabela por sistema)

    private enum class Kind { TEXT, HEX, INT, SIZE }

    /** [off] conta da base do cabeçalho. [sizes]: (código, KB) de um byte que vale um tamanho. */
    private class Spec(val key: String, val kind: Kind, val off: Int, val size: Int = 1, val pad: Int = 0x20, val sizes: List<Pair<Int, Int>> = emptyList()) {
        fun get(b: ByteArray, base: Int): HeaderField {
            val at = base + off
            return when (kind) {
                Kind.TEXT -> HeaderField(key, textGet(b, at, size), maxLen = size)
                Kind.SIZE -> HeaderField(key, sizes.firstOrNull { it.first == b.u8(at) }?.second?.toString() ?: "0x${hex2(b.u8(at))}", sizes.map { it.second.toString() })
                Kind.HEX -> HeaderField(key, "0x" + hex2(b.u8(at)))
                Kind.INT -> HeaderField(key, b.u8(at).toString())
            }
        }

        fun put(b: ByteArray, base: Int, text: String) {
            val at = base + off
            when (kind) {
                Kind.TEXT -> textPut(key, text, size, pad).copyInto(b, at)
                Kind.SIZE -> {
                    val v = number(text)
                    val code = if (text.trim().startsWith("0x", true)) v else sizes.firstOrNull { it.second.toLong() == v }?.first?.toLong()      // 0xNN: o código cru
                    if (code == null || code > 0xFF) throw HeaderError("bad_value", "field" to key, "value" to text, "allowed" to sizes.joinToString(", ") { it.second.toString() })
                    b[at] = code.toByte()
                }
                else -> b[at] = intPut(key, text, 255).toByte()
            }
        }
    }

    private val SNES = listOf(
        Spec("title", Kind.TEXT, 0x00, 21),
        Spec("map", Kind.HEX, 0x15),
        Spec("chipset", Kind.HEX, 0x16),
        Spec("rom_kb", Kind.SIZE, 0x17, sizes = (5..13).map { it to (1 shl it) }),
        Spec("ram_kb", Kind.SIZE, 0x18, sizes = listOf(0 to 0) + (1..8).map { it to (1 shl it) }),
        Spec("region", Kind.HEX, 0x19),
        Spec("maker", Kind.HEX, 0x1A),
        Spec("version", Kind.INT, 0x1B),
    )
    private val MD = listOf(
        Spec("console", Kind.TEXT, 0x100, 16),
        Spec("copyright", Kind.TEXT, 0x110, 16),
        Spec("title_domestic", Kind.TEXT, 0x120, 48),
        Spec("title_overseas", Kind.TEXT, 0x150, 48),
        Spec("serial", Kind.TEXT, 0x180, 14),
        Spec("devices", Kind.TEXT, 0x190, 16),
        Spec("region", Kind.TEXT, 0x1F0, 3),
    )
    private val GB = listOf(
        Spec("cgb", Kind.HEX, 0x143),
        Spec("sgb", Kind.HEX, 0x146),
        Spec("maker", Kind.TEXT, 0x144, 2, 0),
        Spec("cart_type", Kind.HEX, 0x147),
        Spec("rom_kb", Kind.SIZE, 0x148, sizes = (0..8).map { it to (32 shl it) }),
        Spec("ram_kb", Kind.SIZE, 0x149, sizes = listOf(0 to 0, 1 to 2, 2 to 8, 3 to 32, 5 to 64, 4 to 128)),
        Spec("region", Kind.HEX, 0x14A),
        Spec("version", Kind.INT, 0x14C),
    )
    private val GBA = listOf(
        Spec("title", Kind.TEXT, 0xA0, 12, 0),
        Spec("code", Kind.TEXT, 0xAC, 4),
        Spec("maker", Kind.TEXT, 0xB0, 2),
        Spec("version", Kind.INT, 0xBC),
    )
    private val N64 = listOf(
        Spec("title", Kind.TEXT, 0x20, 20),
        Spec("code", Kind.TEXT, 0x3B, 4),
        Spec("version", Kind.INT, 0x3F),
    )

    private fun sum(b: ByteArray, from: Int, to: Int, step: Int = 1): Long { var s = 0L; var i = from; while (i < to) { s += b.u8(i); i += step }; return s }
    private fun be16(b: ByteArray, at: Int) = (b.u8(at) shl 8) or b.u8(at + 1)
    private fun be32(b: ByteArray, at: Int): Long = (be16(b, at).toLong() shl 16) or be16(b, at + 2).toLong()
    private fun putBe16(b: ByteArray, at: Int, v: Int) { b[at] = (v shr 8).toByte(); b[at + 1] = v.toByte() }
    private fun ascii(b: ByteArray, at: Int, s: String) = at + s.length <= b.size && s.indices.all { b.u8(at + it) == s[it].code }
    private fun starts(b: ByteArray, at: Int, vararg v: Int) = at + v.size <= b.size && v.indices.all { b.u8(at + it) == v[it] }

    // ---------------------------------------------------------------- SNES

    internal fun snesValid(b: ByteArray, h: Int): Boolean {
        if (b.size < h + 0x20) return false
        val comp = b.u16(h + 0x1C); val chk = b.u16(h + 0x1E)
        return comp xor chk == 0xFFFF
    }

    /** Cabeçalho com o checksum estragado: título em ASCII e byte de mapeamento conhecido. */
    private fun snesPlausible(b: ByteArray, h: Int): Boolean = b.size >= h + 0x20 && (0 until 21).all { b.u8(h + it) in 0x20..0x7E } &&
        b.u8(h + 0x15) and 0xE0 == 0x20 && (b.u8(h + 0x15) and 0x0F) in setOf(0, 1, 2, 3, 5, 0xA)

    private fun snesMapFits(b: ByteArray, h: Int) = (b.u8(h + 0x15) and 1) == (if (h == 0x7FC0) 0 else 1)      // LoROM em $7FC0; HiROM em $FFC0; ExHiROM em $40FFC0

    internal fun snesBase(b: ByteArray): Int? {
        val places = listOf(0x40FFC0, 0x7FC0, 0xFFC0)
        val valid = places.filter { snesValid(b, it) }
        return valid.firstOrNull { snesMapFits(b, it) } ?: valid.firstOrNull() ?: places.firstOrNull { snesPlausible(b, it) && snesMapFits(b, it) }
    }

    /** Soma com o resto espelhado até a potência de 2, a conta que Verify.kt também usa; null se o resto não divide a parte maior. */
    internal fun snesSum(b: ByteArray): Int? {
        val p = b.size.takeHighestOneBit(); val rest = b.size - p
        if (rest == 0) return (sum(b, 0, p) and 0xFFFF).toInt()
        return if (p % rest != 0) null else ((sum(b, 0, p) + sum(b, p, b.size) * (p / rest)) and 0xFFFF).toInt()
    }

    private fun snesNeutral(b: ByteArray, h: Int) { b[h + 0x1C] = -1; b[h + 0x1D] = -1; b[h + 0x1E] = 0; b[h + 0x1F] = 0 }

    // ---------------------------------------------------------------- Mega Drive

    /** Soma até o fim da ROM que o cabeçalho declara ($1A4), a faixa que o código de partida da Sega confere; fim inválido ou [whole]: o arquivo todo. */
    internal fun mdSum(b: ByteArray, whole: Boolean = false): Int {
        val end = (be32(b, 0x1A4) + 1).takeIf { !whole && it > 0x200 && it <= b.size }?.toInt() ?: b.size
        return (((sum(b, 0x200, end, 2) shl 8) + sum(b, 0x201, end, 2)) and 0xFFFF).toInt()
    }

    internal fun hasSega(b: ByteArray) = ascii(b, 0x100, "SEGA") || ascii(b, 0x101, "SEGA")
    private fun hex6(v: Long) = v.toString(16).uppercase().padStart(6, '0')
    private fun mdSramGet(b: ByteArray) = if (!ascii(b, 0x1B0, "RA")) "none" else hex6(be32(b, 0x1B4)) + "-" + hex6(be32(b, 0x1B8))

    private fun mdSramPut(b: ByteArray, text: String) {
        val t = text.trim()
        if (t.equals("none", true)) { b.fill(0x20, 0x1B0, 0x1BC); return }
        val ends = t.split("-").map { number("0x$it") }
        val start = ends.getOrNull(0); val end = ends.getOrNull(1)
        if (ends.size != 2 || start == null || end == null || start > end || end > 0xFFFFFF) throw HeaderError("bad_value", "field" to "sram", "value" to text, "allowed" to "none, 200001-203FFF")
        if (t.uppercase() == mdSramGet(b)) return                       // a mesma faixa: não mexe no byte do tipo (pode ser EEPROM)
        val kind = if (start and 1L != end and 1L) 0xE0 else if (start and 1L == 1L) 0xF8 else 0xF0        // com bateria: 16 bits, só ímpares, só pares
        b[0x1B0] = 'R'.code.toByte(); b[0x1B1] = 'A'.code.toByte(); b[0x1B2] = kind.toByte(); b[0x1B3] = 0x20
        putBe16(b, 0x1B4, (start shr 16).toInt()); putBe16(b, 0x1B6, start.toInt()); putBe16(b, 0x1B8, (end shr 16).toInt()); putBe16(b, 0x1BA, end.toInt())
    }

    // ---------------------------------------------------------------- Game Boy e GBA

    private fun gbTitle(b: ByteArray) = Spec("title", Kind.TEXT, 0x134, if (b.u8(0x143) and 0x80 != 0) 15 else 16, 0)      // no cartucho de Color o 16º byte é a marca CGB
    private fun gbHeaderSum(b: ByteArray) = (-sum(b, 0x134, 0x14D) - 25).toInt() and 0xFF
    private fun gbGlobalSum(b: ByteArray) = (sum(b, 0, b.size) - b.u8(0x14E) - b.u8(0x14F)).toInt() and 0xFFFF
    private fun gbaSum(b: ByteArray) = (-(sum(b, 0xA0, 0xBD) + 0x19)).toInt() and 0xFF

    // ---------------------------------------------------------------- N64: a ordem dos bytes do arquivo muda (.z64, .v64, .n64)

    /** XOR no endereço que leva o arquivo à ordem do console, ou null se não é N64. */
    private fun n64Order(b: ByteArray): Int? = when {
        starts(b, 0, 0x80, 0x37, 0x12, 0x40) -> 0
        starts(b, 0, 0x37, 0x80, 0x40, 0x12) -> 1
        starts(b, 0, 0x40, 0x12, 0x37, 0x80) -> 3
        else -> null
    }
    private fun n64Head(b: ByteArray, xor: Int) = ByteArray(0x40) { b[it xor xor] }

    // ---------------------------------------------------------------- NES / Famicom

    private val NES_MIRROR = listOf("horizontal", "vertical", "four")
    private val NES_TIMING = listOf("ntsc", "pal", "multi", "dendy")
    private val NES_FORMATS = listOf("ines", "nes2")
    private val NES_RAMS = linkedMapOf("prg_ram" to (10 to 0), "prg_nvram" to (10 to 4), "chr_ram" to (11 to 0), "chr_nvram" to (11 to 4))
    private val NES_RAM_SIZES = listOf("0") + (1..15).map { (64 shl it).toString() }
    private val NES2_ONLY = listOf("submapper", "timing") + NES_RAMS.keys
    private val NES_KEYS = listOf("format", "mapper", "submapper", "mirroring", "battery", "prg_kb", "chr_kb", "timing") + NES_RAMS.keys

    private fun nes2(b: ByteArray) = b.u8(7) and 0x0C == 0x08
    /** iNES antigo, com lixo ("DiskDude!") nos bytes 7 a 15: só o byte 6 vale para o mapper. */
    private fun nesOld(b: ByteArray) = !nes2(b) && (b.u8(7) and 0x0C != 0 || (12..15).any { b.u8(it) != 0 })
    private fun nesMapper(b: ByteArray): Int =
        if (nesOld(b)) b.u8(6) shr 4 else (b.u8(6) shr 4) or (b.u8(7) and 0xF0) or (if (nes2(b)) (b.u8(8) and 0x0F) shl 8 else 0)

    private fun nesRomBytes(b: ByteArray, lsb: Int, shift: Int, unit: Int): Long {
        val msb = if (nes2(b)) (b.u8(9) shr shift) and 0x0F else 0
        if (msb == 0x0F) return (1L shl minOf(b.u8(lsb) shr 2, 40)) * ((b.u8(lsb) and 3) * 2 + 1)         // forma de expoente do NES 2.0
        return ((msb shl 8) or b.u8(lsb)).toLong() * unit
    }
    private fun kb(n: Long) = if (n % 1024 == 0L) (n / 1024).toString() else "$n B"

    private fun nesFields(b: ByteArray): List<HeaderField> = buildList {
        add(HeaderField("format", if (nes2(b)) "nes2" else "ines", NES_FORMATS)); add(HeaderField("mapper", nesMapper(b).toString()))
        if (nes2(b)) add(HeaderField("submapper", (b.u8(8) shr 4).toString()))
        add(HeaderField("mirroring", if (b.u8(6) and 8 != 0) "four" else NES_MIRROR[b.u8(6) and 1], NES_MIRROR))
        add(HeaderField("battery", (b.u8(6) shr 1 and 1).toString(), listOf("0", "1")))
        add(HeaderField("prg_kb", kb(nesRomBytes(b, 4, 0, 16384)))); add(HeaderField("chr_kb", kb(nesRomBytes(b, 5, 4, 8192))))
        if (nes2(b)) {
            add(HeaderField("timing", NES_TIMING[b.u8(12) and 3], NES_TIMING))
            for ((key, place) in NES_RAMS) add(HeaderField(key, NES_RAM_SIZES[(b.u8(place.first) shr place.second) and 0x0F], NES_RAM_SIZES))
        }
    }

    private fun nesFormat(b: ByteArray, value: String) {
        val want = pick("format", value, NES_FORMATS)
        if (want == (if (nes2(b)) "nes2" else "ines")) return
        if (want == "nes2") {
            // o iNES não diz a RAM e o emulador supõe 8 KB; no NES 2.0 zero quer dizer "não tem", então a suposição vai escrita
            val ram = if (b.u8(6) and 2 != 0) 0x70 else 0x07; val pal = b.u8(9) and 1
            b[7] = ((b.u8(7) and 0xF3) or 0x08).toByte()
            byteArrayOf(0, 0, ram.toByte(), if (b.u8(5) != 0) 0 else 0x07, pal.toByte(), 0, 0, 0).copyInto(b, 8)
            return
        }
        if (nesMapper(b) > 255) throw HeaderError("bad_value", "field" to "mapper", "value" to nesMapper(b).toString(), "allowed" to "0-255")
        if (b.u8(9) != 0) throw HeaderError("nes2_only", "field" to (if (b.u8(9) and 0x0F != 0) "prg_kb" else "chr_kb"))
        val pal = if (b.u8(12) and 3 == 1) 1 else 0
        b[7] = (b.u8(7) and 0xF3).toByte()
        byteArrayOf(0, pal.toByte(), 0, 0, 0, 0, 0, 0).copyInto(b, 8)
    }

    /** Troca os bits de [mask] do byte [at] por [v]. */
    private fun bits(b: ByteArray, at: Int, mask: Int, v: Int) { b[at] = ((b.u8(at) and mask.inv()) or (v and mask)).toByte() }

    private fun nesPut(b: ByteArray, key: String, value: String) {
        val two = nes2(b)
        if (key in NES2_ONLY && !two) throw HeaderError("nes2_only", "field" to key)
        when (key) {
            "mapper" -> { val m = intPut(key, value, if (two) 4095 else 255); bits(b, 6, 0xF0, m shl 4); bits(b, 7, 0xF0, m); if (two) bits(b, 8, 0x0F, m shr 8) }
            "submapper" -> bits(b, 8, 0xF0, intPut(key, value, 15) shl 4)
            "mirroring" -> bits(b, 6, 0x09, mapOf("horizontal" to 0, "vertical" to 1, "four" to 8).getValue(pick(key, value, NES_MIRROR)))
            "battery" -> bits(b, 6, 0x02, pick(key, value, listOf("0", "1")).toInt() shl 1)
            "prg_kb", "chr_kb" -> {
                val prg = key == "prg_kb"; val unit = if (prg) 16 else 8
                val v = intPut(key, value, (if (two) 0xEFF else 0xFF) * unit)
                if (v % unit != 0) throw HeaderError("bad_value", "field" to key, "value" to value, "allowed" to "$unit × N")
                val n = v / unit
                b[if (prg) 4 else 5] = n.toByte()
                if (two) { if (prg) bits(b, 9, 0x0F, n shr 8) else bits(b, 9, 0xF0, (n shr 8) shl 4) }
            }
            "timing" -> bits(b, 12, 0x03, NES_TIMING.indexOf(pick(key, value, NES_TIMING)))
            else -> { val (at, shift) = NES_RAMS.getValue(key); bits(b, at, 0x0F shl shift, NES_RAM_SIZES.indexOf(pick(key, value, NES_RAM_SIZES)) shl shift) }
        }
    }

    private fun nesCheckSize(b: ByteArray, body: Int) {
        val need = (if (b.u8(6) and 4 != 0) 512 else 0) + nesRomBytes(b, 4, 0, 16384) + nesRomBytes(b, 5, 4, 8192)
        if (need > body) throw HeaderError("nes_size", "need" to need, "size" to body)
    }

    // ---------------------------------------------------------------- entrada

    private val MIN = mapOf("nes" to 16, "n64" to 0x1000, "gba" to 0xC0, "gb" to 0x150, "md" to 0x200, "snes" to 0x8000)
    private fun isNes(d: ByteArray) = starts(d, 0, 0x4E, 0x45, 0x53, 0x1A)
    private fun copier(d: ByteArray) = if (d.size % 1024 == 512) 512 else 0        // cabeçalho de copiadora do SNES (.smc)
    private fun body(d: ByteArray, skip: Int) = if (skip == 0) d else d.copyOfRange(skip, d.size)

    /** Sistema do arquivo pelas marcas do cabeçalho, ou null. */
    fun detectSystem(d: ByteArray): String? = when {
        isNes(d) && d.size >= 16 -> "nes"
        n64Order(d) != null && d.size >= MIN.getValue("n64") -> "n64"
        d.size >= MIN.getValue("gba") && starts(d, 4, 0x24, 0xFF, 0xAE, 0x51) && d.u8(0xB2) == 0x96 -> "gba"
        d.size >= MIN.getValue("md") && hasSega(d) -> "md"
        d.size >= MIN.getValue("gb") && starts(d, 0x104, 0xCE, 0xED, 0x66, 0x66) -> "gb"
        else -> if (snesBase(body(d, copier(d))) != null) "snes" else null
    }

    private class Opened(val system: String, val skip: Int, val base: Int)

    /** [system] impõe o sistema: serve para o pirata sem a marca no lugar. */
    private fun open(d: ByteArray, system: String?): Opened {
        val found = system ?: detectSystem(d) ?: throw HeaderError("no_header")
        if (found !in SYSTEMS) throw HeaderError("bad_system", "system" to found, "systems" to SYSTEMS.joinToString(", "))
        val skip = if (found == "snes") copier(d) else 0
        if (d.size - skip < MIN.getValue(found) || (found == "nes" && !isNes(d)) || (found == "n64" && n64Order(d) == null)) throw HeaderError("no_header")
        val base = if (found == "snes") snesBase(body(d, skip)) ?: throw HeaderError("no_header") else 0
        return Opened(found, skip, base)
    }

    private fun specs(system: String, b: ByteArray): List<Spec> = when (system) {
        "snes" -> SNES; "md" -> MD; "gb" -> listOf(gbTitle(b)) + GB; "gba" -> GBA; else -> N64
    }

    /** Sistema e campos na ordem de exibição. */
    fun read(d: ByteArray, system: String? = null): Pair<String, List<HeaderField>> {
        val o = open(d, system)
        if (o.system == "nes") return o.system to nesFields(d)
        val b = if (o.system == "n64") n64Head(d, n64Order(d)!!) else body(d, o.skip)
        val out = specs(o.system, b).map { it.get(b, o.base) }
        return o.system to (if (o.system == "md") out + HeaderField("sram", mdSramGet(b)) else out)
    }

    private fun check(key: String, stored: Int, computed: Int, digits: Int) = HeaderSum(key, stored, computed, digits, stored == computed)

    /** Checksums do cabeçalho com o valor calculado. Lista vazia no NES (não tem) e no N64 (não depende do cabeçalho). */
    fun checksums(d: ByteArray, system: String? = null): List<HeaderSum> {
        val o = open(d, system); val h = o.base
        val b = if (o.system == "n64" || o.system == "nes") d else body(d, o.skip)
        return when (o.system) {
            "snes" -> {
                val chk = b.u16(h + 0x1E); val valid = snesValid(b, h)
                val total = snesSum(if (valid) b else b.copyOf().also { snesNeutral(it, h) })          // o par gravado não soma 0x1FE: conta como se já estivesse certo
                listOf(HeaderSum("checksum", chk, total, 4, total == chk && valid))
            }
            "md" -> listOf(check("checksum", be16(b, 0x18E), mdSum(b), 4))
            "gb" -> listOf(check("header", b.u8(0x14D), gbHeaderSum(b), 2), check("global", be16(b, 0x14E), gbGlobalSum(b), 4))
            "gba" -> listOf(check("header", b.u8(0xBD), gbaSum(b), 2))
            else -> emptyList()
        }
    }

    /** Cópia de [d] com os campos de [changes] trocados e os checksums refeitos. Sem mudanças, só refaz os checksums. */
    fun write(d: ByteArray, changes: Map<String, String>, system: String? = null): ByteArray {
        val o = open(d, system)
        val b = body(d.copyOf(), o.skip)
        val keys = if (o.system == "nes") NES_KEYS else specs(o.system, b).map { it.key } + (if (o.system == "md") listOf("sram") else emptyList())
        changes.keys.firstOrNull { it !in keys }?.let { throw HeaderError("unknown_field", "field" to it, "fields" to keys.joinToString(", ")) }
        when (o.system) {
            "nes" -> {
                if (changes.isNotEmpty() && nesOld(b)) b.fill(0, 7, 16)
                changes["format"]?.let { nesFormat(b, it) }
                for (k in keys) if (k != "format") changes[k]?.let { nesPut(b, k, it) }
                if ("prg_kb" in changes || "chr_kb" in changes) nesCheckSize(b, d.size - 16)
                return b
            }
            "n64" -> {
                val xor = n64Order(d)!!; val head = n64Head(d, xor)
                apply(head, 0, N64, changes)
                for (i in head.indices) b[i xor xor] = head[i]
                return b
            }
            "gb" -> {                                                    // a marca CGB antes do título: ela muda o tamanho dele
                apply(b, 0, GB.take(1), changes)
                apply(b, 0, specs("gb", b), changes - "cgb")
            }
            else -> apply(b, o.base, specs(o.system, b), changes)
        }
        if (o.system == "md") changes["sram"]?.let { mdSramPut(b, it) }
        if (o.system == "snes") changes["map"]?.let { if (!snesMapFits(b, o.base)) throw HeaderError("map_position", "value" to it.trim()) }
        fix(b, o.system, o.base)
        return if (o.skip == 0) b else d.copyOfRange(0, o.skip) + b
    }

    private fun apply(b: ByteArray, base: Int, specs: List<Spec>, changes: Map<String, String>) { for (s in specs) changes[s.key]?.let { s.put(b, base, it) } }

    private fun fix(b: ByteArray, system: String, h: Int) {
        when (system) {
            "snes" -> {
                snesNeutral(b, h)
                val total = snesSum(b) ?: throw HeaderError("checksum_size", "size" to b.size)
                le16(total xor 0xFFFF).copyInto(b, h + 0x1C); le16(total).copyInto(b, h + 0x1E)
            }
            "md" -> putBe16(b, 0x18E, mdSum(b))
            "gb" -> { b[0x14D] = gbHeaderSum(b).toByte(); putBe16(b, 0x14E, gbGlobalSum(b)) }
            "gba" -> b[0xBD] = gbaSum(b).toByte()
        }
    }
}
