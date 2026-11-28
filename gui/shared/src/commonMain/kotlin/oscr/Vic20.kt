// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Commodore VIC-20 (F-20, D256): as mesmas regras de firmware/oscr/include/dumper/Vic20Core.h.
 * O mapa é o índice da tabela `VIC20MAP` do núcleo `VIC20.cpp` do OSCR (onde ficam o primeiro e o segundo bloco); o tamanho de cada bloco vai em PRG (primeiro) e CHR (segundo).
 */
object Vic20 {
    /** Código de cada mapa na ordem do núcleo: nibble alto = primeiro bloco, nibble baixo = segundo (0 = não tem). */
    val MAPS: List<Int> = listOf(0x20, 0x24, 0x2A, 0x46, 0x60, 0x6A, 0x70, 0xA0, 0xB0)
    /** Mapa padrão: $A000, 8 KB (o mesmo `checkStatus` do núcleo). */
    const val DEFAULT_MAP = 7

    /** KB que o núcleo aceita num bloco: /BLK1, /BLK2 e /BLK3 leem 4 ou 8; a metade alta do /BLK3, 4; o /BLK5, 2, 4 ou 8; a metade alta do /BLK5, 2 ou 4. */
    fun blockSizes(blk: Int): Set<Int> = when (blk) {
        0x2, 0x4, 0x6 -> setOf(4, 8)
        0x7 -> setOf(4)
        0xA -> setOf(2, 4, 8)
        0xB -> setOf(2, 4)
        else -> emptySet()
    }

    fun twoBlocks(map: Int): Boolean = map in MAPS.indices && (MAPS[map] and 0x0F) != 0

    /** Combinações da tabela `VIC20SIZE` do núcleo (KB do primeiro bloco, KB do segundo). */
    private val SIZES = listOf(2 to 0, 4 to 0, 8 to 0, 4 to 4, 4 to 8, 8 to 4, 8 to 8)

    fun valid(map: Int, kb1: Int, kb2: Int): Boolean {
        if (map !in MAPS.indices) return false
        val hi = MAPS[map] shr 4; val lo = MAPS[map] and 0x0F
        if (kb1 !in blockSizes(hi)) return false
        if (if (lo == 0) kb2 != 0 else kb2 !in blockSizes(lo)) return false
        return (kb1 to kb2) in SIZES
    }

    /** Rótulo do mapa: "$A000" ou "$6000 + $A000". */
    fun label(map: Int): String {
        val c = MAPS.getOrNull(map) ?: return "-"
        val first = "\$%X000".format(c shr 4)
        return if (c and 0x0F == 0) first else "$first + \$%X000".format(c and 0x0F)
    }
}
