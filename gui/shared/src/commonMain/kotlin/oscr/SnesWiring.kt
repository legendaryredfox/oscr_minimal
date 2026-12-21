// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Fiação (LoROM ou HiROM) de um cartucho repro de SNES, medida pelo conteúdo (D317). Só lê, nunca grava.
 * Lê 128 KB com o tipo HiROM imposto (D164): os bancos $C0 e $C1 inteiros. Na fiação LoROM o A15 não chega à flash, então a metade de baixo
 * de cada banco repete a de cima; na HiROM as metades são trechos diferentes da ROM. Igual a host/oscr_host/sneswiring.py.
 */
enum class SnesWiring(val chip: FlashChip?) {
    LOROM(FlashChip.SNES_LOROM), HIROM(FlashChip.SNES_HIROM),
    /** Flash apagada (tudo $FF): não há conteúdo para comparar. */
    BLANK(null),
    /** Leitura que não decide (mau contato, placa que não liga a ROM na metade de baixo). */
    UNCLEAR(null);

    companion object {
        const val PROBE_KB = 128                                    // 1 Mbit, o menor tamanho que o firmware aceita impor
        private const val HALF = 0x8000
        private const val MIN_DIFF = PROBE_KB * 1024 / 2 / 100      // abaixo de 1% de bytes diferentes pode ser mau contato: não decide

        /** Byte de mapeamento do cabeçalho em [pos], ou null se o checksum e o complemento não fecham. */
        private fun headerMap(d: ByteArray, pos: Int): Int? {
            if (d.size < pos + 0x20) return null
            return if (d.u16(pos + 0x1C) xor d.u16(pos + 0x1E) == 0xFFFF) d.u8(pos + 0x15) else null
        }

        /** Mapeamento que o cabeçalho da ROM (sem cabeçalho de copiadora) declara; null se não dá para saber. */
        fun ofFile(rom: ByteArray): SnesWiring? {
            val lo = headerMap(rom, 0x7FC0)?.let { it and 1 == 0 } ?: false
            val hi = headerMap(rom, 0xFFC0)?.let { it and 1 == 1 } ?: false
            return if (lo == hi) null else if (lo) LOROM else HIROM
        }

        /** [d]: os 128 KB lidos como HiROM. */
        fun classify(d: ByteArray): SnesWiring {
            if (d.size != PROBE_KB * 1024) return UNCLEAR
            if (d.all { it == d[0] }) return if (d.u8(0) == 0xFF) BLANK else UNCLEAR      // outro valor constante é barramento solto (slot vazio, mau contato)
            var diff = 0
            var lowUniform = true
            for (bank in d.indices step 2 * HALF) for (i in bank until bank + HALF) {
                if (d[i] != d[i + HALF]) diff++
                if (d[i] != d[0]) lowUniform = false
            }
            if (diff == 0) return LOROM
            if (diff < MIN_DIFF || lowUniform) return UNCLEAR       // metade de baixo sem dados: a placa pode não ligar a ROM ali
            val hi = headerMap(d, 0xFFC0)
            return if (hi != null && hi and 1 == 0) UNCLEAR else HIROM      // cabeçalho LoROM em $FFC0 sem o espelho em $7FC0: contradição
        }

        fun probe(client: OscrClient, progress: Progress? = null): SnesWiring =
            classify(client.dumpRom(CartSystem.SNES, 0, 0, PROBE_KB, SnesType.CODES.getValue("hirom"), progress).data)
    }
}
