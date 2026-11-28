// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Mappers do Mattel Intellivision (F-20, D265): os casos 0 a 9 do `readROM` do núcleo Intellivision.cpp do OSCR e os KB que ele lê em cada um.
 * As mesmas regras estão em firmware/oscr/include/dumper/IntvCore.h (pc-tests/test_intv.cpp); IntvTest.kt confere.
 * Os nomes são nomes próprios ou de jogos: iguais em todos os idiomas. `rom` = KB que o `readROM` lê com esse mapper.
 */
object Intv {
    data class Mapper(val id: Int, val name: String, val rom: List<Int>)

    val MAPPERS = listOf(
        Mapper(0, "Mattel", listOf(8, 12, 16, 24, 32)),
        Mapper(1, "Demo Cart, Championship Tennis, WSML Baseball", listOf(16, 24, 32, 48)),
        Mapper(2, "Mattel 48K", listOf(16, 24, 32, 48)),
        Mapper(3, "Tower of Doom", listOf(48)),
        Mapper(4, "USCF Chess", listOf(16)),
        Mapper(5, "Congo Bongo, Defender, Pac-Man, Dig Dug", listOf(24, 32)),
        Mapper(6, "Centipede", listOf(16)),
        Mapper(7, "Imagic", listOf(16)),
        Mapper(8, "MTE-201", listOf(16)),
        Mapper(9, "Triple Challenge", listOf(32)),
    )

    fun mapper(id: Int): Mapper? = MAPPERS.firstOrNull { it.id == id }

    fun valid(id: Int, kb: Int): Boolean = mapper(id)?.let { kb in it.rom } ?: false

    fun label(m: Mapper): String = "${m.id} ${m.name} · ${m.rom.joinToString("/")} KB"
}

/**
 * Busca do jogo do Intellivision (D265) na base do projeto (`database/oscr/json/int.json`: mapper e tamanho em KB), no lugar do "Select Cart" do OSCR.
 * Igual a host/oscr_host/intvdb.py; o carregamento do recurso fica em IntvGames.kt (jvmMain).
 */
data class IntvGame(val name: String, val crc32: Long?, val mapper: Int, val baseKb: Int) {
    /** KB que o firmware pede: o menor que o `readROM` lê com esse mapper e cobre o da base (ou o maior, se nenhum cobre). */
    val kb: Int get() = IntvDb.readKb(mapper, baseKb)
    /** A base diz um tamanho que o núcleo não lê como pedido: o arquivo sai diferente e o CRC32 não bate. */
    val rounded: Boolean get() = kb != baseKb
}

object IntvDb {
    const val SOURCE = "int.json"

    fun readKb(mapper: Int, baseKb: Int): Int {
        val rom = Intv.mapper(mapper)?.rom ?: return 0
        return rom.firstOrNull { it >= baseKb } ?: rom.last()
    }

    fun search(games: List<IntvGame>, query: String, limit: Int = 20): List<IntvGame> {
        val words = query.lowercase().split(Regex("\\s+")).filter { it.isNotEmpty() }
        if (words.isEmpty()) return emptyList()
        return games.filter { g -> words.all { it in g.name.lowercase() } }.take(limit)
    }

    /** O de nome igual, senão o único que combina: (jogo, vazio) ou (null, um candidato por combinação de mapper e tamanho). */
    fun pick(games: List<IntvGame>, query: String): Pair<IntvGame?, List<IntvGame>> {
        var found = search(games, query, Int.MAX_VALUE)
        val exact = found.filter { it.name.equals(query.trim(), true) }
        if (exact.isNotEmpty()) found = exact
        val uniq = LinkedHashMap<Pair<Int, Int>, IntvGame>()
        for (g in found) uniq.getOrPut(g.mapper to g.kb) { g }
        return if (uniq.size == 1) uniq.values.first() to emptyList() else null to uniq.values.toList()
    }
}
