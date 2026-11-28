// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/**
 * Comando gbmem-erase (D250): o "Erase Flash" do menu GB Memory Module do OSCR. O firmware apaga e confere o branco; antes, o PC guarda a ROM em
 * --backup-dir (a não ser com --no-backup). Igual a cmd_gbmem_erase em cmd_gbmem.py.
 */
internal fun cmdGbMemErase(io: CliIo, a: Args): Int {
    if ("yes" !in a.flags) {
        if (!io.interactive) throw CliError("refused", Msg.t("refused.gbmem_erase"), EXIT_REFUSED, Msg.t("refused.repeat"))
        io.err(Msg.t("gbmem.erase_ask"))
        if (io.readLine()?.trim()?.lowercase() !in setOf("y", "yes", "s", "sim", "да", "д", "是", "是的")) { io.out(Msg.t("cancelled")); return EXIT_ERROR }
    }
    val c = connect(io, a.withOpt("system", "gbmem"))
    val timeout = ((a.opts["begin-timeout"]?.toDoubleOrNull() ?: 150.0) * 1000).toLong()
    var backup: File? = null
    try {
        if ("no-backup" !in a.flags) {
            val saved = c.client.dumpRom(CartSystem.GBMEM, a.int("block"), GbMem.MAPPER_ROM, 0, 0, progress(io, a, "backup"), 0)
            val dir = File((a.opts["backup-dir"] ?: "~/oscr_backups").let { if (it.startsWith("~")) io.home + it.substring(1) else it })
            dir.mkdirs()
            backup = File(dir, "gbmem_${LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))}.gb").also { it.writeBytes(saved.data) }
            if (!a.json) io.out(Msg.t("save.backup", "path" to backup.path, "crc" to saved.crcHex))
        }
        c.client.erase(CartSystem.GBMEM, GbMem.MAPPER_ROM, 0, 0, timeout)
    } finally { c.transport.close() }
    emit(io, a, linkedMapOf("erased" to true, "blank" to true, "backup" to backup?.path), listOf(Msg.t("gbmem.erased")))
    return EXIT_OK
}
