// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File
import java.io.IOException

/** Comandos rom-rename, rom-cover, db-add e db-remove (F-22, D326): nome do arquivo, capa e base do usuário. Não abrem o dispositivo. */

/** Texto do erro de nome ou de capa, usado também pela GUI. */
fun describeFileError(lang: Lang, e: FileError): String = Msg.tIn(lang, "romfile." + e.code, *e.params)

private fun fileError(e: FileError) = CliError(e.code, describeFileError(Msg.lang, e), if (e.code == "bad_name") EXIT_USAGE else EXIT_ERROR)

private fun input(a: Args): File = File(a.opts["input"] ?: throw CliError("usage", Msg.t("args.needs_input", "cmd" to a.cmd), EXIT_USAGE))

/** (nome do jogo, arquivo da base; "" se o nome veio de --name). */
private fun gameName(a: Args, rom: File, data: ByteArray): Pair<String, String> {
    a.opts["name"]?.let { return it to "" }
    val m = RomFiles.findGame(loadDb(a, required = true), data, rom.extension)
        ?: throw CliError("game_not_found", Msg.t("romfile.not_in_db", "crc" to hex8(crc32(data))), EXIT_ERROR, Msg.t("romfile.not_in_db.hint"))
    return m.entry.name to m.entry.source
}

internal fun cmdRomRename(io: CliIo, a: Args): Int {
    val rom = input(a); val (name, source) = gameName(a, rom, rom.readBytes()); val dry = "dry-run" in a.flags
    val plan = try { RomFiles.planRename(rom, name) } catch (e: FileError) { throw fileError(e) }
    if (!dry) RomFiles.rename(plan)
    val lines = plan.moves.map { (x, y) -> Msg.t(if (dry) "romfile.would_rename" else "romfile.renamed", "old" to x.name, "new" to y.name) }.ifEmpty { listOf(Msg.t("romfile.same_name", "name" to rom.name)) }
    emit(io, a, Json.obj("input" to rom.path, "output" to (plan.moves.firstOrNull()?.second ?: rom).path, "name" to name, "source" to source.ifEmpty { null }, "dry_run" to dry, "shared_name" to plan.shared,
        "renamed" to plan.moves.map { (x, y) -> Json.obj("from" to x.path, "to" to y.path) }), if (plan.shared) lines + Msg.t("romfile.shared") else lines)
    return EXIT_OK
}

internal fun cmdRomCover(io: CliIo, a: Args): Int {
    val rom = input(a); val data = rom.readBytes(); val now = RomFiles.covers(rom)
    val download = "download" in a.flags; val given = a.opts["image"]
    if (!download && given == null) {
        emit(io, a, Json.obj("input" to rom.path, "cover" to now.firstOrNull()?.path), listOf(now.firstOrNull()?.let { Msg.t("romfile.cover_is", "path" to it.path) } ?: Msg.t("romfile.no_cover")))
        return EXIT_OK
    }
    if (download && given != null) throw CliError("usage", Msg.t("romfile.cover_one"), EXIT_USAGE)
    if (now.isNotEmpty() && "yes" !in a.flags) throw CliError("refused", Msg.t("romfile.has_cover", "path" to now[0].path), EXIT_REFUSED, Msg.t("romfile.has_cover.hint"))
    var url: String? = null; var name: String? = null; val image: ByteArray
    if (given != null) image = File(given).readBytes()
    else {
        val (n, source) = gameName(a, rom, data); name = n
        val repos = RomFiles.coverRepos(data, rom.extension, source).ifEmpty { throw CliError("cover_not_found", Msg.t("romfile.cover_system"), EXIT_ERROR) }
        val found = try { RomFiles.findCover(repos, n, io.fetch) } catch (e: IOException) { throw CliError("network", Msg.t("romfile.network", "error" to e), EXIT_ERROR) }
            ?: throw CliError("cover_not_found", Msg.t("romfile.cover_not_found", "name" to n), EXIT_ERROR, Msg.t("romfile.cover_not_found.hint"))
        url = found.first; image = found.second
    }
    val out = try { RomFiles.saveCover(rom, image) } catch (e: FileError) { throw fileError(e) }
    emit(io, a, Json.obj("input" to rom.path, "cover" to out.path, "bytes" to image.size, "name" to name, "url" to url, "replaced" to now.isNotEmpty()), listOfNotNull(Msg.t("romfile.cover_saved", "path" to out.path), url))
    return EXIT_OK
}

private fun <T> userDb(action: () -> T): T = try { action() } catch (e: DatabaseError) { throw CliError("database", e.message ?: "database error", EXIT_ERROR) }

internal fun cmdDbAdd(io: CliIo, a: Args): Int {
    val data = input(a).readBytes(); val f = UserDb.file()
    val name = a.opts["name"]?.trim() ?: throw CliError("usage", Msg.t("args.needs_value", "name" to "name"), EXIT_USAGE)
    if (name.isEmpty() || name.any { it.code < 0x20 || it.code == 0x7F }) throw CliError("bad_name", Msg.t("romfile.bad_name", "name" to a.opts["name"]), EXIT_USAGE)
    val replaced = userDb { UserDb.add(f, name, data) }; val crc = hex8(crc32(data))
    emit(io, a, Json.obj("database" to f.path, "name" to name, "crc32" to crc, "size" to data.size, "replaced" to replaced), listOf(Msg.t("userdb.added", "name" to name, "crc" to crc, "path" to f.path)))
    return EXIT_OK
}

internal fun cmdDbRemove(io: CliIo, a: Args): Int {
    val crc = crc32(input(a).readBytes()); val f = UserDb.file()
    val name = userDb { UserDb.remove(f, crc) } ?: throw CliError("game_not_found", Msg.t("userdb.not_there", "crc" to hex8(crc), "path" to f.path), EXIT_ERROR)
    emit(io, a, Json.obj("database" to f.path, "name" to name, "crc32" to hex8(crc)), listOf(Msg.t("userdb.removed", "name" to name, "crc" to hex8(crc), "path" to f.path)))
    return EXIT_OK
}
