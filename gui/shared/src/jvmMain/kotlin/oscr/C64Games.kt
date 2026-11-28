// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** Base de jogos do Commodore 64 do projeto (recurso `oscr/json/c64.json`, do oscr-databases), na ordem da base. Igual a load_games de host/oscr_host/c64db.py (D258). */
object C64Games {
    val all: List<C64Game> by lazy {
        val text = C64Games::class.java.classLoader.getResourceAsStream("oscr/json/c64.json")?.use { it.readBytes().toString(Charsets.UTF_8) } ?: return@lazy emptyList()
        val d = try { DatabaseLoader.readJson(text) } catch (e: DatabaseError) { return@lazy emptyList() }
        val out = ArrayList<C64Game>()
        for (r in ((d as? Map<*, *>)?.get("records") as? List<*>).orEmpty()) {
            if (r !is Map<*, *>) continue
            val m = (r["mapper"] as? Long)?.toInt() ?: continue
            val s = (r["size"] as? Long)?.toInt() ?: continue
            val crc = (r["crc32"] as? String)?.toLongOrNull(16) ?: 0L
            if (m in 0..21 && s in C64Db.SIZES_KB.indices) out += C64Game(r["name"]?.toString() ?: "", crc.takeIf { it != 0L }, m, s)
        }
        out
    }

    fun byCrc(crc: Int): C64Game? = all.firstOrNull { it.crc32 == (crc.toLong() and 0xFFFFFFFFL) }
}
