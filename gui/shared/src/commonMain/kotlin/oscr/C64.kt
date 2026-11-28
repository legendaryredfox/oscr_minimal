// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Mappers do Commodore 64 (F-20, D257): os casos 0 a 21 do `readROM` do núcleo Commodore64.cpp do OSCR e os KB que ele lê em cada um.
 * As mesmas regras estão em firmware/oscr/include/dumper/C64Core.h (pc-tests/test_c64.cpp); C64Test.kt confere.
 * Os nomes são nomes próprios: iguais em todos os idiomas. `rom` = KB aceitos (nos de tamanho fixo, o único valor).
 */
object C64 {
    data class Mapper(val id: Int, val name: String, val rom: List<Int>)

    val MAPPERS = listOf(
        Mapper(0, "Normal / Ultimax", listOf(4, 8, 16)),
        Mapper(1, "Action Replay", listOf(32)),
        Mapper(2, "KCS Power Cartridge", listOf(16)),
        Mapper(3, "Final Cartridge III", listOf(64)),
        Mapper(4, "Simons Basic", listOf(16)),
        Mapper(5, "Ocean", listOf(32, 64, 128, 256, 512)),
        Mapper(6, "Expert Cartridge", listOf(8)),
        Mapper(7, "Fun Play, Power Play", listOf(128)),
        Mapper(8, "Super Games", listOf(64)),
        Mapper(9, "Atomic Power", listOf(32)),
        Mapper(10, "Epyx Fastload", listOf(8)),
        Mapper(11, "Westermann Learning", listOf(16)),
        Mapper(12, "Rex Utility", listOf(8)),
        Mapper(13, "Final Cartridge I", listOf(16)),
        Mapper(14, "Magic Formel", listOf(64)),
        Mapper(15, "C64 Game System, System 3", listOf(512)),
        Mapper(16, "WarpSpeed", listOf(16)),
        Mapper(17, "Dinamic", listOf(128)),
        Mapper(18, "Zaxxon, Super Zaxxon (SEGA)", listOf(20)),
        Mapper(19, "Magic Desk, Domark, HES Australia", listOf(32, 64, 128)),
        Mapper(20, "Super Snapshot 5", listOf(64)),
        Mapper(21, "Comal-80", listOf(64)),
    )

    fun mapper(id: Int): Mapper? = MAPPERS.firstOrNull { it.id == id }

    /** Tamanho fixo aceita também 0 ("o do mapper"), como o firmware. */
    fun valid(id: Int, kb: Int): Boolean {
        val m = mapper(id) ?: return false
        return kb in m.rom || (kb == 0 && m.rom.size == 1)
    }

    /** Texto do item da lista: id, nome e tamanhos (só números e nomes próprios, iguais em todos os idiomas). */
    fun label(m: Mapper): String = "${m.id} ${m.name} · ${m.rom.joinToString("/")} KB"
}
