// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File

private val BAD_FILE = setOf("no_header", "checksum_size", "nes_size")         // o problema está no arquivo, não no pedido

/** Comando rom-header: mostra e edita o cabeçalho de um arquivo de ROM (F-22, D325). Não abre o dispositivo. */
internal fun cmdRomHeader(io: CliIo, a: Args): Int {
    val input = a.opts["input"] ?: throw CliError("usage", Msg.t("args.needs_input", "cmd" to "rom-header"), EXIT_USAGE)
    val src = File(input); val data = src.readBytes()
    val changes = LinkedHashMap<String, String>()
    for (item in a.opts["field"]?.split("\n") ?: emptyList()) {
        val eq = item.indexOf('=')
        if (eq < 0 || item.substring(0, eq).isBlank()) throw CliError("usage", Msg.t("romhdr.syntax", "arg" to item), EXIT_USAGE, extra = mapOf("reason" to "syntax"))
        changes[item.substring(0, eq).trim().lowercase()] = item.substring(eq + 1)
    }
    val edit = changes.isNotEmpty() || "output" in a.opts                      // só -o: refaz os checksums
    val system: String; val before: List<HeaderField>; val result: ByteArray; val fields: List<HeaderField>; val sums: List<HeaderSum>
    try {
        val r = RomHeader.read(data, a.opts["system"]); system = r.first; before = r.second
        result = if (edit) RomHeader.write(data, changes, system) else data
        fields = RomHeader.read(result, system).second; sums = RomHeader.checksums(result, system)
    } catch (e: HeaderError) {
        val bad = e.code in BAD_FILE
        throw CliError(if (bad) "bad_header" else "usage", describeHeaderError(Msg.lang, e), if (bad) EXIT_ERROR else EXIT_USAGE, extra = mapOf("reason" to e.code))
    }
    val obj = linkedMapOf<String, Any?>("input" to src.path, "system" to system, "fields" to fields.associate { it.key to it.value },
        "checksums" to sums.map { linkedMapOf("name" to it.key, "stored" to it.hex(it.stored), "computed" to it.computed?.let { c -> it.hex(c) }, "ok" to it.ok) })
    val lines = mutableListOf("${src.path}  [$system]")
    fields.mapTo(lines) { "  ${it.key.padEnd(15)} ${it.value}  (${Msg.t("romhdr.f." + it.key)})" }
    sums.mapTo(lines) { "  " + describeHeaderSum(Msg.lang, it) }
    if (edit) {
        val out = File(a.opts["output"] ?: ((src.parentFile?.path?.let { "$it/" } ?: "") + src.nameWithoutExtension + "_header" + (if (src.extension.isEmpty()) "" else "." + src.extension)))
        if (out.exists() && out.canonicalFile == src.canonicalFile) throw CliError("usage", Msg.t("romhdr.same_file"), EXIT_USAGE, extra = mapOf("reason" to "same_file"))
        val old = before.associate { it.key to it.value }
        out.writeBytes(result)
        val crc = crc32(result).toUInt().toString(16).uppercase().padStart(8, '0')
        obj += linkedMapOf("output" to out.path, "bytes" to result.size, "crc32" to crc, "changed" to fields.filter { old[it.key] != it.value }.map { it.key })
        lines += Msg.t("romhdr.done", "out" to out.path, "n" to result.size, "crc" to crc); lines += Msg.t("romhdr.crc_note")
    }
    emit(io, a, obj, lines)
    return EXIT_OK
}

/** Textos do rom-header, usados também pela GUI. [label]: o nome do campo como a GUI o mostra ("título") no lugar da chave ("title"). */
fun describeHeaderError(lang: Lang, e: HeaderError, label: Boolean = false): String =
    Msg.tIn(lang, "romhdr." + e.code, *e.params.map { (k, v) -> k to (if (label && k == "field") Msg.tIn(lang, "romhdr.f.$v") else v) }.toTypedArray())
fun describeHeaderSum(lang: Lang, c: HeaderSum): String {
    val name = Msg.tIn(lang, "romhdr.sum." + c.key)
    return if (c.ok) Msg.tIn(lang, "romhdr.sum_ok", "name" to name, "value" to c.hex(c.stored)) else Msg.tIn(lang, "romhdr.sum_bad", "name" to name, "stored" to c.hex(c.stored), "computed" to c.hex(c.computed))
}
