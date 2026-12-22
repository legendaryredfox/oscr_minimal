// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File
import java.io.IOException
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/** Base de dados de jogos: carregar, buscar e transformar em JSON. */
internal val DbMatch.How.text get() = when (this) { DbMatch.How.CRC32 -> "crc32"; DbMatch.How.CRC32_NO_HEADER -> "crc32 without iNES header"; DbMatch.How.CRC32_PRG_CHR -> "crc32 of PRG and CHR" }

internal fun entryJson(e: DbEntry): MutableMap<String, Any?> {
    val d = LinkedHashMap(Json.obj("name" to e.name, "crc32" to hex8(e.crc), "size" to e.size, "source" to e.source, "kind" to e.kind))
    e.nesOptions()?.let { o -> d["mapper"] = o.mapper; d["submapper"] = e.submapper; d["prg_kb"] = o.prgKb; d["chr_kb"] = o.chrKb; d["ram_kb"] = o.ramKb; d["battery"] = e.battery }
    return d
}

internal fun matchJson(m: DbMatch): Map<String, Any?> = entryJson(m.entry).also { it["match"] = m.how.text; it["others"] = m.others }

internal fun loadDb(a: Args, required: Boolean): Database? {
    val paths = a.opts["db"]?.split("\n").orEmpty().ifEmpty { DatabaseLoader.pathsFromEnv() }
    val builtin = "no-builtin-db" !in a.flags && DatabaseLoader::class.java.classLoader.getResource("oscr/INDEX.txt") != null
    val user = UserDb.file()
    if (paths.isEmpty() && !builtin && !user.isFile) {
        if (required) throw CliError("no_database", Msg.t("db.none"), EXIT_USAGE)
        return null
    }
    try { return DatabaseLoader.loadAll(paths, builtin, user) }
    catch (e: DatabaseError) { throw CliError("database", e.message ?: "database error", EXIT_ERROR, Msg.t("db.load_hint")) }
}

internal fun gameOptions(db: Database, query: String): DbEntry {
    var found = db.searchNes(query, 200)
    val exact = found.filter { it.name.equals(query, true) }
    if (exact.isNotEmpty()) found = exact
    val uniq = LinkedHashMap<List<Int?>, DbEntry>()
    for (e in found) uniq[listOf(e.mapper, e.prgKb, e.chrKb, e.ramKb)] = e
    if (uniq.isEmpty()) throw CliError("game_not_found", Msg.t("game.not_found", "query" to query), EXIT_USAGE, Msg.t("game.not_found.hint"))
    if (uniq.size > 1) throw CliError("game_ambiguous", Msg.t("game.ambiguous", "n" to found.size, "query" to query), EXIT_USAGE,
        Msg.t("game.ambiguous.hint", "examples" to uniq.values.take(5).joinToString("; ") { Msg.t("game.example", "name" to it.name, "mapper" to it.mapper, "prg" to it.prgKb, "chr" to it.chrKb) }))
    return uniq.values.first()
}

/** Commodore 64 (D258): o jogo da base do projeto (c64.json) pelo nome, para preencher --mapper e --prg. Igual a c64_game de host/oscr_host/cli/common.py. */
internal fun c64Game(query: String): C64Game =
    pickGame(C64Db.pick(C64Games.all, query), query, "c64") { Msg.t("c64.game_example", "name" to it.name, "mapper" to it.mapper, "kb" to it.kb) }

/** MSX (D260): o jogo da base do projeto (msx.json) pelo nome, para preencher --mapper, --prg e --ram. Igual a msx_game de host/oscr_host/cli/common.py. */
internal fun msxGame(query: String): MsxGame =
    pickGame(MsxDb.pick(MsxGames.all, query), query, "msx") { Msg.t("msx.game_example", "name" to it.name, "mapper" to it.mapper, "rom" to it.romKb, "ram" to it.ramKb) }

/** MSX (D260): --game em save-read e save-write preenche --mapper e --ram que ficaram em 0. Só no MSX. */
internal fun msxSaveGame(io: CliIo, a: Args): Args {
    val q = a.opts["game"] ?: return a
    if (a.opts["system"] != "msx") throw CliError("usage", Msg.t("save.game_only_msx"), EXIT_USAGE)
    val g = msxGame(q)
    if (g.ramKb == 0) throw CliError("usage", Msg.t("msx.game_no_save", "name" to g.name), EXIT_USAGE)
    var r = a
    if (a.int("mapper") == 0) r = r.withOpt("mapper", g.mapper.toString())
    if (a.int("ram") == 0) r = r.withOpt("ram", g.ramKb.toString())
    if (!a.json) io.err(Msg.t("msx.game_base", "name" to g.name, "mapper" to g.mapper, "rom" to g.romKb, "ram" to g.ramKb, "source" to MsxDb.SOURCE))
    return r
}

/** Intellivision (D265): o jogo da base do projeto (int.json) pelo nome, para preencher --mapper e --prg. Igual a intv_game de host/oscr_host/cli/common.py. */
internal fun intvGame(query: String): IntvGame =
    pickGame(IntvDb.pick(IntvGames.all, query), query, "intv") { Msg.t("c64.game_example", "name" to it.name, "mapper" to it.mapper, "kb" to it.kb) }

/** Resultado de `pick` das bases do projeto (C64, MSX) -> o jogo, ou `game_not_found` / `game_ambiguous` (saída 64). */
private fun <T> pickGame(picked: Pair<T?, List<T>>, query: String, prefix: String, example: (T) -> String): T {
    val (g, cands) = picked
    if (g != null) return g
    if (cands.isEmpty()) throw CliError("game_not_found", Msg.t("$prefix.game_not_found", "query" to query), EXIT_USAGE, Msg.t("$prefix.game_not_found.hint"))
    throw CliError("game_ambiguous", Msg.t("game.ambiguous", "n" to cands.size, "query" to query), EXIT_USAGE,
        Msg.t("game.ambiguous.hint", "examples" to cands.take(5).joinToString("; ", transform = example)))
}
