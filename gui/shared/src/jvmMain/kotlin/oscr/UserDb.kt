// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption

/**
 * Base de dados do usuário (F-22, D326): os jogos que ele mesmo acrescenta, como uma ROM editada, que o No-Intro não tem. Espelho de
 * host/oscr_host/userdb.py: o mesmo arquivo (Logiqx, .dat), com os mesmos bytes. É carregado antes da base do projeto: o nome que o usuário deu vence.
 */
object UserDb {
    const val FILE_NAME = "my-games.dat"

    /** OSCR_USER_DB (nos testes, a propriedade `oscr.user.db`), ou a pasta de dados do usuário no sistema. */
    fun file(): File {
        (System.getProperty("oscr.user.db") ?: System.getenv("OSCR_USER_DB"))?.takeIf { it.isNotEmpty() }?.let { return File(if (it == "~" || it.startsWith("~/")) System.getProperty("user.home") + it.substring(1) else it) }
        val home = File(System.getProperty("user.home") ?: "."); val os = System.getProperty("os.name").orEmpty().lowercase()
        fun env(k: String) = System.getenv(k)?.takeIf { it.isNotEmpty() }?.let { File(it) }
        val base = when {
            os.startsWith("windows") -> env("APPDATA") ?: File(home, "AppData/Roaming")
            os.startsWith("mac") -> File(home, "Library/Application Support")
            else -> env("XDG_DATA_HOME") ?: File(home, ".local/share")
        }
        return File(File(base, "oscr_minimal"), FILE_NAME)
    }

    /** Levanta [DatabaseError] se o arquivo existe e não é XML válido: assim ele nunca é regravado por cima. */
    fun entries(f: File): List<DbEntry> = if (f.exists()) DatabaseLoader.parseFile(f) else emptyList()

    private fun esc(s: String) = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;")

    fun render(items: List<DbEntry>): String = buildString {
        append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<datafile>\n\t<header><name>oscr_minimal</name></header>\n")
        for (e in items) append("\t<game name=\"${esc(e.name)}\"><rom name=\"${esc(e.name)}\" size=\"${e.size}\" crc=\"${oscr.cli.hex8(e.crc)}\"/></game>\n")
        append("</datafile>\n")
    }

    private fun save(f: File, items: List<DbEntry>) {
        f.absoluteFile.parentFile.mkdirs()
        val tmp = File(f.path + ".tmp"); tmp.writeText(render(items))
        Files.move(tmp.toPath(), f.toPath(), StandardCopyOption.REPLACE_EXISTING)       // troca de uma vez: uma queda no meio não estraga a base
    }

    /** Acrescenta a ROM, ou troca o nome da que tem o mesmo CRC32. true se trocou. */
    fun add(f: File, name: String, data: ByteArray): Boolean {
        val items = entries(f); val crc = crc32(data); val kept = items.filter { it.crc != crc }
        save(f, kept + DbEntry(name, crc, data.size.toLong()))
        return kept.size != items.size
    }

    /** Tira a ROM da base do usuário. Devolve o nome que ela tinha, ou null se não estava. */
    fun remove(f: File, crc: Int): String? {
        val items = entries(f); val gone = items.firstOrNull { it.crc == crc } ?: return null
        save(f, items.filter { it.crc != crc })
        return gone.name
    }
}
