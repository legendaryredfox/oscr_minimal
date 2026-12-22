// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File
import kotlin.test.*

/** rom-header (F-22, D325). As ROMs sintéticas e os CRC32 são os de host/tests/test_rom_header.py: as duas implementações geram os mesmos bytes. */
class RomHeaderTest {
    private fun fill(n: Int) = ByteArray(n) { (it * 7 + (it shr 8)).toByte() }
    private fun hex(s: String) = s.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    private fun pad(s: String, n: Int, c: Char = ' ') = s.padEnd(n, c).encodeToByteArray()
    private fun ByteArray.put(at: Int, vararg parts: ByteArray): ByteArray { var p = at; for (x in parts) { x.copyInto(this, p); p += x.size }; return this }
    private fun crc(d: ByteArray) = crc32(d).toUInt().toString(16).uppercase().padStart(8, '0')

    private fun snes(size: Int = 0x20000, base: Int = 0x7FC0, mode: Int = 0x20) =
        RomHeader.write(fill(size).put(base, pad("JOGO DE TESTE", 21), byteArrayOf(mode.toByte(), 2, 7, 3, 1, 0x33, 0), hex("FFFF0000")), emptyMap(), "snes")
    private fun md() = RomHeader.write(fill(0x4000)
        .put(0x100, pad("SEGA MEGA DRIVE ", 16), pad("(C)TEST 2026.DEC", 16), pad("JOGO", 48), pad("GAME", 48), pad("GM 00000000-00", 14), ByteArray(2), pad("J", 16))
        .put(0x1A0, hex("0000000000003FFF00FF000000FFFFFF"), pad("", 64), pad("JUE", 16)), emptyMap(), "md")
    private fun gb(cgb: Int = 0) = RomHeader.write(fill(0x8000).put(0x104, hex("CEED6666"))
        .put(0x134, pad("TESTE", 15, '\u0000'), byteArrayOf(cgb.toByte()), pad("01", 2), byteArrayOf(0, 0x13, 0, 3, 1, 0x33, 0)), emptyMap(), "gb")
    private fun gba() = RomHeader.write(fill(0x1000).put(4, hex("24FFAE51")).put(0xA0, pad("TESTE", 12, '\u0000'), pad("ABCE01", 6), hex("96"), ByteArray(10)), emptyMap(), "gba")
    private fun n64(xor: Int = 0) = fill(0x2000).put(0, hex("80371240")).put(0x20, pad("TESTE", 20)).put(0x3B, pad("NTEE", 4), ByteArray(1)).let { b -> ByteArray(b.size) { b[it xor xor] } }
    private fun nes(b6: Int = 0x10, b7: Int = 0, tail: ByteArray = ByteArray(8), prg: Int = 2, chr: Int = 1) =
        pad("NES\u001a", 4) + byteArrayOf(prg.toByte(), chr.toByte(), b6.toByte(), b7.toByte()) + tail + fill(prg * 16384 + chr * 8192)
    private fun campos(d: ByteArray, system: String? = null) = RomHeader.read(d, system).second.associate { it.key to it.value }
    private fun erro(d: ByteArray, vararg ch: Pair<String, String>) = assertFailsWith<HeaderError> { RomHeader.write(d, mapOf(*ch)) }.code

    private class Vetor(val rom: ByteArray, val crc: String, vararg ch: Pair<String, String>) { val changes = mapOf(*ch) }
    private val vetores get() = listOf(
        Vetor(snes(), "B24C246C", "title" to "NOVO \\x82\\xA0", "ram_kb" to "8", "version" to "2"),
        Vetor(snes(0x30000, 0xFFC0, 0x31), "5C3C87D9", "region" to "0x02", "rom_kb" to "0x0C"),
        Vetor(ByteArray(512) + snes(), "A9A30582", "title" to "COPIADORA"),
        Vetor(md(), "7CA687C5", "title_overseas" to "NEW GAME", "region" to "E", "sram" to "200001-203FFF"),
        Vetor(gb(), "7A4861C4", "title" to "SEIS", "cgb" to "0x80", "ram_kb" to "128"),
        Vetor(gba(), "7429A8C4", "title" to "NOVO", "code" to "XYZP", "version" to "1"),
        Vetor(n64(), "300E215B", "title" to "NOVO", "code" to "NABP", "version" to "3"),
        Vetor(n64(1), "55061577", "title" to "NOVO", "code" to "NABP", "version" to "3"),
        Vetor(n64(3), "C3FA231A", "title" to "NOVO", "code" to "NABP", "version" to "3"),
        Vetor(nes(), "D6A55D11", "mapper" to "66", "mirroring" to "vertical", "battery" to "1"),
        Vetor(nes(), "2E3312F5", "format" to "nes2", "mapper" to "355", "submapper" to "2", "timing" to "pal", "prg_nvram" to "8192"),
    )

    @Test fun mesmosBytesDaImplementacaoPython() {
        for (v in vetores) {
            val original = v.rom.copyOf(); val out = RomHeader.write(v.rom, v.changes)
            assertEquals(v.crc, crc(out), v.changes.toString()); assertContentEquals(original, v.rom)       // a entrada não muda
            assertTrue(RomHeader.checksums(out).all { it.ok })
            assertContentEquals(v.rom, RomHeader.write(v.rom, campos(v.rom))); assertContentEquals(v.rom, RomHeader.write(v.rom, emptyMap()))
        }
    }

    @Test fun sistemaPeloConteudo() {
        assertEquals(listOf("snes", "md", "gb", "gba", "n64", "n64", "n64", "nes"), listOf(snes(), md(), gb(), gba(), n64(), n64(1), n64(3), nes()).map { RomHeader.detectSystem(it) })
        assertNull(RomHeader.detectSystem(ByteArray(0x20000))); assertNull(RomHeader.detectSystem(ByteArray(0)))
    }

    @Test fun checksumIgualAoDaLeitura() {
        for ((d, s) in listOf(snes() to CartSystem.SNES, gb() to CartSystem.GB, gba() to CartSystem.GBA))
            assertEquals(CheckStatus.OK, verifyRom(s, RomHeader.write(d, mapOf("version" to "4"))).status)
        assertEquals(CheckStatus.OK, verifyRom(CartSystem.MD, RomHeader.write(md(), mapOf("serial" to "GM X"))).status)
    }

    @Test fun snesChecksumExHiRomERecusas() {
        val b = snes().put(0x7FDC, hex("12345678"))
        assertFalse(RomHeader.checksums(b).single().ok); assertContentEquals(snes(), RomHeader.write(b, emptyMap()))
        val ex = ByteArray(0x600000).put(0x40FFC0, pad("EXHIROM", 21), hex("35000D00013300"), hex("FFFF0000"))
        val out = RomHeader.write(ex, mapOf("title" to "OUTRO"))
        assertEquals('O'.code.toByte(), out[0x40FFC0]); assertTrue(RomHeader.checksums(out).single().ok)
        assertEquals("map_position", erro(snes(), "map" to "0x21")); assertEquals("0x30", campos(RomHeader.write(snes(), mapOf("map" to "0x30")))["map"])
        assertEquals("checksum_size", erro(ByteArray(0x38000).put(0x7FC0, pad("X", 21), hex("20000800010000"), hex("FFFF0000")), "version" to "1"))
    }

    @Test fun megaDrive() {
        assertTrue(RomHeader.checksums(md() + ByteArray(0x4000) { -1 }).single().ok)
        val pirata = md().put(0x100, pad("PIRATA", 16))
        assertNull(RomHeader.detectSystem(pirata)); assertEquals("PIRATA", campos(pirata, "md")["console"])
        for ((faixa, tipo) in listOf("200001-203FFF" to 0xF8, "200000-203FFE" to 0xF0, "200000-20FFFF" to 0xE0)) {
            val out = RomHeader.write(md(), mapOf("sram" to faixa))
            assertEquals(tipo, out.u8(0x1B2)); assertEquals(faixa, campos(out)["sram"]); assertContentEquals(md(), RomHeader.write(out, mapOf("sram" to "none")))
        }
        val eeprom = RomHeader.write(md(), mapOf("sram" to "200001-203FFF")).also { it[0x1B2] = 0xE8.toByte() }
        assertEquals(0xE8, RomHeader.write(eeprom, mapOf("sram" to "200001-203fff")).u8(0x1B2))
        for (ruim in listOf("", "200001", "203FFF-200001", "xyz-1", "0-1000000")) assertEquals("bad_value", erro(md(), "sram" to ruim))
    }

    @Test fun textoENumeros() {
        assertEquals("text_long", erro(gb(0x80), "title" to "A".repeat(16)))
        assertEquals(0xC0, RomHeader.write(gb(), mapOf("title" to "B".repeat(15), "cgb" to "0xC0")).u8(0x143))
        for (ruim in listOf("ação", "a\\", "\\xZZ", "a\\n", "\t")) assertEquals("text_char", erro(gba(), "title" to ruim))
        assertEquals("A\\x5CB\\xFF", campos(RomHeader.write(gba(), mapOf("title" to "A\\x5CB\\xff")))["title"])
        for ((k, v) in listOf("version" to "256", "version" to "-1", "version" to "x", "version" to "\u0663", "region" to "0x100", "ram_kb" to "3", "ram_kb" to "0x1FF"))
            assertEquals("bad_value", erro(snes(), k to v), "$k=$v")
        assertEquals("unknown_field", erro(snes(), "nada" to "1"))
    }

    @Test fun nesFormatoETamanhos() {
        val two = RomHeader.write(nes(), mapOf("format" to "nes2"))
        assertEquals(listOf("nes2", "8192", "0", "0"), listOf("format", "prg_ram", "prg_nvram", "chr_ram").map { campos(two)[it] })
        assertEquals(listOf("8192", "8192"), listOf("prg_nvram", "chr_ram").map { campos(RomHeader.write(nes(0x12, chr = 0), mapOf("format" to "nes2")))[it] })
        assertContentEquals(nes(), RomHeader.write(two, mapOf("format" to "ines")))
        assertEquals("bad_value", erro(RomHeader.write(two, mapOf("mapper" to "300")), "format" to "ines")); assertEquals("nes2_only", erro(nes(), "submapper" to "1"))
        val old = nes(0x10, 0x44, pad("iskDude!", 8)); assertEquals("1", campos(old)["mapper"])
        assertContentEquals(byteArrayOf(0x12) + ByteArray(9), RomHeader.write(old, mapOf("battery" to "1")).copyOfRange(6, 16)); assertContentEquals(old, RomHeader.write(old, emptyMap()))
        assertEquals("nes_size", erro(nes(), "prg_kb" to "64")); assertEquals("bad_value", erro(nes(), "prg_kb" to "20"))
        assertEquals("24", campos(nes(b7 = 8, tail = byteArrayOf(0, 0x0F, 0, 0, 0, 0, 0, 0), prg = 0x35))["prg_kb"])
    }

    @Test fun todoCampoTemNomeNosIdiomas() {
        for (v in vetores) for (f in RomHeader.read(RomHeader.write(v.rom, v.changes)).second) assertNotNull(oscr.cli.Msg.row("romhdr.f." + f.key), f.key)
    }

    private fun cli(vararg argv: String): Pair<Int, String> {
        val out = StringBuilder()
        val io = oscr.cli.CliIo({ out.appendLine(it) }, { }, false, false, { null }, { emptyList() }, { _, _ -> error("sem porta") }, ".")
        return oscr.cli.Cli.run(argv.toList(), io) to out.toString()
    }

    @Test fun comandoDaCli() {
        val dir = java.nio.file.Files.createTempDirectory("romheader").toFile()
        try {
            val src = File(dir, "jogo.gba").also { it.writeBytes(gba()) }
            val (c0, o0) = cli("--json", "rom-header", "-i", src.path)
            assertEquals(0, c0); assertTrue("\"title\"" in o0 && "TESTE" in o0 && "\"output\"" !in o0, o0); assertEquals(1, dir.list()!!.size)
            val (c1, o1) = cli("--json", "rom-header", "-i", src.path, "--field", "title=A=B", "--field", "version=2")
            val out = File(dir, "jogo_header.gba")
            assertEquals(0, c1); assertTrue(crc(out.readBytes()) in o1, o1); assertEquals("A=B", campos(out.readBytes())["title"]); assertEquals("2", campos(out.readBytes())["version"])
            assertEquals(64, cli("--json", "rom-header", "-i", src.path, "-o", src.path, "--field", "version=2").first)
            assertContentEquals(gba(), src.readBytes())
            for ((extra, reason) in listOf("version" to "syntax", "nada=1" to "unknown_field", "version=999" to "bad_value")) {
                val (c, o) = cli("--json", "rom-header", "-i", src.path, "--field", extra)
                assertEquals(64, c); assertTrue(reason in o, o)
            }
            src.writeBytes(ByteArray(0x9000))
            val (c2, o2) = cli("--json", "rom-header", "-i", src.path); assertEquals(1, c2); assertTrue("no_header" in o2, o2)
        } finally { dir.deleteRecursively() }
    }
}
