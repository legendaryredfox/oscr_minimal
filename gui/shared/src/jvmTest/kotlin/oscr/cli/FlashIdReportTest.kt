// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.DetectResult
import oscr.Lang
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/** H-10: o "Ler ID" da GUI e o `flash-id` da CLI montam o resultado pela mesma função; o nome do chip sai no idioma escolhido. */
class FlashIdReportTest {
    private fun det(status: Int, name: String, size: Long = 2L shl 20) = DetectResult(7, status, size, 0, 0, name)

    @Test fun oitoBitsComCandidatoEAvisoDeTamanho() {
        val r = FlashIdReport.of(det(0, "I=FFFF A=01AD B=0000 S=FFFF"), "8", 1024, Lang.EN)
        assertTrue(r.ok); assertEquals(EXIT_OK, r.exit)
        assertTrue(r.lines[0].startsWith("8-bit flash (flash adapter): I=FFFF A=01AD B=0000 S=FFFF (I = Intel 28F"))
        assertTrue(r.lines.any { it == "candidate: AM29F016B (29F032, 2048 KB, 5 V), answered routine A  ->  --flash-type 29f032 --flash-kb 2048" })
        assertTrue(r.lines.any { "the given size (1024 KB) differs from the table's (2048 KB)" in it })
        assertTrue("not a confirmation" in r.lines.last())
    }

    @Test fun rotuloTraduzido() {
        assertTrue(FlashIdReport.of(det(1, "I=FFFF A=FFFF B=FFFF S=FFFF"), "16", 2048, Lang.PT).lines.single().startsWith("flash de 16 bits: nenhum chip respondeu"))
        assertEquals("8 位闪存（闪存适配器）", FlashIdReport.label("8", Lang.ZH))
        for (bus in listOf("8", "plcc32", "16", "eprom", "md")) for (l in Lang.entries) assertFalse(FlashIdReport.label(bus, l).startsWith("fp.label"), "$bus $l")
    }

    @Test fun semChipEEprom() {
        val none = FlashIdReport.of(det(1, "ID FFFF"), "16", 2048, Lang.EN)
        assertFalse(none.ok); assertEquals(EXIT_NO_CART, none.exit); assertEquals(listOf("16-bit flash: no chip answered (ID 0000 or FFFF)"), none.lines)
        val ep = FlashIdReport.of(det(0, "EPROM 27C322", 4L shl 20), "eprom", null, Lang.EN)
        assertEquals(listOf("EPROM 27C322 (4 MB): EPROM 27C322"), ep.lines); assertEquals(emptyList<Any?>(), ep.json["candidates"])
    }

    @Test fun megaDrive() {
        val k = FlashIdReport.of(det(0, "S29GL064N 017E", 8L shl 20), "md", null, Lang.EN)
        assertEquals(listOf("Mega Drive cartridge flash: S29GL064N 017E  (8192 KB)"), k.lines); assertEquals("S29GL064N", k.json["chip"])
        val cfi = FlashIdReport.of(det(1, "CFI 1234", 4L shl 20), "md", null, Lang.EN)
        assertFalse(cfi.ok); assertEquals(EXIT_ERROR, cfi.exit); assertEquals(4L shl 20, cfi.json["size"])
        assertTrue("says it has 4096 KB" in cfi.lines.single() && cfi.lines.single().endsWith("Nothing was written."))
    }
}
