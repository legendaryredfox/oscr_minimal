// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Mappers do Atari 5200 e do Atari 7800 (F-20, D209): os ids dos `readROM` dos núcleos Atari5200.cpp e Atari7800.cpp do OSCR.
 * As mesmas regras estão em host/oscr_host/atari.py e firmware/oscr/include/dumper/AtariCore.h (host/tests/test_atari.py confere as três).
 * Os nomes são nomes próprios: iguais em todos os idiomas. `sized` = tamanhos (KB) que o campo `prg` aceita; vazio = tamanho fixo (o campo é ignorado).
 * `default` = tamanho usado quando o campo fica em 0 (D314); 0 = o tamanho é obrigatório.
 */
object Atari {
    data class Mapper(val id: Int, val name: String, val sized: List<Int> = emptyList(), val default: Int = 0)

    val A5200 = listOf(
        Mapper(0, "Standard 4K/8K/16K/32K", listOf(4, 8, 16, 32)), Mapper(1, "Two Chip 16K"), Mapper(2, "Bounty Bob Strikes Back 40K"),
    )
    val A7800 = listOf(
        Mapper(0, "Standard 16K/32K/48K", listOf(16, 32, 48)), Mapper(1, "SuperGame 128K/256K", listOf(128, 256), 128), Mapper(2, "SuperGame 144K [78S9]"),
        Mapper(3, "F-18 Hornet 64K [78AB]"), Mapper(4, "Double Dragon/Rampage 128K [78AC]"), Mapper(5, "Realsports Baseball etc. 64K [78S4]"),
        Mapper(6, "Karateka (PAL) 64K [78S4]"), Mapper(7, "Bankset 32K/48K/64K/128K", listOf(32, 48, 64, 128)), 
        Mapper(8, "Crystal Quest/Bounty Bob/Super Circus Atari 32K-144K", listOf(32, 48, 64, 128, 144), 144),
    )

    fun mappers(system: CartSystem): List<Mapper> = if (system == CartSystem.A5200) A5200 else A7800

    /** KB que o `readROM` lê; 0 se mapper ou tamanho inválido. */
    fun a5200Kb(mapper: Int, kb: Int): Int = when (mapper) {
        0 -> if (kb in listOf(4, 8, 16, 32)) kb else 0
        1 -> 16
        2 -> 40
        else -> 0
    }

    private fun std(kb: Int) = if (kb > 32) 48 else if (kb > 16) 32 else 16

    /** KB que o `readROM` lê; 0 se mapper ou tamanho inválido. O bankset (7) lê duas vezes: acima de 64 KB o SuperGame de 128 KB, senão o padrão. */
    fun a7800Kb(mapper: Int, kb: Int): Int = when (mapper) {
        0 -> if (kb in listOf(16, 32, 48)) kb else 0
        7 -> if (kb in listOf(32, 48, 64, 128)) (if (kb > 64) 256 else 2 * std(kb)) else 0
        1, 8 -> A7800.first { it.id == mapper }.let { if (kb == 0) it.default else if (kb in it.sized) kb else 0 }
        2 -> 144; 3 -> 64; 4 -> 128; 5, 6 -> 64
        else -> 0
    }

    /** Atari 8 bits (D210): tamanhos aceitos no slot esquerdo, em KB (a tabela `romSizes` do núcleo). */
    val A8_SIZES = listOf(8, 16, 32, 40, 64, 128)

    /** KB que o `readROM` do 8 bits lê: o slot direito sempre 8 (o tamanho é ignorado); no esquerdo o tamanho informado. 0 se inválido. */
    fun a8Kb(slot: Int, kb: Int): Int = when (slot) { 1 -> 8; 0 -> if (kb in A8_SIZES) kb else 0; else -> 0 }

    /** Atari Jaguar, saves (D212): `mapper` 0 a 4 = EEPROM 93C46/56/66/76/86, 5 = flash do Memory Track (nomes próprios, iguais em todos os idiomas). */
    val JAGUAR_SAVES = listOf("EEPROM 93C46 (128 B)", "EEPROM 93C56 (256 B)", "EEPROM 93C66 (512 B)", "EEPROM 93C76 (1024 B)", "EEPROM 93C86 (2048 B)", "Memory Track (flash, 128 KB)")

    fun jaguarSaveBytes(mapper: Int): Int = if (mapper in 0..4) 128 shl mapper else if (mapper == 5) 0x20000 else 0

    fun kb(system: CartSystem, mapper: Int, kb: Int): Int = if (system == CartSystem.A5200) a5200Kb(mapper, kb) else a7800Kb(mapper, kb)
}
