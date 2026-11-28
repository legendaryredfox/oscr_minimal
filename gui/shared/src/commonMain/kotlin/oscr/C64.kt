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

/**
 * Busca do jogo do Commodore 64 (D258) na base do projeto (`database/oscr/json/c64.json`), no lugar do "Select Cart" do OSCR: o nome dá o mapper
 * e o índice do tamanho. Igual a host/oscr_host/c64db.py; o carregamento do recurso fica em C64Games.kt (jvmMain).
 */
data class C64Game(val name: String, val crc32: Long?, val mapper: Int, val sizeIndex: Int) {
    /** KB que o firmware pede: o índice 2 (12 KB) no mapper 0 vira 16, o que o `readROM` lê com esse índice (D257). */
    val kb: Int get() = C64Db.romKb(mapper, sizeIndex)
    /** A base diz um tamanho que o núcleo não lê como pedido: o arquivo sai maior e o CRC32 não bate. */
    val rounded: Boolean get() = kb != C64Db.SIZES_KB[sizeIndex]
}

object C64Db {
    /** Tabela `romSizes` do núcleo Commodore64.cpp (o campo `size` da base é o índice). */
    val SIZES_KB = listOf(4, 8, 12, 16, 20, 32, 64, 128, 256, 512)
    const val SOURCE = "c64.json"

    fun romKb(mapper: Int, sizeIndex: Int): Int = SIZES_KB[sizeIndex].let { if (mapper == 0 && it == 12) 16 else it }

    /** Jogos cujo nome contém todas as palavras de `query` (sem diferenciar maiúsculas). */
    fun search(games: List<C64Game>, query: String, limit: Int = 20): List<C64Game> {
        val words = query.lowercase().split(Regex("\\s+")).filter { it.isNotEmpty() }
        if (words.isEmpty()) return emptyList()
        return games.filter { g -> words.all { it in g.name.lowercase() } }.take(limit)
    }

    /** O de nome igual, senão o único que combina: (jogo, vazio) ou (null, um candidato por combinação de mapper e tamanho). */
    fun pick(games: List<C64Game>, query: String): Pair<C64Game?, List<C64Game>> {
        var found = search(games, query, Int.MAX_VALUE)
        val exact = found.filter { it.name.equals(query.trim(), true) }
        if (exact.isNotEmpty()) found = exact
        val uniq = LinkedHashMap<Pair<Int, Int>, C64Game>()
        for (g in found) uniq.getOrPut(g.mapper to g.kb) { g }
        return if (uniq.size == 1) uniq.values.first() to emptyList() else null to uniq.values.toList()
    }
}
