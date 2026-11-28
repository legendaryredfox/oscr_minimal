// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** Base de jogos do Intellivision do projeto (recurso `oscr/json/int.json`, do oscr-databases), na ordem da base. Igual a load_games de host/oscr_host/intvdb.py (D265). */
object IntvGames {
    val all: List<IntvGame> by lazy {
        val text = IntvGames::class.java.classLoader.getResourceAsStream("oscr/json/int.json")?.use { it.readBytes().toString(Charsets.UTF_8) } ?: return@lazy emptyList()
        val d = try { DatabaseLoader.readJson(text) } catch (e: DatabaseError) { return@lazy emptyList() }
        val out = ArrayList<IntvGame>()
        for (r in ((d as? Map<*, *>)?.get("records") as? List<*>).orEmpty()) {
            if (r !is Map<*, *>) continue
            val m = (r["mapper"] as? Long)?.toInt() ?: continue
            val s = (r["size"] as? Long)?.toInt() ?: continue
            val crc = (r["crc32"] as? String)?.toLongOrNull(16) ?: 0L
            if (Intv.mapper(m) != null && s > 0) out += IntvGame(r["name"]?.toString() ?: "", crc.takeIf { it != 0L }, m, s)
        }
        out
    }
}
