// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*

/** Interpretação dos argumentos da linha de comando. */
internal class Args(val cmd: String?, val opts: Map<String, String>, val flags: Set<String>, val positional: List<String> = emptyList()) {
    val json get() = "json" in flags
    fun withOpt(name: String, value: String) = Args(cmd, opts + (name to value), flags, positional)
    fun int(name: String): Int {
        val v = opts[name] ?: return 0
        val n = (if (v.startsWith("0x", true)) v.substring(2).toIntOrNull(16) else v.toIntOrNull())?.takeIf { it >= 0 } ?: throw CliError("usage", Msg.t("args.nonneg", "name" to name, "value" to v), EXIT_USAGE)
        if (name == "block" && n != 0 && n !in Proto.MIN_BLOCK..Proto.MAX_BLOCK)
            throw CliError("usage", Msg.t("args.block_min", "min" to Proto.MIN_BLOCK, "max" to Proto.MAX_BLOCK, "value" to n), EXIT_USAGE)
        return n
    }
}

internal val VALUED = mapOf("p" to "port", "b" to "baud", "s" to "system", "o" to "output", "i" to "input")
internal val LONG_VALUED = setOf("type", "accessory", "op", "field", "name", "image", "set", "day", "fill", "palette", "scale", "port", "baud", "system", "output", "input", "progress", "lang", "block", "mapper", "prg", "chr", "ram", "backup-dir", "db", "game", "limit", "chip", "begin-timeout", "capacity", "layout", "flash-type", "flash-mb", "sector-kb", "buffer", "block369", "fill-kb", "bus", "flash-kb", "color", "voltage", "hex", "env", "avrdude", "wait", "board", "firmware-dir", "factor", "measured", "target", "test")
internal val FLAGS = setOf("simulate", "no-builtin-db", "json", "yes", "no-backup", "no-verify", "flash-id", "raw", "twice", "split", "help", "version", "dry-run", "allow-5v", "ignore-cart-limit", "sound", "all", "auto-flash", "now", "halt", "run", "clear-carry", "download")
internal val COMMANDS = setOf("ports", "ram-test", "gbmem-erase", "voltage", "selftest", "clock-cal", "gb-rtc", "boards", "board", "firmware-flash", "systems", "errors", "info", "detect", "dump", "save-read", "save-write", "identify", "search", "rom-write", "flash-id", "flash-read", "flash-blank", "flash-erase", "flash-write", "gbcamera", "save-convert", "rom-header", "rom-rename", "rom-cover", "db-add", "db-remove")
internal val OPTIONS = mapOf("snes" to listOf("prg"), "nes" to listOf("mapper", "prg", "chr", "ram"), "famicom" to listOf("mapper", "prg", "chr", "ram"),
    "md" to listOf("mapper", "prg"), "gba" to listOf("mapper"), "gb" to listOf("mapper"), "sms" to listOf("mapper", "prg"), "gg" to listOf("mapper", "prg"), "sg1000" to listOf("prg"), "n64" to listOf("mapper", "prg"), "coleco" to listOf("prg"), "ngp" to listOf("prg"), "vectrex" to listOf("prg"), "a2600" to listOf("mapper"), "a5200" to listOf("mapper", "prg"), "a7800" to listOf("mapper", "prg"), "a8bit" to listOf("mapper", "prg"), "lynx" to emptyList(), "jaguar" to listOf("mapper", "prg"), "arcadia" to listOf("prg"), "rca2" to listOf("prg"), "pyuuta" to listOf("prg"), "supervision" to listOf("prg"), "pv1000" to listOf("prg"), "astrocade" to listOf("prg"), "channelf" to listOf("mapper", "prg"), "odyssey2" to listOf("mapper", "prg"), "pokemini" to emptyList(), "vsmile" to listOf("prg"), "msx" to listOf("mapper", "prg", "ram"), "trs80" to listOf("prg"), "vic20" to listOf("mapper", "prg", "chr"), "c64" to listOf("mapper", "prg"), "jammer" to listOf("prg"), "vb" to listOf("prg", "ram"), "pce" to listOf("mapper", "prg", "ram"), "ws" to listOf("prg"), "pcw" to emptyList(), "jammerpro" to emptyList(), "ti99" to listOf("mapper", "prg"), "loopy" to listOf("prg"), "supercan" to listOf("mapper", "prg"), "leapster" to listOf("mapper", "prg"), "cps3" to listOf("mapper"), "intellivision" to listOf("mapper", "prg"), "gbsmart" to listOf("mapper"), "gbmem" to listOf("mapper"), "flash" to listOf("bus", "flash-kb", "flash-type", "sector-kb", "buffer"), "mock" to emptyList())

internal fun parseArgs(argv: List<String>): Args {
    var cmd: String? = null
    val opts = linkedMapOf<String, String>(); val flags = linkedSetOf<String>(); val positional = ArrayList<String>()
    var i = 0
    while (i < argv.size) {
        val a = argv[i++]
        when {
            a == "-h" -> flags += "help"
            a.startsWith("--") -> {
                val body = a.substring(2); val eq = body.indexOf('=')
                val name = if (eq >= 0) body.substring(0, eq) else body
                when {
                    name in FLAGS -> { if (eq >= 0) throw CliError("usage", Msg.t("args.no_value", "name" to name), EXIT_USAGE); flags += name }
                    name in LONG_VALUED -> {
                        val v = if (eq >= 0) body.substring(eq + 1) else argv.getOrNull(i++) ?: throw CliError("usage", Msg.t("args.needs_value", "name" to name), EXIT_USAGE)
                        opts[name] = if ((name == "db" || name == "field") && name in opts) opts[name] + "\n" + v else v      // --db e --field podem repetir
                    }
                    else -> throw CliError("usage", Msg.t("args.unknown_opt", "opt" to "--$name"), EXIT_USAGE)
                }
            }
            a.length == 2 && a[0] == '-' && a[1].toString() in VALUED ->
                opts[VALUED.getValue(a[1].toString())] = argv.getOrNull(i++) ?: throw CliError("usage", Msg.t("args.short_needs_value", "opt" to a), EXIT_USAGE)
            a.startsWith("-") && a.length > 1 -> throw CliError("usage", Msg.t("args.unknown_opt", "opt" to a), EXIT_USAGE)
            cmd == null -> cmd = a
            cmd == "identify" || cmd == "search" || cmd == "voltage" -> positional += a
            else -> throw CliError("usage", Msg.t("args.unexpected", "arg" to a), EXIT_USAGE)
        }
    }
    return Args(cmd, opts, flags, positional)
}
