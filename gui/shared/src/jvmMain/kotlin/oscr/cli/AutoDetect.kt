// SPDX-License-Identifier: GPL-3.0-or-later
package oscr.cli

import oscr.*

/**
 * Descobrir o sistema do cartucho no slot (P5, D160). Igual a host/oscr_host/autodetect.py: só leituras (o `DETECT` de cada sistema), N64, GBA, GB, Mega Drive, SNES e
 * Master System, e o NES por último (o `DETECT` dele aceita qualquer dado que não seja um valor só). Para no primeiro que responde "detectado". Só vale em detect, dump
 * e save-read; gravar exige o sistema explícito. O Mega Drive sem a marca "SEGA" em $100 responde status 4 (H-11): pirata ou outro cartucho no barramento compartilhado
 * (um SNES no slot dele dava "Mega Drive"); fica como candidato fraco: a busca segue e só volta a ele, antes do NES (que aceita quase tudo), se nenhum der status 0.
 * Se o SNES também responde status 4 (dados sem cabeçalho válido), os dois estão em dúvida: não escolhe nenhum (D319; um SNES com mau contato dava "Mega Drive").
 */
val AUTO_ORDER = listOf(CartSystem.N64, CartSystem.GBA, CartSystem.GB, CartSystem.MD, CartSystem.SNES, CartSystem.SMS, CartSystem.NES)
/** Sistemas cujo status 4 vale como candidato fraco (H-11). */
val AUTO_WEAK_OK = setOf(CartSystem.MD)

/** Sistema achado; `weak` = só o candidato fraco (status 4), e quem chama avisa. */
data class AutoFound(val system: CartSystem, val weak: Boolean)

/** A busca, separada da porta: `probe` devolve o status do `DETECT` do sistema, ou null se a resposta falhou. `supported` = ids que o firmware informa (null = todos). */
fun autoPick(supported: Set<Int>?, probe: (CartSystem) -> Int?): AutoFound? {
    var weak: CartSystem? = null
    var snesDoubt = false
    for (s in AUTO_ORDER) {
        if (supported != null && s.id !in supported) continue               // [autoCandidates] já troca a lista vazia do firmware (simulador) por null
        if (s == CartSystem.NES && weak != null) break
        val st = probe(s) ?: continue
        if (st == 0) return AutoFound(s, false)
        if (st == 4 && s in AUTO_WEAK_OK && weak == null) weak = s
        if (st == 4 && s == CartSystem.SNES) snesDoubt = true
    }
    return if (snesDoubt) null else weak?.let { AutoFound(it, true) }
}

/** Sistemas a sondar: os do firmware que a placa escolhida também tem (D321). Sem placa, os do firmware (null ou vazio = todos). */
fun autoCandidates(supported: Set<Int>?, board: String?): Set<Int>? {
    val fw = supported?.takeIf { it.isNotEmpty() }
    if (board.isNullOrEmpty()) return fw
    var ids = BoardPlanner.resolve(board).systems
    if (CartSystem.FAMICOM.id in ids) ids = ids + CartSystem.NES.id              // o Famicom é lido pelo mesmo DETECT do NES
    return AUTO_ORDER.map { it.id }.filter { it in ids && (fw == null || it in fw) }.toSet()
}

/** O sistema achado, ou null. `supported` = ids que o firmware informa (null = todos). */
fun autoDetect(client: OscrClient, supported: Set<Int>? = null): AutoFound? = autoPick(supported) { s ->
    try { client.detect(s).status } catch (e: Exception) { if (e is DeviceError || e is ProtocolError || e is TimeoutError) null else throw e }
}

/** Resolve `-s auto` com a conexão já aberta: devolve os argumentos com o sistema achado; sem cartucho fecha a porta e sai com "nenhum cartucho". */
internal fun resolveAuto(io: CliIo, c: Conn, a: Args): Args {
    val found = autoDetect(c.client, autoCandidates(c.info.supportedIds(), a.opts["board"])) ?: run { c.transport.close(); throw CliError("no_cartridge", Msg.t("auto.none"), EXIT_NO_CART) }
    val s = found.system
    if (!a.json) io.err(Msg.t("auto.found", "system" to s.name.lowercase()))
    if (!a.json && found.weak) io.err(Msg.t("auto.weak"))                    // candidato fraco (H-11)
    return a.withOpt("system", s.name.lowercase())
}

fun DeviceInfo.supportedIds(): Set<Int> = (0..63).filter { systemsMask and (1L shl it) != 0L }.toSet()
