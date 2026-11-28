// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** Base de jogos do MSX do projeto (recurso `oscr/json/msx.json`, do oscr-databases), na ordem da base. Igual a load_games de host/oscr_host/msxdb.py (D260). */
object MsxGames {
    val all: List<MsxGame> by lazy {
        val text = MsxGames::class.java.classLoader.getResourceAsStream("oscr/json/msx.json")?.use { it.readBytes().toString(Charsets.UTF_8) } ?: return@lazy emptyList()
        val d = try { DatabaseLoader.readJson(text) } catch (e: DatabaseError) { return@lazy emptyList() }
        val out = ArrayList<MsxGame>()
        for (r in ((d as? Map<*, *>)?.get("records") as? List<*>).orEmpty()) {
            if (r !is Map<*, *>) continue
            val m = (r["mapper"] as? Long)?.toInt() ?: continue
            val s = (r["size"] as? Long)?.toInt() ?: continue
            val ram = (r["ram"] as? Long)?.toInt() ?: 0
            if (m in 0..14 && s in MsxDb.ROM_KB.indices && ram in MsxDb.RAM_KB.indices) out += MsxGame(r["name"]?.toString() ?: "", m, s, ram)
        }
        out
    }
}
