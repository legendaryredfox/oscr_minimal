// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File
import java.io.IOException
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/** Comandos save-read e save-write. */
/** Tipo de save do N64 (campo mapper): --mapper vale sempre; senão o CRC1 do cabeçalho na base do projeto (D158). */
internal fun n64SaveType(c: Conn, a: Args): Int {
    val types = N64.SAVE_LABEL.filterKeys { it != 0 }.entries.joinToString(", ") { "${it.key} = ${it.value}" }
    val given = a.int("mapper")
    if (given != 0) {
        if (!N64.saveTypeValid(given)) throw CliError("usage", Msg.t("n64.save_type_bad", "types" to types), EXIT_USAGE)
        return given
    }
    val info = N64.info(c.client.detect(CartSystem.N64), N64Games.byCrc1)
    val g = info.game ?: throw CliError("usage", Msg.t("n64.need_save", "crc1" to (info.crc1Hex ?: "?"), "types" to types), EXIT_USAGE)
    if (g.saveType == 0) throw CliError("no_save", Msg.t("n64.no_save"), EXIT_ERROR)
    return g.saveType
}

internal fun cmdSaveRead(io: CliIo, aIn: Args): Int {
    val a0 = msxSaveGame(io, aIn)                                 // MSX: --game preenche --mapper e --ram (D260)
    val c = connect(io, a0)
    val a = if (a0.opts["system"] == "auto") resolveAuto(io, c, a0) else a0      // P5 (D160): só na leitura; gravar exige o sistema explícito
    val sys = system(a)
    val res = try {
        val mapper = if (sys == CartSystem.N64) n64SaveType(c, a) else a.int("mapper")
        val est = if (a.opts["progress"] == "none") 0L else c.client.estimateSize(sys, true, mapper, a.int("ram"), snesTypeCode(a))   // progresso: tamanho do DETECT (D199)
        c.client.readSave(sys, a.int("block"), mapper, a.int("ram"), progress(io, a, "save"), snesTypeCode(a), est)
    } finally { c.transport.close() }
    val acc = a.opts["accessory"]
    saveResult(io, a, res, if (acc != null) ".bin" else ".sav", if (acc != null) "save_snes_${acc.replace('-', '_')}" else "save_${sys.name.lowercase()}")
    return EXIT_OK
}

internal fun cmdSaveWrite(io: CliIo, aIn: Args): Int {
    val a = msxSaveGame(io, aIn)                                  // MSX: --game preenche --mapper e --ram (D260)
    val input = a.opts["input"] ?: throw CliError("usage", Msg.t("args.needs_input", "cmd" to "save-write"), EXIT_USAGE)
    val data = File(input).readBytes()
    val sys = system(a)
    if (a.opts["accessory"] != null) {
        snesTypeCode(a)                                          // valida o acessório antes de qualquer coisa
        val want = Proto.SNES_SAVE_ACCESSORIES.getValue(a.opts["accessory"]!!)
        if (data.size != want) throw CliError("bad_rom", Msg.t("gpc.size", "n" to data.size, "want" to want), EXIT_USAGE)
    }
    if ("yes" !in a.flags) {
        if (!io.interactive) throw CliError("refused", Msg.t("refused.save"), EXIT_REFUSED, Msg.t("refused.save.hint"))
        io.err(Msg.t("save.ask", "n" to data.size, "system" to sys.name.lowercase()))
        if (io.readLine()?.trim()?.lowercase() !in setOf("y", "yes", "s", "sim", "да", "д", "是", "是的")) { io.out(Msg.t("cancelled")); return EXIT_ERROR }
    }
    val stype = snesTypeCode(a)                                   // SNES: tipo forçado (F-2)
    val c = connect(io, a)
    val extra = linkedMapOf<String, Any?>()
    val crc: Int
    var v: VerifyResult? = null
    try {
        val mapper = if (sys == CartSystem.N64) n64SaveType(c, a) else a.int("mapper")
        if ("no-backup" !in a.flags) {
            val cur = c.client.readSave(sys, a.int("block"), mapper, a.int("ram"), progress(io, a, "backup"), stype)
            val dir = File((a.opts["backup-dir"] ?: "~/oscr_backups").let { if (it.startsWith("~")) io.home + it.substring(1) else it })
            dir.mkdirs()
            val f = File(dir, "${sys.name.lowercase()}_${LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))}.sav")
            f.writeBytes(cur.data)
            extra["backup"] = f.path
            if (!a.json) io.out(Msg.t("save.backup", "path" to f.path, "crc" to cur.crcHex))
        }
        val (wBlock, wTimeout) = Proto.saveWriteTiming(sys.id, mapper, a.int("block"))     // Leapster: EEPROM lenta (D278)
        crc = c.client.writeSave(sys, data, wBlock, mapper, a.int("ram"), progress(io, a, "write"), stype, wTimeout)
        if ("no-verify" !in a.flags) v = verifySaveWritten(c.client, sys, data, mapper, a.int("ram"), progress(io, a, "verify"), stype)     // o WRITE_SAVE não relê: o PC lê de volta e compara
    } finally { c.transport.close() }
    val hex = (crc.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')
    extra["bytes"] = data.size; extra["crc32"] = hex
    val lines = mutableListOf(Msg.t("save.written", "n" to data.size, "crc" to hex))
    if (v == null) { extra["verify"] = "skipped"; lines += Msg.t("verify.skipped_flag") }
    else {
        extra["verify"] = Json.obj("ok" to v.ok, "read_crc32" to hex8(v.readCrc), "expected_crc32" to hex8(v.expectedCrc), "first_diff" to v.firstDiff, "read_bytes" to v.readBytes)
        if (!v.ok) throw CliError("verify_failed", Msg.t("save.verify_failed", "first" to v.firstDiff, "read" to hex8(v.readCrc), "exp" to hex8(v.expectedCrc), "n" to v.readBytes, "total" to data.size),
            EXIT_ERROR, Msg.t("save.verify_failed.hint"), mapOf("written" to extra, "first_diff" to v.firstDiff))
        lines += Msg.t("verify.ok", "n" to v.readBytes, "crc" to hex8(v.readCrc))
    }
    emit(io, a, extra, lines)
    return EXIT_OK
}
