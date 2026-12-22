// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import kotlin.random.Random
import kotlin.test.*

/** Detecção da fiação LoROM/HiROM do cartucho repro de SNES (D317). Mesmos casos de host/tests/test_snes_wiring.py. */
class SnesWiringTest {
    private fun rom(header: SnesWiring? = null): ByteArray {
        val d = Random(7).nextBytes(256 * 1024)
        for (p in listOf(0x7FC0, 0xFFC0)) for (i in 0x1C..0x1F) d[p + i] = 0
        if (header != null) {
            val p = if (header == SnesWiring.LOROM) 0x7FC0 else 0xFFC0
            d[p + 0x15] = if (header == SnesWiring.LOROM) 0x20 else 0x21
            byteArrayOf(0xCB.toByte(), 0xED.toByte(), 0x34, 0x12).copyInto(d, p + 0x1C)
        }
        return d
    }

    /** O que o firmware lê dos bancos C0 e C1 com o tipo HiROM. */
    private fun asHirom(d: ByteArray, w: SnesWiring): ByteArray {
        if (w == SnesWiring.HIROM) return d.copyOf(0x20000)
        val a = d.copyOfRange(0, 0x8000); val b = d.copyOfRange(0x8000, 0x10000)
        return a + a + b + b
    }

    @Test fun medeAFiacaoSemDependerDoCabecalho() {
        for (h in listOf(SnesWiring.LOROM, SnesWiring.HIROM, null)) assertEquals(SnesWiring.HIROM, SnesWiring.classify(asHirom(rom(h), SnesWiring.HIROM)))
        for (h in listOf(SnesWiring.LOROM, null)) assertEquals(SnesWiring.LOROM, SnesWiring.classify(asHirom(rom(h), SnesWiring.LOROM)))
    }

    @Test fun vazioEDuvidoso() {
        assertEquals(SnesWiring.BLANK, SnesWiring.classify(ByteArray(0x20000) { -1 }))
        assertEquals(SnesWiring.UNCLEAR, SnesWiring.classify(ByteArray(0x20000) { 0xED.toByte() }))
        assertEquals(SnesWiring.UNCLEAR, SnesWiring.classify(ByteArray(0x10000)))
        assertEquals(SnesWiring.UNCLEAR, SnesWiring.classify(asHirom(rom(), SnesWiring.LOROM).also { it[5] = (it[5] + 1).toByte() }))
        val lo = rom(SnesWiring.LOROM).copyOf(0x8000)
        val off = ByteArray(0x8000) { -1 } + lo
        assertEquals(SnesWiring.UNCLEAR, SnesWiring.classify(off + off))
        val odd = rom().copyOfRange(0x18000, 0x20000) + lo
        assertEquals(SnesWiring.UNCLEAR, SnesWiring.classify(odd + odd))
    }

    @Test fun mapeamentoDoArquivo() {
        assertEquals(listOf(SnesWiring.LOROM, SnesWiring.HIROM, null), listOf(SnesWiring.LOROM, SnesWiring.HIROM, null).map { SnesWiring.ofFile(rom(it)) })
    }

    /** Conferência depois de gravar (D324). */
    @Test fun conferenciaImpoeTipoETamanho() {
        fun params(chip: FlashChip, kb: Int, h: SnesWiring? = null) = snesVerifyParams(chip, if (h != null || kb == 256) rom(h).copyOf(kb * 1024) else ByteArray(kb * 1024))
        assertEquals(256 to 2, params(FlashChip.SNES_HIROM, 256)); assertEquals(256 to 1, params(FlashChip.SNES_LOROM, 256))      // sem cabeçalho: a fiação gravada
        assertEquals(256 to 0, params(FlashChip.SNES_HIROM, 256, SnesWiring.HIROM))                                               // com cabeçalho: segue o cabeçalho
        assertEquals(256 to 0, params(FlashChip.SNES_LOROM, 256, SnesWiring.HIROM))                                               // fiação errada: a leitura acusa
        assertEquals(128 to 1, params(FlashChip.SNES_LOROM, 32)); assertEquals(384 to 1, params(FlashChip.SNES_LOROM, 300))
        assertEquals(128 to 0, params(FlashChip.SNES_LOROM, 32, SnesWiring.LOROM))
        assertEquals(6144 to 4, params(FlashChip.SNES_HIROM, 6144)); assertEquals(6144 to 1, params(FlashChip.SNES_LOROM, 6144))
        assertEquals(1024 to 1, params(FlashChip.SNES_EXLOROM_P1, 1024)); assertEquals(1024 to 2, params(FlashChip.SNES_EXHIROM_P1, 1024))
    }
}
