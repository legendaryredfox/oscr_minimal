// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.DetectResult
import oscr.FlashChips
import oscr.Lang

/**
 * Resultado do `flash-id` (programador de flash genérico, sistema 7): texto, JSON e código de saída. Uma só fonte para a CLI
 * Kotlin (`flash-id`) e para o botão "Ler ID" da GUI (H-10), para as duas mostrarem as mesmas mensagens; espelha
 * `cmd_flash_id` em `host/oscr_host/cli/cmd_flash.py`. [givenKb] é o `--flash-kb` informado (aviso quando difere da tabela).
 */
class FlashIdReport(val ok: Boolean, val exit: Int, val json: Map<String, Any?>, val lines: List<String>) {
    companion object {
        fun label(bus: String, l: Lang = Msg.lang): String = Msg.tIn(l, "fp.label.$bus")

        fun of(r: DetectResult, bus: String, givenKb: Int?, l: Lang = Msg.lang): FlashIdReport {
            fun t(key: String, vararg args: Pair<String, Any?>) = Msg.tIn(l, key, *args)
            val label = label(bus, l)
            if (bus == "md") {                                // flash do cartucho de Mega Drive: nome e capacidade pela tabela do firmware
                val known = r.status == 0
                val cfi = !known && r.name.startsWith("CFI ")
                val json = Json.obj("ok" to known, "known" to known, "ids" to r.name, "chip" to (if (known) r.name.substringBeforeLast(' ') else null),
                    "size" to (if (known || cfi) r.romSize else 0L), "reach" to (if (known && r.saveSize > 0) r.saveSize else null), "cfi" to cfi, "status" to r.status)
                val line = if (known) t("fid.md_known", "label" to label, "name" to r.name, "kb" to r.romSize / 1024)
                    else t("fid.md_unknown", "label" to label, "ids" to r.name) + (if (cfi) t("fid.md_cfi", "kb" to r.romSize / 1024) else "") + t("fid.nothing_written")
                return FlashIdReport(known, if (known) EXIT_OK else EXIT_ERROR, json, listOf(line))
            }
            val ok = r.status == 0
            val legend = if ('=' in r.name) t("fid.legend") else ""
            val cands = if (ok && bus != "eprom") FlashChips.candidates(r.name, bus) else emptyList()
            val lines = ArrayList<String>()
            lines += if (ok) t("fid.line", "label" to label, "ids" to r.name, "legend" to legend) else t("fid.none", "label" to label)
            if (ok && bus != "eprom") {
                for (cd in cands) {
                    lines += t("fid.cand", "name" to cd.name, "type" to cd.type, "kb" to cd.size / 1024, "volt" to cd.voltage,
                        "routine" to (if (cd.routine.isNotEmpty()) t("fid.cand_routine", "r" to cd.routine) else ""), "opts" to FlashChips.commandHint(cd, bus))
                    if (givenKb != null && givenKb.toLong() != cd.size / 1024) lines += t("fid.cand_size", "given" to givenKb, "table" to cd.size / 1024, "name" to cd.name)
                }
                lines += if (cands.isNotEmpty()) t("fid.cand_note") else t("fid.cand_none")
            }
            val candJson = cands.map { Json.obj("routine" to it.routine, "id" to it.id, "name" to it.name, "type" to it.type, "flash_type" to it.flashType, "size" to it.size,
                "sector_kb" to it.sectorKb, "buffer" to it.buffer, "voltage" to it.voltage) }
            return FlashIdReport(ok, if (ok) EXIT_OK else EXIT_NO_CART, Json.obj("ok" to ok, "ids" to r.name, "size" to r.romSize, "status" to r.status, "candidates" to candJson), lines)
        }
    }
}
