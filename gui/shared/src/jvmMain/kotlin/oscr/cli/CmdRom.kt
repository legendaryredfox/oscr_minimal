// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*
import java.io.File
import java.io.IOException
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

/** Sem --chip no SNES (D317): mede a fiação do cartucho; com a flash vazia, usa o mapeamento do arquivo. Só lê. */
private fun autoSnesChip(io: CliIo, a: Args, rom: ByteArray): FlashChip {
    val c = connect(io, a)
    val cart = try { SnesWiring.probe(c.client, progress(io, a, "detect")) } finally { c.transport.close() }
    val wanted = SnesWiring.ofFile(rom)
    val found = if (cart == SnesWiring.BLANK) wanted else cart
    val chip = found?.chip ?: throw CliError("no_wiring", Msg.t("rom.snes_auto_failed"), EXIT_ERROR)
    if (!a.json) io.err(Msg.t(if (cart == SnesWiring.BLANK) "rom.snes_auto_file" else "rom.snes_auto_cart", "chip" to chip.label))
    if (wanted != null && wanted != found) io.err(Msg.t("rom.snes_mismatch", "file" to wanted.name.lowercase(), "cart" to found.name.lowercase()))
    return chip
}

/** Sem --chip no Game Boy (D318): o firmware sonda a flash (só identificação); com ela vazia, o MBC vem do arquivo. */
private fun autoGbChip(io: CliIo, a: Args, rom: ByteArray): FlashChip {
    val c = connect(io, a)
    val r = try { GbVariant.probe(c.client, rom) } finally { c.transport.close() }
    val chips = FlashChip.forSystem(CartSystem.GB).joinToString(", ") { it.key }
    if (r.oldFirmware) throw CliError("unsupported_firmware", Msg.t("rom.gb_auto_old_fw", "chips" to chips), EXIT_ERROR, Msg.t("fw.unsupported.hint"))
    val chip = r.chip ?: throw CliError("no_wiring", Msg.t("rom.gb_auto_failed", "chips" to chips), EXIT_ERROR)
    if (!a.json) io.err(Msg.t(if (r.fromFile) "rom.gb_auto_file" else "rom.gb_auto_cart", "chip" to chip.label))
    return chip
}

/** Comando rom-write (gravação de ROM em cartucho de flash). */
internal fun cmdRomWrite(io: CliIo, a: Args): Int {
    val input = a.opts["input"] ?: throw CliError("usage", Msg.t("args.needs_input", "cmd" to "rom-write"), EXIT_USAGE)
    val sys = if (a.opts["system"] != null) system(a) else CartSystem.NES
    if (sys != CartSystem.NES && sys != CartSystem.FAMICOM && sys != CartSystem.SNES && sys != CartSystem.MD && sys != CartSystem.GBA && sys != CartSystem.GB && sys != CartSystem.N64 && sys != CartSystem.SUPERCAN && sys != CartSystem.CPS3 && sys != CartSystem.PCE && sys != CartSystem.WS && sys != CartSystem.MOCK)
        throw CliError("usage", Msg.t("rom.usage.system"), EXIT_USAGE)
    val chipOpt0 = a.opts["chip"]?.let { FlashChip.byKey(it) ?: throw CliError("usage", Msg.t("args.chip_unknown", "chip" to it, "chips" to FlashChip.entries.joinToString(", ") { c -> c.key }), EXIT_USAGE) }
    val chipOpt = if (sys == CartSystem.MD && chipOpt0 == null) FlashChip.MD_FLASH else if (sys == CartSystem.GBA && chipOpt0 == null) FlashChip.GBA_FLASH else if (sys == CartSystem.N64 && chipOpt0 == null) FlashChip.N64_FLASH else if (sys == CartSystem.SUPERCAN && chipOpt0 == null) FlashChip.ACAN_FLASH else if (sys == CartSystem.PCE && chipOpt0 == null) FlashChip.PCE_FLASH else if (sys == CartSystem.WS && chipOpt0 == null) FlashChip.WW_OS else chipOpt0
    if (chipOpt != null && sys != CartSystem.MOCK && chipOpt !in FlashChip.forSystem(sys)) throw CliError("usage", Msg.t("rom.usage.chip_not_system", "chip" to chipOpt.key, "system" to (a.opts["system"] ?: "nes")), EXIT_USAGE)
    if (sys == CartSystem.SNES && chipOpt == null && a.opts["flash-type"] != null) throw CliError("usage", Msg.t("rom.usage.snes_wiring"), EXIT_USAGE)
    if (sys == CartSystem.CPS3 && chipOpt == null) throw CliError("usage", Msg.t("rom.usage.cps3_chip", "chips" to FlashChip.forSystem(CartSystem.CPS3).joinToString(", ") { it.key }), EXIT_USAGE)   // D280: a parte é obrigatória
    val capacityOpt = a.opts["capacity"]?.let { it.toIntOrNull() ?: throw CliError("usage", Msg.t("args.capacity"), EXIT_USAGE) }
    fun optInt(k: String) = a.opts[k]?.let { it.toIntOrNull() ?: throw CliError("usage", Msg.t("args.needs_number", "name" to k), EXIT_USAGE) }
    val (prepared, img) = try {
        val bytes = File(input).readBytes()
        val gbAuto = if (sys == CartSystem.GB && chipOpt == null) { RomImages.splitGb(bytes, FlashChip.GB_DIY_MBC5); autoGbChip(io, a, bytes) } else null      // tamanho inválido: recusa antes de falar com o cartucho
        RomImages.prepare(bytes, chipOpt ?: if (sys == CartSystem.SNES) FlashChip.SNES_LOROM else gbAuto, capacityOpt, a.opts["layout"] ?: "1x", optInt("flash-mb"), a.opts["flash-type"], optInt("sector-kb"), optInt("buffer"), optInt("block369") ?: 0, optInt("fill-kb"))
    }
    catch (e: RomImageException) {
        val msg = imageMessage(e, a)
        throw CliError(if (e.problem in setOf(RomImageProblem.CHIP_UNKNOWN, RomImageProblem.GEN_TYPE, RomImageProblem.GEN_MB)) "usage" else "bad_rom", msg, EXIT_USAGE)
    }
    val chip = if (sys == CartSystem.SNES && chipOpt == null) autoSnesChip(io, a, img.rom ?: img.body) else prepared      // o preparo do arquivo é igual nas duas fiações
    if (img.mapper != null && img.mapper != chip.mapper && !a.json) io.err(Msg.t("rom.mapper_warn", "file" to img.mapper, "chip" to chip.key, "chipmapper" to chip.mapper))
    if (chip == FlashChip.NESMAKER && optInt("fill-kb") == null && img.prgKb < 512 && !a.json) io.err(Msg.t("rom.nes_small", "kb" to img.prgKb))
    val layoutName = if (img.layout == SnesLayouts.GENERIC) "8-bit flash of chosen type" else SnesLayouts.NAMES.entries.firstOrNull { it.value == img.layout }?.key ?: "?"
    val what = if (img.flashKb > 0) Msg.t("rom.what_flash", "label" to chip.label, "prg" to img.prgKb, "flash" to img.flashKb, "layout" to layoutName, "n" to img.body.size)
               else if (chip.md || chip.gba || chip.gb || chip.n64 || chip.acan || chip.cps3 || chip.pce || chip.ws) (if (img.block != 0) Msg.t("rom.what_block", "label" to chip.label, "n" to img.body.size, "block" to img.block) else Msg.t("rom.what_plain", "label" to chip.label, "n" to img.body.size))
               else Msg.t("rom.what_prgchr", "label" to chip.label, "prg" to img.prgKb, "chr" to img.chrKb, "n" to img.body.size) +
                    (if (img.mirroredFrom > 0) " (" + Msg.t("rom.mirrored", "kb" to img.mirroredFrom, "fill" to img.prgKb) + ")" else "")
    if ("yes" !in a.flags) {
        if (!io.interactive) throw CliError("refused", Msg.t("refused.rom"), EXIT_REFUSED, Msg.t("refused.repeat"))
        io.err(Msg.t("rom.ask", "what" to what))
        if (io.readLine()?.trim()?.lowercase() !in setOf("y", "yes", "s", "sim", "да", "д", "是", "是的")) { io.out(Msg.t("cancelled")); return EXIT_ERROR }
    }
    val c = connect(io, a)
    val crc: Int
    var mdChip: MdFlashChip? = null
    var backupPath: File? = null
    try {
        if (!c.info.writeRom) throw CliError("unsupported_firmware", Msg.t("fw.unsupported_write_rom"), EXIT_ERROR, Msg.t("fw.unsupported.hint"))
        val timeout = ((a.opts["begin-timeout"]?.toDoubleOrNull() ?: if (sys == CartSystem.N64 || sys == CartSystem.MD || sys == CartSystem.GBA || sys == CartSystem.SUPERCAN || sys == CartSystem.CPS3 || sys == CartSystem.PCE || sys == CartSystem.WS) 600.0 else if (chip.snesAcc) 300.0 else 90.0) * 1000).toLong()   // MD e GBA: apagar e conferir um repro de vários MB (D245)
        if (chip.accessory && "no-backup" !in a.flags) {  // a flash do Gameshark e do Xplorer 64 não tem outra cópia: lê tudo antes de apagar (se falhar, nada foi apagado)
            val cur = c.client.dumpRom(sys, 0, chip.backupCode, chip.backupPrg, chip.backupChr, progress(io, a, "backup"))
            val dir = File((a.opts["backup-dir"] ?: "~/oscr_backups").let { if (it.startsWith("~")) io.home + it.substring(1) else it })
            dir.mkdirs()
            val f = File(dir, "${chip.key}_${LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))}.bin")
            f.writeBytes(cur.data)
            backupPath = f
            if (!a.json) io.out(Msg.t("rom.backup", "label" to chip.label, "path" to f.path, "crc" to cur.crcHex))
        }
        if (sys == CartSystem.MD) {                       // mostra o chip que vai ser gravado antes de apagar
            mdChip = identifyMdFlash(c.client, c.info)
            if (!a.json) io.out(mdChipLine(mdChip))
            val limit = mdChip?.boardLimitBytes
            if (limit != null && img.body.size > limit && "ignore-cart-limit" !in a.flags) {         // KY / FlashKit: só 2 MiB de flash; recusa antes de apagar
                val mib = img.body.size / (1024.0 * 1024.0)
                throw CliError("refused", Msg.t(if (mdChip.reachBytes > 0) "rom.md_reach" else "rom.md_limit", "size" to (if (img.body.size % (1 shl 20) == 0) (img.body.size shr 20).toString() else String.format(java.util.Locale.ROOT, "%.2f", mib)),
                    "chip" to (mdChip?.chip ?: ""), "codes" to (mdChip?.codes ?: ""), "limit" to (limit shr 20)), EXIT_REFUSED, Msg.t("rom.md_limit_hint"))
            }
        }
        crc = c.client.writeRom(sys, img.body, RomImages.chipCode(chip, img), if (img.flashKb > 0) img.flashKb else img.prgKb, if (img.wireChr != 0) img.wireChr else img.chrKb, a.int("block").let { if (it == 0) Proto.DEFAULT_BLOCK else it }, progress(io, a, "write-rom"), timeout)
    } finally { c.transport.close() }
    val hex = (crc.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')
    val out = linkedMapOf<String, Any?>("chip" to chip.key, "prg_kb" to img.prgKb, "chr_kb" to img.chrKb, "bytes" to img.body.size, "crc32" to hex)
    if (img.mirroredFrom > 0) out["mirrored_from_kb"] = img.mirroredFrom
    if (img.flashKb > 0) { out["flash_kb"] = img.flashKb; out["layout"] = layoutName }
    if (sys == CartSystem.MD) out["flash_chip"] = mdChipJson(mdChip)
    backupPath?.let { out["backup"] = it.path }
    val lines = mutableListOf(Msg.t("rom.written", "what" to what, "crc" to hex))
    val gbaSkip = (chip.gba && (img.block != 0 || img.body.size > RomImages.GBA_VERIFY_MAX_BYTES)) || chip == FlashChip.GB_CAM_SECOND    // 369-in-1 em bloco N ou ROM > 64 MB: a leitura comum não alcança
    if ("no-verify" in a.flags || sys == CartSystem.MOCK || gbaSkip) {          // o simulador não guarda a ROM gravada para ler de volta
        out["verify"] = "skipped"; lines += Msg.t("verify.skipped") + (if (!gbaSkip) "" else " " + Msg.t(if (chip == FlashChip.GB_CAM_SECOND) "rom.skip_gbcam" else "rom.skip_gba"))
    } else {
        val c2 = connect(io, a)
        val v = try { verifyWritten(c2.client, sys, chip, img, progress(io, a, "verify")) } finally { c2.transport.close() }
        val vj = Json.obj("ok" to v.ok, "read_crc32" to hex8(v.readCrc), "expected_crc32" to hex8(v.expectedCrc), "first_diff" to v.firstDiff, "read_bytes" to v.readBytes)
        out["verify"] = vj
        if (!v.ok) throw CliError("verify_failed", Msg.t("rom.verify_failed", "first" to v.firstDiff, "read" to hex8(v.readCrc), "exp" to hex8(v.expectedCrc)),
            EXIT_ERROR, Msg.t("rom.verify_failed.hint"), mapOf("written" to out, "first_diff" to v.firstDiff))
        lines += Msg.t("verify.ok", "n" to v.readBytes, "crc" to hex8(v.readCrc))
    }
    emit(io, a, out, lines)
    return EXIT_OK
}
