// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Mappers do MSX (F-20, D230): os ids do `readROM` do núcleo MSX.cpp do OSCR e a faixa de tamanhos de cada um (`msxmapsize[]` do OSCR legado).
 * As mesmas regras estão em firmware/oscr/include/dumper/MsxCore.h (pc-tests/test_msx.cpp); MsxTest.kt confere as duas.
 * Os nomes são nomes próprios: iguais em todos os idiomas. `rom` = KB de ROM aceitos; `ram` = KB de SRAM aceitos (vazio = sem save).
 */
object Msx {
    data class Mapper(val id: Int, val name: String, val rom: List<Int>, val ram: List<Int> = emptyList())

    val MAPPERS = listOf(
        Mapper(0, "No mapper", listOf(8, 16, 32, 64)),
        Mapper(1, "ASCII8", listOf(64, 128, 256, 512), listOf(2, 8)),
        Mapper(2, "ASCII16", listOf(64, 128, 256, 512, 1024), listOf(2, 8)),
        Mapper(3, "Cross Blaim", listOf(64)),
        Mapper(4, "Game Master 2", listOf(128), listOf(8)),
        Mapper(5, "HAL Note", listOf(1024), listOf(16)),
        Mapper(6, "Harry Fox", listOf(64)),
        Mapper(7, "Koei", listOf(256, 512, 1024), listOf(8, 32)),
        Mapper(8, "Konami (no SCC)", listOf(64, 128, 256, 512, 1024)),
        Mapper(9, "Konami SCC", listOf(128, 256, 512, 1024)),
        Mapper(10, "MSX-DOS2", listOf(64)),
        Mapper(11, "PAC / FM-PAC", listOf(64), listOf(8)),
        Mapper(12, "R-Type", listOf(384)),
        Mapper(13, "Super Lode Runner", listOf(128)),
        Mapper(14, "Hudson Soft Bee Pack", listOf(16, 32)),
    )

    fun mapper(id: Int): Mapper? = MAPPERS.firstOrNull { it.id == id }

    /** Texto do item da lista: id, nome e tamanhos (só números e siglas, iguais em todos os idiomas). */
    fun label(m: Mapper): String = "${m.id} ${m.name} · ROM ${m.rom.joinToString("/")} KB" + (if (m.ram.isNotEmpty()) " · SRAM ${m.ram.joinToString("/")} KB" else "")
}

/**
 * Busca do jogo do MSX (D260) na base do projeto (`database/oscr/json/msx.json`, sem CRC32), no lugar do "Select Cart" do OSCR: o nome dá o mapper
 * e os índices da ROM e da SRAM. Igual a host/oscr_host/msxdb.py; o carregamento do recurso fica em MsxGames.kt (jvmMain).
 */
data class MsxGame(val name: String, val mapper: Int, val sizeIndex: Int, val ramIndex: Int) {
    /** KB de ROM que o firmware pede: R-Type lê 384 (o índice da base é o de 512); PAC sem ROM fica com 0 (MsxCore.h, D230). */
    val romKb: Int get() = if (mapper == MsxDb.R_TYPE) 384 else MsxDb.ROM_KB[sizeIndex]
    /** KB de SRAM: Koei com o índice de 16 KB lê 32. */
    val ramKb: Int get() = MsxDb.RAM_KB[ramIndex].let { if (mapper == MsxDb.KOEI && it == 16) 32 else it }
}

object MsxDb {
    /** Tabelas `romSizes` e `ramSizes` do núcleo MSX.cpp (os campos `size` e `ram` da base são os índices). */
    val ROM_KB = listOf(0, 8, 16, 32, 64, 128, 256, 512, 1024)
    val RAM_KB = listOf(0, 2, 8, 16, 32)
    const val R_TYPE = 12
    const val KOEI = 7
    const val SOURCE = "msx.json"

    fun search(games: List<MsxGame>, query: String, limit: Int = 20): List<MsxGame> {
        val words = query.lowercase().split(Regex("\\s+")).filter { it.isNotEmpty() }
        if (words.isEmpty()) return emptyList()
        return games.filter { g -> words.all { it in g.name.lowercase() } }.take(limit)
    }

    /** O de nome igual, senão o único que combina: (jogo, vazio) ou (null, um candidato por combinação de mapper, ROM e SRAM). */
    fun pick(games: List<MsxGame>, query: String): Pair<MsxGame?, List<MsxGame>> {
        var found = search(games, query, Int.MAX_VALUE)
        val exact = found.filter { it.name.equals(query.trim(), true) }
        if (exact.isNotEmpty()) found = exact
        val uniq = LinkedHashMap<Triple<Int, Int, Int>, MsxGame>()
        for (g in found) uniq.getOrPut(Triple(g.mapper, g.romKb, g.ramKb)) { g }
        return if (uniq.size == 1) uniq.values.first() to emptyList() else null to uniq.values.toList()
    }
}
