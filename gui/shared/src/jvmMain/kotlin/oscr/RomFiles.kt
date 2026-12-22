// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.nio.file.Files

/** [code] é a chave da mensagem (`romfile.<code>` no catálogo das CLIs); [params], os campos dela. */
class FileError(val code: String, vararg val params: Pair<String, Any?>) : IllegalArgumentException(code)

/** [moves]: (de, para), a ROM é a primeira; vazio = já tem esse nome. [shared]: outra ROM usa o mesmo nome, e a capa e o save ficam onde estão. */
class RenamePlan(val moves: List<Pair<File, File>>, val shared: Boolean = false)

/**
 * Dados de uma ROM que ficam fora dela (F-22, D326): o nome do arquivo e a capa. Espelho de host/oscr_host/romfiles.py. A capa vem de um arquivo do
 * usuário ou do repositório público libretro-thumbnails (GitHub), que usa os nomes do No-Intro. A rede só é usada quando o usuário pede a capa, e o
 * pedido leva só o nome do jogo.
 */
object RomFiles {
    private val COVER_EXTS = listOf("png", "jpg", "jpeg")
    private val COMPANIONS = COVER_EXTS + listOf("sav", "srm", "rtc")            // acompanham a ROM quando ela muda de nome
    const val MAX_COVER = 10 * 1024 * 1024
    private const val COVER_BASE = "https://raw.githubusercontent.com/libretro-thumbnails/"

    /** Arquivo da base (sem extensão) ou extensão da ROM -> repositório de capas. */
    private val REPOS = mapOf(
        "snes" to "Nintendo_-_Super_Nintendo_Entertainment_System", "nes" to "Nintendo_-_Nintendo_Entertainment_System", "md" to "Sega_-_Mega_Drive_-_Genesis",
        "gb" to "Nintendo_-_Game_Boy", "gbc" to "Nintendo_-_Game_Boy_Color", "gba" to "Nintendo_-_Game_Boy_Advance", "n64" to "Nintendo_-_Nintendo_64",
        "sms" to "Sega_-_Master_System_-_Mark_III", "gg" to "Sega_-_Game_Gear", "sg1000" to "Sega_-_SG-1000", "32x" to "Sega_-_32X",
        "pce" to "NEC_-_PC_Engine_-_TurboGrafx_16", "vb" to "Nintendo_-_Virtual_Boy", "a26" to "Atari_-_2600", "a52" to "Atari_-_5200", "a78" to "Atari_-_7800",
        "j64" to "Atari_-_Jaguar", "lnx" to "Atari_-_Lynx", "col" to "Coleco_-_ColecoVision", "vec" to "GCE_-_Vectrex", "ws" to "Bandai_-_WonderSwan",
        "pkmn" to "Nintendo_-_Pokemon_Mini", "sv" to "Watara_-_Supervision", "int" to "Mattel_-_Intellivision", "msx" to "Microsoft_-_MSX",
        "ody2" to "Magnavox_-_Odyssey2", "chf" to "Fairchild_-_Channel_F", "c64" to "Commodore_-_64", "vic20" to "Commodore_-_VIC-20",
    )
    private val ALIASES = mapOf("sfc" to "snes", "smc" to "snes", "gen" to "md", "smd" to "md", "z64" to "n64", "v64" to "n64", "sg" to "sg1000", "min" to "pkmn", "wsc" to "ws")

    private fun stem(f: File) = f.nameWithoutExtension
    private fun ext(f: File) = f.extension.lowercase()
    private fun beside(f: File, name: String): File = f.parentFile?.let { File(it, name) } ?: File(name)

    // ---------------------------------------------------------------- nome

    /** Nome do jogo como nome de arquivo aceito em Linux, macOS e Windows. Levanta [FileError] se não sobra nada. */
    fun fileName(name: String): String {
        val n = name.map { if (it in "<>:\"/\\|?*" || it.code < 0x20 || it.code == 0x7F) '_' else it }.joinToString("").trim(' ').trimEnd(' ', '.')
        if (n.trim('_', '.', ' ').isEmpty()) throw FileError("bad_name", "name" to name)
        return if (Regex("con|prn|aux|nul|com[1-9]|lpt[1-9]", RegexOption.IGNORE_CASE).matches(n.substringBefore('.'))) "_$n" else n
    }

    /** Jogo da base pelo CRC32. Tenta também sem o cabeçalho de copiadora do SNES e o N64 na ordem de bytes do No-Intro (.z64). */
    fun findGame(db: Database?, data: ByteArray, extension: String): DbMatch? {
        if (db == null) return null
        val key = systemKey(data, extension)
        val sys = CartSystem.entries.firstOrNull { it.name.equals(key, true) } ?: CartSystem.MOCK
        db.identify(sys, data)?.let { return it }
        if (key == "snes" && data.size % 1024 == 512) return db.identify(sys, data.copyOfRange(512, data.size))
        if (key == "n64" && data.size % 4 == 0 && data.size >= 4) {
            val xor = when (data.u8(0)) { 0x37 -> 1; 0x40 -> 3; else -> return null }
            return db.identify(sys, ByteArray(data.size) { data[it xor xor] })
        }
        return null
    }

    private fun systemKey(data: ByteArray, extension: String): String { val e = extension.lowercase(); return RomHeader.detectSystem(data) ?: ALIASES[e] ?: e }

    private fun same(a: File, b: File) = Files.isSameFile(a.toPath(), b.toPath())

    /** O que muda de nome: a ROM e o que a acompanha (capa, save e o relatório da leitura). Nunca por cima de um arquivo que existe. */
    fun planRename(rom: File, name: String): RenamePlan {
        val dot = if (rom.extension.isEmpty()) "" else "." + rom.extension
        val stem = fileName(if (dot.isNotEmpty() && name.endsWith(dot, true)) name.dropLast(dot.length) else name)
        val target = beside(rom, stem + dot)
        if (target.name == rom.name) return RenamePlan(emptyList())
        val moves = arrayListOf(rom to target)
        val around = (rom.absoluteFile.parentFile.listFiles() ?: emptyArray()).filter { it.isFile && stem(it) == stem(rom) && it.name != rom.name }.sortedBy { it.name }.map { beside(rom, it.name) }
        val mine = around.filter { ext(it) in COMPANIONS }
        val shared = mine.isNotEmpty() && around.any { ext(it) !in COMPANIONS && ext(it) != "txt" }
        if (!shared) mine.mapTo(moves) { it to beside(it, stem + "." + it.extension) }
        val report = beside(rom, rom.name + ".txt")
        if (report.isFile) moves += report to beside(rom, target.name + ".txt")
        for ((src, dst) in moves) if (dst.exists() && !same(dst, src)) throw FileError("exists", "path" to dst.path)      // same: só maiúsculas mudaram, num sistema que não as diferencia
        return RenamePlan(moves, shared)
    }

    /** Executa o plano; se um passo falha, desfaz os anteriores. */
    fun rename(plan: RenamePlan) {
        val done = ArrayList<Pair<File, File>>()
        try { for (m in plan.moves) { Files.move(m.first.toPath(), m.second.toPath()); done += m } }
        catch (e: IOException) { done.asReversed().forEach { (src, dst) -> Files.move(dst.toPath(), src.toPath()) }; throw e }
    }

    // ---------------------------------------------------------------- capa

    /** Capas que a ROM já tem ao lado (a primeira é a que vale). */
    fun covers(rom: File): List<File> = COVER_EXTS.map { beside(rom, stem(rom) + "." + it) }.filter { it.isFile }

    private fun isPng(b: ByteArray) = b.size >= 8 && listOf(0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A).withIndex().all { (i, v) -> b.u8(i) == v }
    private fun imageExt(b: ByteArray) = when {
        isPng(b) -> "png"
        b.size >= 3 && b.u8(0) == 0xFF && b.u8(1) == 0xD8 && b.u8(2) == 0xFF -> "jpg"
        else -> throw FileError("bad_image")
    }

    /** Grava a imagem ao lado da ROM, com o nome dela. Troca a capa que houver: quem chama confirma antes. */
    fun saveCover(rom: File, image: ByteArray): File {
        val out = beside(rom, stem(rom) + "." + imageExt(image)); out.writeBytes(image)
        covers(rom).filter { !same(it, out) }.forEach { Files.delete(it.toPath()) }
        return out
    }

    private val REV = Regex(""" \((?:Rev [^)]*|v[0-9][^)]*)\)""")
    private val LANGS = Regex(""" \([A-Z][a-z](?:-[A-Za-z]+)?(?:,[A-Z][a-z](?:-[A-Za-z]+)?)*\)""")

    /** Nomes a tentar, do exato ao mais geral: sem a revisão, sem os idiomas e só com a região. O libretro troca caracteres como & * : ? por _. */
    fun coverNames(name: String): List<String> {
        val noRev = REV.replace(name, ""); val noLang = LANGS.replace(noRev, "")
        val region = Regex("""^.*? \([^)]*\)""").find(noLang)?.value
        return listOfNotNull(name, noRev, noLang, region).map { n -> n.map { if (it in "&*/:`<>?\\|\"") '_' else it }.joinToString("") }.distinct()
    }

    /** Repositórios de capas do sistema: pelo arquivo da base onde o jogo está ([source]), senão pelo conteúdo ou pela extensão. */
    fun coverRepos(data: ByteArray, extension: String, source: String = ""): List<String> {
        var key = source.substringBeforeLast('.').lowercase().let { ALIASES[it] ?: it }
        if (key !in REPOS) key = systemKey(data, extension)
        if (key == "gb" || key == "gbc") {
            val color = data.size > 0x143 && data.u8(0x143) and 0x80 != 0
            return (if (color) listOf("gbc", "gb") else listOf("gb", "gbc")).map { REPOS.getValue(it) }
        }
        return listOfNotNull(REPOS[key])
    }

    fun coverUrl(repo: String, name: String): String = buildString {
        append(COVER_BASE).append(repo).append("/master/Named_Boxarts/")
        for (b in name.encodeToByteArray()) { val c = b.toInt().toChar(); if (c in 'A'..'Z' || c in 'a'..'z' || c in '0'..'9' || c in "_.-~") append(c) else append('%').append((b.toInt() and 0xFF).toString(16).uppercase().padStart(2, '0')) }
        append(".png")
    }

    /** Conteúdo da URL, ou null se não existe (404). Outros erros sobem como [IOException]. */
    fun httpGet(url: String): ByteArray? {
        val c = URI(url).toURL().openConnection() as HttpURLConnection
        c.connectTimeout = 20_000; c.readTimeout = 20_000; c.setRequestProperty("User-Agent", "Mozilla/5.0")
        try {
            if (c.responseCode == 404) return null
            if (c.responseCode != 200) throw IOException("HTTP ${c.responseCode}")
            val data = c.inputStream.use { it.readNBytes(MAX_COVER + 1) }
            if (data.size > MAX_COVER) throw IOException("$url: > $MAX_COVER bytes")
            return data
        } finally { c.disconnect() }
    }

    /** (URL, imagem PNG) da primeira capa achada, ou null. */
    fun findCover(repos: List<String>, name: String, get: (String) -> ByteArray?): Pair<String, ByteArray>? {
        for (n in coverNames(name)) for (repo in repos) {
            var url = coverUrl(repo, n); var image = get(url) ?: continue
            if (image.size < 512 && image.decodeToString().endsWith(".png")) {          // no repositório, um nome repetido é um atalho: um texto com o nome do outro
                url = coverUrl(repo, image.decodeToString().substringAfterLast('/').dropLast(4)); image = get(url) ?: continue
            }
            if (isPng(image)) return url to image
        }
        return null
    }
}
