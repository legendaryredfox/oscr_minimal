// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import oscr.cli.parseArgs
import kotlin.test.Test
import kotlin.test.assertContentEquals
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Bandai WonderSwan (F-20, D268): sistema 41, tamanho opcional (o cabeçalho diz), com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_ws.py e pc-tests/test_ws.cpp. */
class WsTest {
    @Test fun idEExtensao() {
        assertEquals(41, CartSystem.WS.id); assertEquals(".ws", CartSystem.WS.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "ws" })

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("prg"), OPTIONS["ws"])
        assertEquals("2048", parseArgs(listOf("dump", "-s", "ws", "--prg", "2048")).opts["prg"])
        assertTrue(CartSystem.WS.needsAdapter)
    }

    @Test fun tamanhos() {
        for (kb in listOf(0, 64, 256, 3072, 16384)) assertNull(Rules.romSize(CartSystem.WS, kb), "$kb")
        for (kb in listOf(32, 100, 16448, 32768)) assertNotNull(Rules.romSize(CartSystem.WS, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.WS_HINT).contains("WonderSwan.cpp"), "$l")
            assertTrue(I18n.t(l, S.WS_HINT).contains("3"), "$l")
            assertTrue(I18n.t(l, S.V_WS_SIZE).contains("16384"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.WS_HINT), I18n.t(l, S.WS_HINT))
        }
    }

    /** D306: sistema do WonderWitch; mesmas regras de split_ww em romimage.py. */
    @Test fun sistemaDoWonderWitch() {
        assertEquals(listOf(FlashChip.WW_OS), FlashChip.forSystem(CartSystem.WS))
        assertTrue(FlashChip.WW_OS.accessory); assertEquals(listOf(0, 128, 0), listOf(FlashChip.WW_OS.backupCode, FlashChip.WW_OS.backupPrg, FlashChip.WW_OS.backupChr))
        assertEquals(0, FlashChip.GAMESHARK.backupPrg)
        val fbin = ByteArray(384 * 128) { (it * 7 + it / 251).toByte() }
        val (chip, img) = RomImages.prepare(fbin, FlashChip.WW_OS)
        assertEquals(FlashChip.WW_OS, chip); assertEquals(1, RomImages.chipCode(chip, img))
        assertContentEquals(fbin, img.body); assertContentEquals(fbin, RomImages.wwEncode(RomImages.wwDecode(fbin)))
        // o laço do núcleo, palavra a palavra
        val flash = ByteArray(65536) { 0xFF.toByte() }
        for (i in fbin.indices step 128) {
            var key = 0xFF
            for (j in 0 until 128 step 2) {
                flash[i + j] = (fbin[i + j].toInt() xor key).toByte(); flash[i + j + 1] = (fbin[i + j + 1].toInt() xor fbin[i + j].toInt()).toByte()
                key = fbin[i + j + 1].toInt()
            }
        }
        listOf(0xEA, 0, 0, 0, 0xE0, 0, 384 and 0xFF, 384 shr 8).forEachIndexed { k, v -> flash[0xFFF0 + k] = v.toByte() }
        assertContentEquals(flash, img.rom)
        assertContentEquals(fbin, RomImages.splitWw(ByteArray(6 * 65536) + flash + ByteArray(65536)).body)      // o backup ou um dump servem de entrada
        for ((n, p) in listOf(0 to RomImageProblem.WW_SIZE, 126 to RomImageProblem.WW_SIZE, 129 to RomImageProblem.WW_SIZE, 65522 to RomImageProblem.WW_TOO_BIG, 65536 to RomImageProblem.WW_TOO_BIG, 131072 to RomImageProblem.WW_NO_OS))
            assertEquals(p, (runCatching { RomImages.splitWw(ByteArray(n)) }.exceptionOrNull() as? RomImageException)?.problem, "$n")
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.ROM_WRITE_HINT_WW).contains("65520") && I18n.t(l, S.RIMG_WW_NO_OS).contains("64"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.ROM_WRITE_HINT_WW), I18n.t(l, S.ROM_WRITE_HINT_WW))
        }
    }
}
