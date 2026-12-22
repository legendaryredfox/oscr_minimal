// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Color
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.focusable
import androidx.compose.material3.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.*
import androidx.compose.ui.unit.Density
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.input.key.*
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Window
import androidx.compose.ui.window.application
import androidx.compose.ui.window.rememberWindowState
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.awt.FileDialog
import java.awt.Frame
import java.awt.Toolkit
import java.awt.datatransfer.StringSelection
import oscr.cli.FlashIdReport
import oscr.cli.autoCandidates
import oscr.cli.describeHeaderError
import oscr.cli.autoDetect
import oscr.cli.supportedIds
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

const val APP_VERSION = "0.1.0"
private const val HEADER_MAX_BYTES = 64L * 1024 * 1024      // a maior ROM com cabeçalho editável (N64)

internal fun pickFile(title: String, save: Boolean, name: String = ""): File? {
    val d = FileDialog(null as Frame?, title, if (save) FileDialog.SAVE else FileDialog.LOAD)
    if (name.isNotEmpty()) d.file = name
    if (Prefs.lastDir.isNotEmpty() && File(Prefs.lastDir).isDirectory) d.directory = Prefs.lastDir
    d.isVisible = true
    val f = d.file?.let { File(d.directory, it) }
    if (f != null) f.parent?.let { Prefs.lastDir = it }
    return f
}

/** Leitura pronta na memória, à espera de um arquivo. Cancelar o "Salvar como" não a perde. */
private class Pending(val data: ByteArray, val defaultName: String, val label: String, val report: String, val raw: NesRaw? = null)

/** Gravação à espera da confirmação do usuário. */
private class WriteRequest(val file: File, val data: ByteArray)

/** Programador de flash genérico à espera da confirmação: [file] null = apagar o chip. */
private class FlashRequest(val file: File?, val job: FlashJob)

/** Gravação do firmware do Arduino à espera da confirmação (substitui o programa da placa). */
private class FirmwareRequest(val hex: File, val exe: String, val port: String)

/** Gravação do firmware pedida pela escolha da placa (D162), à espera da confirmação: o que a placa precisa, o que falta e a imagem que será gravada. */
private class BoardRequest(val profile: BoardProfile, val plan: BoardPlan, val port: String, val reasons: String)

/** Gravação de ROM em flash à espera da confirmação (apaga o chip). */
private class RomWriteRequest(val file: File, val chip: FlashChip, val image: RomImage, val limitWarn: String? = null)

fun main() = application {
    val state = rememberWindowState(size = DpSize(Prefs.winW.dp, Prefs.winH.dp))
    Window(onCloseRequest = {
        Prefs.winW = state.size.width.value.toInt(); Prefs.winH = state.size.height.value.toInt()
        exitApplication()
    }, title = "oscr_minimal", state = state) {
        var fontPercent by remember { mutableStateOf(Prefs.fontPercent) }
        val base = LocalDensity.current
        // zoom da interface: aumenta tudo (textos e espaços); a janela passa a ter menos dp e o layout cai para uma coluna sozinho
        CompositionLocalProvider(LocalDensity provides Density(base.density * fontPercent / 100f, base.fontScale)) {
            OscrTheme { App(fontPercent) { fontPercent = it; Prefs.fontPercent = it } }
        }
    }
}

private fun safeName(title: String, fallback: String): String = title.replace(Regex("[^A-Za-z0-9._ -]+"), "_").trim(' ', '.', '_').ifEmpty { fallback }

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun App(fontPercent: Int = 100, deps: GuiDeps = GuiDeps(), onFontPercent: (Int) -> Unit = {}) {
    var lang by remember { mutableStateOf(Lang.entries.firstOrNull { it.tag == Prefs.lang } ?: I18n.fromLocale(Locale.getDefault().toString())) }
    SideEffect { CurrentLang.value = lang }
    fun t(k: S) = I18n.t(lang, k)
    fun f(k: S, vararg a: Any) = I18n.f(lang, k, *a)

    var ports by remember { mutableStateOf(deps.ports()) }
    var port by remember { mutableStateOf(Prefs.port.takeIf { p -> ports.any { it.name == p } } ?: ports.firstOrNull()?.name ?: "") }
    var baud by remember { mutableStateOf(Prefs.baud) }
    var planned by remember { mutableStateOf<PlannedSystem?>(null) }   // cartucho do OSCR ainda sem suporte (stub): nada é enviado ao dispositivo
    var system by remember { mutableStateOf(CartSystem.entries.firstOrNull { it.name == Prefs.system && it != CartSystem.MOCK } ?: CartSystem.SNES) }
    var client by remember { mutableStateOf<OscrClient?>(null) }
    var transport by remember { mutableStateOf<Transport?>(null) }
    var info by remember { mutableStateOf<DeviceInfo?>(null) }
    var voltSt by remember { mutableStateOf<VoltState?>(null) }         // tensão dos slots (seletor 3,3 V/5 V, D138); null = desconectado
    var busy by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }
    var db by remember { mutableStateOf<Database?>(null) }
    var dbPaths by remember { mutableStateOf(Prefs.dbPaths) }
    var dbLoading by remember { mutableStateOf(false) }
    var dbError by remember { mutableStateOf<String?>(null) }
    var gameQuery by remember { mutableStateOf("") }
    var showAdvanced by remember { mutableStateOf(false) }
    var firstRun by remember { mutableStateOf(!Prefs.firstRunDone) }
    var mapper by remember { mutableStateOf("0") }
    var gbmAskErase by remember { mutableStateOf(false) }                         // confirmação do Apagar flash do GB Memory (D250)
    var gbsGames by remember { mutableStateOf<List<GbSmart.Game>>(emptyList()) }   // jogos do GB Smart do último Detectar (D249)
    var clkMeasured by remember { mutableStateOf("") }
    var clkTarget by remember { mutableStateOf("4000000") }
    var gbaType by remember { mutableStateOf("3") }
    var jagSave by remember { mutableStateOf("0") }          // Jaguar (D212): tipo do save, 0 a 5
    var pceBank by remember { mutableStateOf("0") }          // PC Engine (D267): banco do Tennokoe Bank, 0 a 3 (o `mapper` do save)
    var jagMemRom by remember { mutableStateOf(false) }      // Jaguar: ler a ROM U1 do Memory Track em vez da ROM do cartucho
    var prgKb by remember { mutableStateOf("0") }
    var chrKb by remember { mutableStateOf("0") }
    var snesTypeSel by remember { mutableStateOf(0) }                 // tipo de ROM do SNES forçado (F-2, D164); 0 = pelo cabeçalho
    var ramKb by remember { mutableStateOf("0") }
    var progress by remember { mutableStateOf<Float?>(null) }          // null = sem porcentagem: a barra fica em movimento enquanto o programa trabalha
    var stage by remember { mutableStateOf<S?>(null) }                 // etapa na tela
    var opStage by remember { mutableStateOf<S?>(null) }               // etapa da operação, para onde a tela volta depois do aviso "apagando" do firmware
    var elapsed by remember { mutableStateOf(0) }                      // segundos desde o começo da operação
    var speed by remember { mutableStateOf("") }
    var slowNote by remember { mutableStateOf(false) }
    var pending by remember { mutableStateOf<Pending?>(null) }
    var voltReq by remember { mutableStateOf(false) }                       // alerta de 3,3 V -> 5 V aberto (D138)
    var writeReq by remember { mutableStateOf<WriteRequest?>(null) }
    var ramTestAsk by remember { mutableStateOf(false) }
    var headerEdit by remember { mutableStateOf<HeaderEdit?>(null) }              // editor do cabeçalho de um arquivo de ROM (F-22)
    var dumpAsk by remember { mutableStateOf<Int?>(null) }              // H-8: status do DETECT antes da leitura que pede confirmação               // confirmação do Test RAM do SNES (F-10, D178)
    var romReq by remember { mutableStateOf<RomWriteRequest?>(null) }
    var verifyRom by remember { mutableStateOf(Prefs.verifyRom) }
    var romChip by remember { mutableStateOf<FlashChip?>(null) }          // null = automático (pelo mapper do cabeçalho)
    var snesLayout by remember { mutableStateOf("1x") }                  // flash CFI do SNES: disposição dos chips
    var snesCapacity by remember { mutableStateOf("") }                  // "" = a menor em que a ROM cabe (só na disposição 1x)
    var flashType by remember { mutableStateOf("29f032") }               // P0/P1: tipo do flash de 8 bits
    var flashMb by remember { mutableStateOf("4") }
    var fpBus by remember { mutableStateOf("8") }                        // programador de flash genérico: tipo de chip
    var fpKb by remember { mutableStateOf("512") }
    var fpReq by remember { mutableStateOf<FlashRequest?>(null) }
    var fwHex by remember { mutableStateOf<File?>(null) }                // firmware do Arduino: .hex escolhido; null = a compilação do projeto
    var fwReq by remember { mutableStateOf<FirmwareRequest?>(null) }
    var boardSpec by remember { mutableStateOf(Prefs.board.takeIf { sp -> runCatching { BoardPlanner.resolve(sp) }.isSuccess } ?: "") }   // placa ligada (D162); vazio = não informar
    var boardReq by remember { mutableStateOf<BoardRequest?>(null) }
    var nesFill by remember { mutableStateOf("") }                        // NES Maker: repetir a PRG até N KB ("" = não repetir)
    var block369 by remember { mutableStateOf("0") }                    // GBA 369-in-1: bloco de 4 MB onde a gravação começa
    var sectorKb by remember { mutableStateOf("") }
    var bufferBytes by remember { mutableStateOf("") }
    var backupFirst by remember { mutableStateOf(true) }
    var verifySave by remember { mutableStateOf(true) }
    var nesRaw by remember { mutableStateOf(false) }
    var read369 by remember { mutableStateOf(false) }                 // GBA: ler como 369-in-1, no bloco acima (F-18, D174)
    var size369 by remember { mutableStateOf("0") }                   // tamanho da leitura do 369-in-1 em MB (0 = 256 MB, só no bloco 0)
    var readTwice by remember { mutableStateOf(false) }               // lê a ROM duas vezes e compara (D125)
    var saveReport by remember { mutableStateOf(Prefs.saveReport) }
    var beepDone by remember { mutableStateOf(Prefs.beepDone) }
    var gbcPalette by remember { mutableStateOf("gray") }                 // fotos do Game Boy Camera (P9, D160)
    var gbcScale by remember { mutableStateOf("2") }
    val detectedNames = remember { mutableStateMapOf<CartSystem, String>() }
    val log = remember { mutableStateListOf<String>() }
    var lastMessage by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    val logScroll = rememberScrollState()
    val clock = remember { SimpleDateFormat("HH:mm:ss") }

    fun say(s: String) { lastMessage = s; log += "${clock.format(Date())}  $s" }
    LaunchedEffect(log.size) { logScroll.animateScrollTo(logScroll.maxValue) }

    // ---- base de dados de jogos (identificação por CRC32 no PC; o firmware não a usa)
    fun loadDatabases(paths: List<String>) {
        dbPaths = paths; Prefs.dbPaths = paths; dbError = null
        scope.launch {
            dbLoading = true
            try { db = withContext(Dispatchers.IO) { DatabaseLoader.loadAll(paths, user = UserDb.file()) } }
            catch (e: Exception) { db = null; dbError = e.message ?: e.toString() }
            finally { dbLoading = false }
        }
    }
    LaunchedEffect(Unit) { loadDatabases(Prefs.dbPaths) }          // a base do projeto carrega sempre; as do usuário somam
    val dbHasNes = remember(db) { db?.entries?.any { it.nesOptions() != null } == true }
    fun addDatabase() {
        val ch = javax.swing.JFileChooser(Prefs.lastDir.takeIf { File(it).isDirectory }).apply {
            fileSelectionMode = javax.swing.JFileChooser.FILES_AND_DIRECTORIES; dialogTitle = I18n.t(lang, S.DB_CHOOSE)
        }
        if (ch.showOpenDialog(null) == javax.swing.JFileChooser.APPROVE_OPTION) {
            ch.selectedFile.parent?.let { Prefs.lastDir = it }
            val path = ch.selectedFile.path
            if (path !in dbPaths) loadDatabases(dbPaths + path)
        }
    }

    // ---- validação enquanto digita (mesmas regras do firmware)
    val isNes = system == CartSystem.NES || system == CartSystem.FAMICOM
    val isSnes = system == CartSystem.SNES
    val isMd = system == CartSystem.MD
    val isGba = system == CartSystem.GBA
    val isCps3 = system == CartSystem.CPS3                                                                // D280: BIOS do cartucho e SIMMs, a parte no `mapper`
    val isAcan = system == CartSystem.SUPERCAN                                                             // D277: flash dos repro
    val isPce = system == CartSystem.PCE                                                                   // D305: flash dos HuCards repro
    val isWs = system == CartSystem.WS                                                                     // D306: sistema do WonderWitch
    val isN64 = system == CartSystem.N64
    val isGb = system == CartSystem.GB
    val isFlash = system == CartSystem.FLASH
    val canWriteRom = isNes || isSnes || isMd || isGba || isGb || isN64 || isAcan || isCps3 || isPce || isWs                                    // gravação de ROM: flash do NES e flash CFI do SNES
    val chipChoice: FlashChip? = romChip?.takeIf { it in FlashChip.forSystem(system) }     // a escolha vale só para o sistema atual
    val prgN = prgKb.toIntOrNull() ?: 0; val chrN = chrKb.toIntOrNull() ?: 0; val ramN = ramKb.toIntOrNull() ?: 0; val mapN = mapper.toIntOrNull() ?: 0
    val problem: Problem? = when {
        isNes -> Rules.nes(mapN, prgN, chrN)
        system == CartSystem.A2600 -> Rules.a2600(mapN)
        system == CartSystem.A5200 || system == CartSystem.A7800 -> Rules.atari(system, mapN, prgN)
        system == CartSystem.A8BIT -> Rules.atari8(mapN, prgN)
        system == CartSystem.ODYSSEY2 -> Rules.odyssey2(mapN, prgN)
        system == CartSystem.MSX -> Rules.msx(mapN, prgN)
        system == CartSystem.VIC20 -> Rules.vic20(mapN, prgN, chrN)
        system == CartSystem.C64 -> Rules.c64(mapN, prgN)
        system == CartSystem.INTELLIVISION -> Rules.intv(mapN, prgN)
        system == CartSystem.PCE -> Rules.pce(mapN, prgN)
        system == CartSystem.TI99 -> Rules.ti99(mapN, prgN)
        system == CartSystem.SNES || system == CartSystem.MD || system == CartSystem.COLECO || system == CartSystem.NGP || system == CartSystem.VECTREX || system == CartSystem.JAGUAR || system == CartSystem.ARCADIA || system == CartSystem.RCA2 || system == CartSystem.PYUUTA || system == CartSystem.SUPERVISION || system == CartSystem.PV1000 || system == CartSystem.ASTROCADE || system == CartSystem.CHANNELF || system == CartSystem.VSMILE || system == CartSystem.LEAPSTER || system == CartSystem.TRS80 || system == CartSystem.JAMMER || system == CartSystem.VB || system == CartSystem.LOOPY || system == CartSystem.SUPERCAN || system == CartSystem.WS -> Rules.romSize(system, prgN)
        isGba && read369 -> Rules.gba369(block369.toIntOrNull() ?: 0, size369.toIntOrNull() ?: 0)
        else -> null
    }
    val ramProblem: Problem? = if (isNes) Rules.nesRam(mapN, ramN) else if (system == CartSystem.MSX) Rules.msxRam(mapN, ramN) else null

    fun dropConnection(msg: S? = S.NOT_CONNECTED) {
        transport?.close(); client = null; transport = null; info = null; voltSt = null
        if (msg != null) say(t(msg))
    }

    /** Muda a etapa da operação; a porcentagem e a velocidade da anterior não valem mais. */
    fun enter(s: S) { opStage = s; stage = s; progress = null; speed = "" }

    /** Placa com o seletor: a placa sobe em 3,3 V (estado seguro); antes de uma ação que precisa do cartucho o programa passa a 5 V (padrão, D138),
     *  a menos que o usuário tenha escolhido 3,3 V. O 5V dos slots fica sempre ligado (D139). */
    suspend fun ensureVoltage(back: S) {
        val c = client ?: return
        val st = voltSt ?: return
        if (!st.voltageSelect || st.voltage != "3v3" || st.chosen) return
        stage = S.STAGE_VOLT
        voltSt = withContext(Dispatchers.IO) { c.voltage(Volt.V5V) }; enter(back)
    }

    LaunchedEffect(busy) {                                       // relógio da operação: mostra que o programa não travou, mesmo sem porcentagem
        val t0 = System.nanoTime()
        while (busy) { elapsed = ((System.nanoTime() - t0) / 1_000_000_000L).toInt(); delay(250) }
    }

    fun run(stageKey: S, needsCart: Boolean = true, block: suspend () -> Unit) {
        scope.launch {
            val started = System.currentTimeMillis()
            elapsed = 0; busy = true; enter(stageKey)
            client?.onStage = { st, _, _ ->                       // F-1: o firmware avisa que apaga antes de bloquear; depois volta à etapa da operação
                stage = if (st == Proto.STAGE_ERASE && opStage != S.STAGE_RAMTEST) S.STAGE_ERASING else opStage      // o Test RAM usa o comando ERASE, mas não apaga chip
                progress = null; speed = ""
            }
            try { if (needsCart && stageKey != S.STAGE_IDLE) ensureVoltage(stageKey); block() } catch (e: Throwable) {      // Throwable: um Error que escapasse daqui fecharia a janela, com a leitura ainda não salva junto
                say(if (e is LinkageError) t(S.ERR_PREFIX) + ": " + t(S.ERR_APP_REPLACED) else describeError(lang, e))
                if ((e is ProtocolError && e.fail == Fail.DISCONNECTED) || transport?.isOpen == false) { dropConnection(null); say(t(S.STATUS_DISCONNECTED)) }
            } finally {
                busy = false; opStage = null; stage = null; progress = null; speed = ""; slowNote = false; client?.onStage = null
                if (beepDone && System.currentTimeMillis() - started > 3000) try { Toolkit.getDefaultToolkit().beep() } catch (_: Throwable) { }      // P4 (D160): operação longa terminou
            }
        }
    }

    /** [expected]: tamanho esperado, usado quando o firmware só diz o tamanho no fim. Sem nenhum dos dois, a barra fica em movimento, sem porcentagem. */
    fun ticker(expected: Int = 0): Progress {
        var start = 0L; var first = 0L                          // conta a partir do primeiro bloco: antes dele o firmware pode ter passado minutos apagando
        return { done, told ->
            val total = if (told > 0) told else expected.toLong()
            val known = total > 0 && done <= total
            progress = if (known) done.toFloat() / total else null
            val now = System.nanoTime()
            if (start == 0L) { start = now; first = done }
            val secs = (now - start) / 1e9
            if (!known) speed = ""
            else if (secs > 1.0 && done > first) {
                val bps = (done - first) / secs
                speed = f(S.SPEED_ETA, String.format(Locale.ROOT, "%.1f", bps / 1024.0), ((total - done) / bps).toInt())
            }
        }
    }

    fun mapperArg() = (if (system == CartSystem.GBA) gbaType else if (system == CartSystem.JAGUAR) jagSave else if (system == CartSystem.PCE) pceBank else mapper).toIntOrNull() ?: 0
    fun ramArg() = if (isNes || system == CartSystem.MSX) ramN else if (system == CartSystem.PCE) 2 else 0     // PC Engine: 2 KB por banco do Tennokoe Bank
    fun snesTypeArg() = if (system == CartSystem.SNES) snesTypeSel else 0
    val accGpc = system == CartSystem.SNES && Proto.SNES_SAVE_ACCESSORIES.keys.any { snesTypeSel == Proto.SNES_ACCESSORIES.getValue(it) }                  // acessórios do SNES (F-10, D178), no mesmo campo do tipo de ROM
    val accSufami = system == CartSystem.SNES && snesTypeSel in Proto.SNES_ACCESSORIES.filterKeys { it !in Proto.SNES_SAVE_ACCESSORIES }.values

    fun reportText(p: String, crc: String, size: Int, extra: List<String>, h: Hashes.Result? = null) =
        (listOf("oscr_minimal $APP_VERSION", "${t(S.SYSTEM)}: ${system.name}", p, "${t(S.RESULT_SIZE)}: $size ${t(S.BYTES)}", "CRC32: $crc") + (h?.let { listOf("SHA-1: ${it.sha1}", "MD5: ${it.md5}") } ?: emptyList()) + extra).joinToString("\n") + "\n"

    fun savePending(file: File) {
        val p = pending ?: return
        val raw = p.raw
        if (raw != null) {                                       // leitura raw do NES: PRG e CHR em arquivos separados, sem o cabeçalho iNES
            val base = file.path.substringBeforeLast('.', file.path)
            File("$base.prg").writeBytes(raw.prg)
            if (raw.chr.isNotEmpty()) File("$base.chr").writeBytes(raw.chr)
            if (saveReport) File("$base.prg.txt").writeText(p.report)
            say("${t(S.SAVED_TO)} $base.prg" + (if (raw.chr.isNotEmpty()) ", $base.chr" else ""))
            pending = null
            return
        }
        file.writeBytes(p.data)
        if (saveReport) File(file.path + ".txt").writeText(p.report)
        say("${t(S.SAVED_TO)} $file")
        pending = null
    }

    fun offerSave(p: Pending) {
        pending = p
        val f = deps.pickSave(t(S.CHOOSE_FILE), p.defaultName)
        if (f != null) savePending(f)          // se cancelar, a leitura continua na memória, com o botão "Salvar como..."
    }

    // ---- placa escolhida (D162): confere o firmware, grava o perfil e, se faltar suporte, pede confirmação para gravar o firmware certo
    fun reasonText(r: Reason): String = when (r.code) {
        "no_response" -> t(S.BOARD_R_NO_RESPONSE)
        "missing_systems" -> f(S.BOARD_R_MISSING_SYSTEMS, r.params["systems"] ?: "")
        "no_board" -> t(S.BOARD_R_NO_BOARD)
        "no_image" -> t(S.BOARD_R_NO_IMAGE)
        "not_newer" -> t(S.BOARD_R_NOT_NEWER)
        else -> t(S.BOARD_R_SET_PROFILE)
    }
    fun reasonsText(rs: List<Reason>) = rs.joinToString("; ") { reasonText(it) }

    /** Roda o plano da placa escolhida. `c`/`i` nulos = o Arduino não respondeu. Devolve true se a conexão pode seguir. */
    suspend fun applyBoard(c: OscrClient?, i: DeviceInfo?): Boolean {
        val profile = try { BoardPlanner.resolve(boardSpec) } catch (e: BoardException) { say(t(S.ERR_PREFIX) + ": " + e.message); return i != null }
        val images = withContext(Dispatchers.IO) { deps.images() }
        val st = if (c != null && i != null && i.boardProfile) withContext(Dispatchers.IO) { try { c.board() } catch (e: DeviceError) { null } } else null
        val plan = BoardPlanner.plan(profile, i, st, images)
        when (plan.action) {
            BoardAction.NONE -> if (i != null) say(f(S.BOARD_OK, profile.label, i.firmware))
            BoardAction.SET_PROFILE -> {
                val ci = c!!
                withContext(Dispatchers.IO) { ci.board(Board.SET, plan.profileFlags) }
                val ni = withContext(Dispatchers.IO) { ci.info() }
                info = ni; voltSt = if (ni.voltageSelect) withContext(Dispatchers.IO) { ci.voltage(Volt.STATUS) } else null
                say(f(S.BOARD_PROFILE_SET, profile.label))
            }
            BoardAction.FLASH -> { boardReq = BoardRequest(profile, plan, port, reasonsText(plan.reasons)); return i != null }
            BoardAction.UNSUPPORTED -> say(t(S.ERR_PREFIX) + ": " + f(S.BOARD_UNSUPPORTED, profile.label, reasonsText(plan.reasons)))
        }
        return i != null
    }

    /** Confirmado: solta a porta, grava a imagem, espera o Arduino reiniciar e confere de novo (grava o perfil se preciso). */
    fun actBoardConfirmed(req: BoardRequest) {
        run(S.STAGE_FLASHING_FW, needsCart = false) {
            val img = req.plan.image ?: return@run
            val exe = try { deps.findAvrdude() } catch (e: FirmwareException) { say(t(S.ERR_PREFIX) + ": " + t(S.FW_NO_AVRDUDE)); return@run }
            dropConnection(null)
            val (code, err) = withContext(Dispatchers.IO) {
                deps.flash(FirmwareFlash.command(exe, req.port, img.hex, true)) { label, pct -> stage = if (label == "writing") S.STAGE_FLASHING_FW else S.STAGE_VERIFYING_FW; progress = pct / 100f }
            }
            if (code != 0) { say(t(S.ERR_PREFIX) + ": " + f(S.FW_FAILED, err.ifEmpty { "código $code" })); return@run }
            enter(S.STAGE_BOARD)
            var opened: Triple<Transport, OscrClient, DeviceInfo>? = null
            for (attempt in 1..12) {                                              // o Mega reinicia: a porta some por um instante
                delay(1000)
                var x: Transport? = null
                try { opened = withContext(Dispatchers.IO) { val tx = deps.open(req.port, 1_000_000); x = tx; val cl = OscrClient(tx, 500); Triple(tx, cl, infoAfterBoot(tx, cl)) }; break }
                catch (e: Exception) { x?.close() }
            }
            val got = opened
            if (got == null) { say(t(S.ERR_PREFIX) + ": " + t(S.BOARD_FLASH_NO_ANSWER)); return@run }
            val (tx, cl, ni) = got
            transport = tx; client = cl; info = ni; baud = 1_000_000
            val st = if (ni.boardProfile) withContext(Dispatchers.IO) { try { cl.board() } catch (e: DeviceError) { null } } else null
            val again = BoardPlanner.plan(req.profile, ni, st, deps.images())
            when (again.action) {
                BoardAction.FLASH, BoardAction.UNSUPPORTED -> say(t(S.ERR_PREFIX) + ": " + f(S.BOARD_STILL_MISSING, req.profile.label, reasonsText(again.reasons)))
                BoardAction.SET_PROFILE -> {
                    withContext(Dispatchers.IO) { cl.board(Board.SET, again.profileFlags) }
                    val ni2 = withContext(Dispatchers.IO) { cl.info() }
                    info = ni2; voltSt = if (ni2.voltageSelect) withContext(Dispatchers.IO) { cl.voltage(Volt.STATUS) } else null
                    say(f(S.BOARD_PROFILE_SET, req.profile.label))
                }
                BoardAction.NONE -> { voltSt = if (ni.voltageSelect) withContext(Dispatchers.IO) { cl.voltage(Volt.STATUS) } else null; say(f(S.BOARD_OK, req.profile.label, ni.firmware)) }
            }
        }
    }

    // ---- ações
    fun actConnect() {
        run(S.STAGE_IDLE) {
            val order = listOf(baud) + Proto.BAUDS.filter { it != baud }
            var last: Exception? = null
            for (b in order) {
                var tr: Transport? = null
                try {
                    val (tr2, c, i) = withContext(Dispatchers.IO) {
                        val x = deps.open(port, b); tr = x
                        val cl = OscrClient(x, 500)
                        Triple(x, cl, infoAfterBoot(x, cl))
                    }
                    if (b != baud) { say(f(S.BAUD_FALLBACK, baud, b)); baud = b }
                    transport = tr2; client = c; info = i
                    voltSt = if (i.voltageSelect) withContext(Dispatchers.IO) { c.voltage(Volt.STATUS) } else null
                    Prefs.port = port; Prefs.baud = baud; Prefs.firstRunDone = true; firstRun = false
                    say("${t(S.CONNECTED)}: ${t(S.DEVICE_INFO)} ${i.firmware}" + if (i.mock) " — ${t(S.MOCK_MODE)}" else "")
                    if (boardSpec.isNotEmpty()) applyBoard(c, i)
                    return@run
                } catch (e: TimeoutError) { last = e; tr?.close() }
                catch (e: Exception) { tr?.close(); throw e }
            }
            if (boardSpec.isNotEmpty()) { applyBoard(null, null); return@run }     // sem resposta: a placa escolhida pode mandar gravar o firmware (diálogo) ou explicar por que não dá
            throw last ?: TimeoutError()
        }
    }

    /** Firmware do Arduino (D131): confere o .hex e o avrdude e pede a confirmação. */
    fun actFwAsk() {
        if (port.isEmpty()) { say(t(S.ERR_PREFIX) + ": " + t(S.FW_NO_PORT)); return }
        try { fwReq = FirmwareRequest(deps.findHex(fwHex?.path), deps.findAvrdude(), port) }
        catch (e: FirmwareException) { say(t(S.ERR_PREFIX) + ": " + t(if (e.kind == "no_avrdude") S.FW_NO_AVRDUDE else S.FW_NO_HEX)) }
    }

    /** Fecha a conexão (a porta precisa estar livre) e roda o avrdude; o Mega reinicia no fim, então não reconecta sozinho. */
    fun actFwConfirmed(req: FirmwareRequest) {
        run(S.STAGE_FLASHING_FW, needsCart = false) {
            dropConnection(null)
            val (code, err) = withContext(Dispatchers.IO) {
                deps.flash(FirmwareFlash.command(req.exe, req.port, req.hex, true)) { label, pct ->
                    stage = if (label == "writing") S.STAGE_FLASHING_FW else S.STAGE_VERIFYING_FW; progress = pct / 100f
                }
            }
            say(if (code == 0) f(S.FW_DONE, req.port) else t(S.ERR_PREFIX) + ": " + f(S.FW_FAILED, err.ifEmpty { "código $code" }))
        }
    }

    /** Seletor de tensão (D138): escolhe 3,3 V (`volt` = 3) ou 5 V (`volt` = 5). O firmware solta os pinos, troca e espera o rail assentar; o 5V não é cortado. */
    fun actVoltage(volt: Int) {
        val c = client ?: return
        run(S.STAGE_VOLT, needsCart = false) {
            voltSt = withContext(Dispatchers.IO) { c.voltage(if (volt == 3) Volt.V3V3 else Volt.V5V) }
            say(t(if (volt == 3) S.VOLT_DONE_3V3 else S.VOLT_DONE_5V))
        }
    }

    fun describeRomImage(e: RomImageException): String = when (e.problem) {
        RomImageProblem.TRUNCATED_HEADER -> t(S.RIMG_TRUNCATED)
        RomImageProblem.TRAINER -> t(S.RIMG_TRAINER)
        RomImageProblem.SIZE_MISMATCH -> f(S.RIMG_SIZE, e.a, e.b, e.c)
        RomImageProblem.NEEDS_HEADER -> t(S.RIMG_NEEDS_HEADER)
        RomImageProblem.RAW_SIZE -> t(S.RIMG_RAW)
        RomImageProblem.CHIP_UNKNOWN -> t(S.RIMG_CHIP)
        RomImageProblem.SNES_SIZE -> t(S.RIMG_SNES_SIZE)
        RomImageProblem.SNES_TOO_BIG -> f(S.RIMG_SNES_TOO_BIG, e.a)
        RomImageProblem.SNES_NO_FIT -> f(S.RIMG_SNES_NO_FIT, e.a, e.b)
        RomImageProblem.SNES_CAPACITY -> t(S.RIMG_SNES_CAPACITY)
        RomImageProblem.SNES_NEEDS_CHIP -> t(S.RIMG_SNES_NEEDS_CHIP)
        RomImageProblem.FP_BUS -> t(S.RIMG_FP_BUS)
        RomImageProblem.FP_KB -> t(S.RIMG_FP_KB)
        RomImageProblem.FP_NEEDS_TYPE -> t(S.RIMG_FP_NEEDS_TYPE)
        RomImageProblem.FP_SIZE -> t(S.RIMG_FP_SIZE)
        RomImageProblem.FP_NO_FIT -> f(S.RIMG_FP_NO_FIT, e.a, e.b)
        RomImageProblem.FP_PADDED_NO_FIT -> f(S.RIMG_FP_PADDED, e.a, e.b)
        RomImageProblem.FP_DETECT_ONLY -> t(S.RIMG_FP_DETECT_ONLY)
        RomImageProblem.FP_MD_OPTIONS -> t(S.RIMG_FP_MD_OPTIONS)
        RomImageProblem.GB_SIZE -> t(S.RIMG_GB_SIZE)
        RomImageProblem.GB_TOO_BIG -> f(S.RIMG_GB_TOO_BIG, e.a)
        RomImageProblem.GB_ORANGE -> t(S.RIMG_GB_ORANGE)
        RomImageProblem.GB_ACC_SIZE -> f(S.RIMG_GB_ACC_SIZE, e.a, e.b)
        RomImageProblem.SNES_ACC_SIZE -> f(S.RIMG_SNES_ACC_SIZE, e.a / 1024)
        RomImageProblem.GB_NEEDS_CHIP -> t(S.RIMG_GB_NEEDS_CHIP)
        RomImageProblem.GBA_BLOCK -> t(S.RIMG_GBA_BLOCK)
        RomImageProblem.GBA_SIZE -> t(S.RIMG_GBA_SIZE)
        RomImageProblem.WW_SIZE -> t(S.RIMG_WW_SIZE)
        RomImageProblem.WW_TOO_BIG -> f(S.RIMG_WW_TOO_BIG, e.a)
        RomImageProblem.WW_NO_OS -> t(S.RIMG_WW_NO_OS)
        RomImageProblem.PCE_SIZE -> t(S.RIMG_PCE_SIZE)
        RomImageProblem.PCE_TOO_BIG -> f(S.RIMG_PCE_TOO_BIG, e.a)
        RomImageProblem.ACAN_SIZE -> t(S.RIMG_ACAN_SIZE)
        RomImageProblem.ACAN_TOO_BIG -> f(S.RIMG_ACAN_TOO_BIG, e.a)
        RomImageProblem.CPS3_SIZE -> t(S.RIMG_CPS3_SIZE)
        RomImageProblem.CPS3_TOO_BIG -> f(S.RIMG_CPS3_TOO_BIG, e.a)
        RomImageProblem.GBA_TOO_BIG -> f(S.RIMG_GBA_TOO_BIG, e.a, e.b)
        RomImageProblem.GS_SIZE -> t(S.RIMG_GS_SIZE)
        RomImageProblem.GS_TOO_BIG -> f(S.RIMG_GS_TOO_BIG, e.a)
        RomImageProblem.XP_SIZE -> t(S.RIMG_XP_SIZE)
        RomImageProblem.N64_HEADER -> t(S.RIMG_N64_HEADER)
        RomImageProblem.N64_SIZE -> t(S.RIMG_N64_SIZE)
        RomImageProblem.N64_TOO_BIG -> f(S.RIMG_N64_TOO_BIG, e.a)
        RomImageProblem.MD_SIZE -> t(S.RIMG_MD_SIZE)
        RomImageProblem.MD_TOO_BIG -> f(S.RIMG_MD_TOO_BIG, e.a)
        RomImageProblem.MD_SMD -> t(S.RIMG_MD_SMD)
        RomImageProblem.SNES_LAYOUT -> t(S.RIMG_SNES_LAYOUT)
        RomImageProblem.SNES_BAD_LAYOUT -> f(S.RIMG_SNES_BAD_LAYOUT, e.a)
        RomImageProblem.SNES_CAPACITY_FIXED -> t(S.RIMG_SNES_CAPACITY_FIXED)
        RomImageProblem.GEN_TYPE -> t(S.RIMG_GEN_TYPE)
        RomImageProblem.GEN_MB -> t(S.RIMG_GEN_MB)
        RomImageProblem.GEN_NO_FIT -> f(S.RIMG_GEN_NO_FIT, e.a, e.b)
        RomImageProblem.GEN_NEEDS_SECTOR -> t(S.RIMG_GEN_NEEDS_SECTOR)
        RomImageProblem.GEN_SECTOR -> t(S.RIMG_GEN_SECTOR)
        RomImageProblem.GEN_BUFFER -> t(S.RIMG_GEN_BUFFER)
        RomImageProblem.GEN_PADDED_NO_FIT -> f(S.RIMG_GEN_PADDED, e.a, e.b)
        RomImageProblem.MIRROR_CHIP -> t(S.RIMG_MIRROR_CHIP)
        RomImageProblem.MIRROR_FILL -> t(S.RIMG_MIRROR_FILL)
        RomImageProblem.MIRROR_SIZE -> f(S.RIMG_MIRROR_SIZE, e.a, e.b)
    }

    // ---- programador de flash genérico (sistema 7)
    fun fpJob(needType: Boolean = false, detect: Boolean = false): FlashJob? = try {
        if (fpBus == "md") FlashProg.params(fpBus, null, null, null, null, needType, detect)      // o chip do cartucho é reconhecido pelo ID: sem tamanho nem tipo
        else FlashProg.params(fpBus, fpKb.toIntOrNull(), flashType.takeIf { fpBus == "8" || fpBus == "plcc32" }, sectorKb.toIntOrNull(), bufferBytes.toIntOrNull(), needType, detect)
    } catch (e: RomImageException) { say(t(S.ERR_PREFIX) + ": " + describeRomImage(e)); null }

    fun fpNeedFw(): Boolean { if (info?.flashProg != true) { say(t(S.ERR_PREFIX) + ": " + t(S.FP_NO_FW)); return false }; return true }

    fun actFpId() {
        val c = client ?: return
        val job = fpJob(detect = true) ?: return
        if (!fpNeedFw()) return
        val bus = fpBus; val l = lang
        val givenKb = fpKb.toIntOrNull().takeIf { bus != "eprom" && bus != "md" }
        run(S.STAGE_DETECTING) {
            val r = withContext(Dispatchers.IO) { c.detect(system, job.chip, job.prgKb, job.chrWord) }
            val rep = FlashIdReport.of(r, bus, givenKb, l)       // as mesmas linhas do `flash-id` da CLI (H-10)
            say((if (rep.ok) "" else t(S.ERR_PREFIX) + ": ") + rep.lines.joinToString("\n"))
        }
    }

    fun actFpRead() {
        val c = client ?: return
        val job = fpJob() ?: return
        if (!fpNeedFw()) return
        run(S.STAGE_READING_ROM) {
            val res = withContext(Dispatchers.IO) { c.dumpRom(system, 0, job.chip, job.prgKb, job.chrWord, ticker()) }
            say("CRC32 ${res.crcHex} — ${t(S.RESULT_SIZE)} ${res.data.size} ${t(S.BYTES)}")
            offerSave(Pending(res.data, "flash_${fpBus}_${job.prgKb}kb.bin", "flash", reportText("flash", res.crcHex, res.data.size, emptyList())))
        }
    }

    fun actFpBlank() {
        val c = client ?: return
        val job = fpJob() ?: return
        if (!fpNeedFw()) return
        run(S.STAGE_CHECKING_BLANK) {
            val res = withContext(Dispatchers.IO) { c.dumpRom(system, 0, job.chip, job.prgKb, job.chrWord, ticker()) }
            val first = res.data.indexOfFirst { it != 0xFF.toByte() }
            say(if (first < 0) t(S.FP_BLANK_YES) else t(S.ERR_PREFIX) + ": " + f(S.FP_BLANK_NO, first))
        }
    }

    fun actFpEraseAsk() {
        if (fpBus == "eprom") { say(t(S.ERR_PREFIX) + ": " + t(S.FP_EPROM_NO_ERASE)); return }
        val job = fpJob(needType = true) ?: return
        if (!fpNeedFw()) return
        fpReq = FlashRequest(null, job)
    }

    fun actFpWriteChoose() {
        val job0 = fpJob(needType = true) ?: return
        if (!fpNeedFw()) return
        val file = deps.pickOpen(t(S.CHOOSE_FILE)) ?: return
        try {
            val job = FlashProg.split(file.readBytes(), fpBus, job0.prgKb.takeIf { fpBus != "eprom" }, flashType.takeIf { fpBus == "8" || fpBus == "plcc32" }, sectorKb.toIntOrNull(), bufferBytes.toIntOrNull())
            fpReq = FlashRequest(file, job)
        } catch (e: RomImageException) { say(t(S.ERR_PREFIX) + ": " + describeRomImage(e)) }
    }

    fun actFpConfirmed(req: FlashRequest) {
        val c = client ?: return
        val job = req.job
        if (req.file == null) {
            run(S.STAGE_ERASING) {
                withContext(Dispatchers.IO) { c.erase(system, job.chip, job.prgKb, job.chrWord) }
                say(t(S.FP_ERASED))
            }
            return
        }
        run(S.STAGE_WRITING_ROM) {
            val crc = withContext(Dispatchers.IO) { c.writeRom(system, job.body, job.chip, job.prgKb, job.chrWord, Proto.DEFAULT_BLOCK, ticker()) }
            say("${t(S.ROM_WRITTEN)}: ${job.rom.size} ${t(S.BYTES)}, CRC32 ${(crc.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')}")
            if (verifyRom) {
                enter(S.STAGE_VERIFYING_ROM)
                val back = withContext(Dispatchers.IO) { c.dumpRom(system, 0, job.chip, job.prgKb, job.chrWord, ticker(job.rom.size)).data }
                val n = job.rom.size
                val diff = (0 until minOf(back.size, n)).firstOrNull { back[it] != job.rom[it] } ?: (if (back.size >= n) null else back.size)
                say(if (diff == null) f(S.ROM_VERIFY_OK, back.size, "") else t(S.ERR_PREFIX) + ": " + f(S.ROM_VERIFY_BAD, diff, "", ""))
            } else say(t(S.ROM_VERIFY_HINT))
        }
    }

    /** N64 (D158): tamanho da ROM (MB) e tipo de save. Os campos valem; se estiverem em 0, o CRC1 do cabeçalho na base do projeto. null = faltou informação (a mensagem já foi dita). */
    suspend fun n64Resolve(c: OscrClient, needSize: Boolean, needSave: Boolean): Pair<Int, Int>? {
        var mb = prgN; var st = mapN
        if ((needSize && mb == 0) || (needSave && st == 0)) {
            val inf = withContext(Dispatchers.IO) { N64.info(c.detect(CartSystem.N64), N64Games.byCrc1) }
            val g = inf.game
            if (needSize && mb == 0) {
                mb = g?.sizeMb ?: 0
                if (mb == 0) { say(t(S.ERR_PREFIX) + ": " + f(S.N64_NEED_SIZE, inf.crc1Hex ?: "?")); return null }
                prgKb = mb.toString()
            }
            if (needSave && st == 0) {
                if (g == null) { say(t(S.ERR_PREFIX) + ": " + f(S.N64_NEED_SAVE, inf.crc1Hex ?: "?")); return null }
                if (g.saveType == 0) { say(t(S.ERR_PREFIX) + ": " + t(S.N64_NO_SAVE)); return null }
                st = g.saveType; mapper = st.toString()
            }
            if (g != null && inf.ambiguous) say(f(S.N64_AMBIGUOUS, inf.others + 1))
        }
        if (needSize && !N64.sizeValid(mb)) { say(t(S.ERR_PREFIX) + ": " + f(S.N64_RANGE, N64.MIN_MB, N64.MAX_MB)); return null }
        if (needSave && !N64.saveTypeValid(st)) { say(t(S.ERR_PREFIX) + ": " + t(S.N64_SAVE_HINT)); return null }
        return mb to st
    }

    /** P9 (D160): extrai as fotos de um save do Game Boy Camera (128 KB) para PNG, numa pasta ao lado do save. Não usa o dispositivo. */
    fun actGbCamera() {
        val file = deps.pickOpen(t(S.CHOOSE_FILE)) ?: return
        val scale = gbcScale.toIntOrNull() ?: 0
        if (scale !in 1..8) { say(t(S.ERR_PREFIX) + ": " + t(S.GBCAM_SCALE_RANGE)); return }
        scope.launch {
            try {
                val data = withContext(Dispatchers.IO) { file.readBytes() }
                val photos = try { GbCamera.extract(data) } catch (e: IllegalArgumentException) { say(t(S.ERR_PREFIX) + ": " + f(S.GBCAM_BAD_SIZE, data.size)); return@launch }
                val dir = File(file.parentFile, file.nameWithoutExtension)
                val n = withContext(Dispatchers.IO) {
                    dir.mkdirs()
                    var count = 0
                    for (p in photos) {
                        if (p.deleted || p.empty) continue
                        File(dir, p.name + ".png").writeBytes(GbCameraPng.encode(p.pixels, p.width, p.height, gbcPalette, scale)); count++
                    }
                    count
                }
                say(f(S.GBCAM_DONE, n, dir.path))
            } catch (e: Exception) { say(t(S.ERR_PREFIX) + ": " + (e.message ?: e.toString())) }
        }
    }

    /** P5 (D160): descobre o sistema do cartucho só com leituras (N64, GBA, GB, Mega Drive, SNES, Master System e, por último, NES) e escolhe o sistema na lista. */
    fun actAutoDetect() {
        val c = client ?: return
        val ids = autoCandidates(info?.supportedIds(), boardSpec)       // só os sistemas da placa escolhida (D321)
        run(S.STAGE_DETECTING) {
            val auto = withContext(Dispatchers.IO) { autoDetect(c, ids) }
            if (auto == null) { say(t(S.AUTO_NONE)); return@run }
            val found = auto.system
            system = found; planned = null; prgKb = "0"; chrKb = "0"; ramKb = "0"; mapper = "0"; Prefs.system = found.name
            say(f(S.AUTO_FOUND, found.name))
            if (auto.weak) say(t(S.AUTO_WEAK))                         // Mega Drive sem "SEGA" foi o único candidato (H-11)
        }
    }

    fun actDetect() {
        if (planned != null) return
        if (isFlash) { actFpId(); return }
        val c = client ?: return
        if (system == CartSystem.GBSMART) {                            // D249: o Game Menu do OSCR, um DETECT por índice
            run(S.STAGE_DETECTING) {
                val games = withContext(Dispatchers.IO) { GbSmart.listGames { n -> c.detect(system, n, 0, 0) } }
                if (games == null) { gbsGames = emptyList(); say(t(S.CART_NONE)); return@run }
                gbsGames = games
                say(f(S.GBS_LIST, games.size))
                games.forEach { g -> say("${g.index}: ${g.title.ifEmpty { "?" }} — ${t(S.ROM_LABEL)}: ${g.romSize}, ${t(S.SAVE_LABEL)}: ${g.saveSize}" + if (g.headerOk) "" else " (${t(S.CART_BAD_HEADER)})") }
                if (mapN != GbSmart.WHOLE && games.none { it.index == mapN }) mapper = if (games.isEmpty()) GbSmart.WHOLE.toString() else "0"
            }
            return
        }
        run(S.STAGE_DETECTING) {
            val r = withContext(Dispatchers.IO) { c.detect(system, 0, 0, snesTypeArg()) }
            val st = when (r.status) { 0 -> S.CART_FOUND; 1 -> S.CART_NONE; 2 -> S.CART_UNSUPPORTED; 4 -> S.CART_BAD_HEADER; else -> S.CART_HW_ERROR }
            val n64 = if (system == CartSystem.N64 && r.status == 0) N64.info(r, N64Games.byCrc1) else null
            if (r.status == 0) detectedNames[system] = n64?.let { it.game?.name ?: it.header.title } ?: r.name
            if (n64 != null) {                                        // o cabeçalho do N64 não diz o tamanho nem o save: vêm da base pelo CRC1 (D158)
                val g = n64.game
                say(t(st) + " — ${t(S.TITLE_LABEL)}: ${(g?.name ?: n64.header.title).ifEmpty { "?" }}, CRC1 ${n64.crc1Hex}, ${n64.header.gameId}")
                if (g != null) {
                    prgKb = g.sizeMb.toString(); mapper = g.saveType.toString()
                    say(f(S.N64_FOUND, g.sizeMb, N64.SAVE_LABEL[g.saveType] ?: "?"))
                    if (n64.ambiguous) say(f(S.N64_AMBIGUOUS, n64.others + 1))
                } else say(t(S.N64_NOT_FOUND))
                return@run
            }
            say(t(st) + if (r.status == 0) " — ${t(S.TITLE_LABEL)}: ${r.name.ifEmpty { "?" }}, ${t(S.ROM_LABEL)}: ${r.romSize}, ${t(S.SAVE_LABEL)}: ${r.saveSize}" else "")
        }
    }

    fun detectStatusText(st: Int) = t(when (st) { 1 -> S.CART_NONE; 3 -> S.CART_HW_ERROR; else -> S.CART_BAD_HEADER })

    /** `force` = o usuário confirmou a leitura depois do aviso do `DETECT` (H-8). */
    fun actDumpRom(force: Boolean = false) {
        if (planned != null) return
        if (accGpc) { say(t(S.ERR_PREFIX) + ": " + t(S.ACC_GPC_IS_SAVE)); return }
        if (isFlash) { actFpRead(); return }
        val c = client ?: return
        if (problem != null) { say(describeProblem(lang, problem)); return }
        run(S.STAGE_READING_ROM) {
            if (!force && !accSufami && !(system == CartSystem.GB && mapN != 0)) {     // H-8: os slots dividem o barramento; um SNES no slot dele saía como .md. Sufami Turbo e acessórios do GB não têm o cabeçalho do sistema
                val pre = withContext(Dispatchers.IO) {
                    try { c.detect(system, if (system == CartSystem.GBSMART || system == CartSystem.GBMEM) mapN else 0, 0, snesTypeArg()) }
                    catch (e: Exception) { if (e is DeviceError || e is ProtocolError || e is TimeoutError) null else throw e }
                }
                if (pre != null && detectSuspect(pre.status)) {
                    say(f(S.DUMP_ASK_TITLE, system.name) + ": " + detectStatusText(pre.status))
                    dumpAsk = pre.status
                    return@run
                }
            }
            val n64 = if (system == CartSystem.N64) (n64Resolve(c, true, false) ?: return@run) else null
            val prgUse = n64?.first ?: prgN
            val r369 = isGba && read369
            val mapUse = if (r369) Gba369.code(block369.toIntOrNull() ?: 0) else if (system == CartSystem.JAGUAR) (if (jagMemRom) 1 else 0) else mapN
            val prgUse2 = if (r369) (size369.toIntOrNull() ?: 0) else prgUse
            val thirdUse = if (system == CartSystem.SNES) snesTypeSel else chrN
            val est = withContext(Dispatchers.IO) { c.estimateSize(system, false, mapUse, prgUse2, thirdUse, if (system == CartSystem.N64) prgUse2.toLong() shl 20 else 0L) }     // barra com o tamanho do DETECT (D199)
            val res = withContext(Dispatchers.IO) { c.dumpRom(system, 0, mapUse, prgUse2, thirdUse, ticker(), est) }
            val extra = mutableListOf<String>()
            if (readTwice) {
                say("2/2")
                val res2 = withContext(Dispatchers.IO) { c.dumpRom(system, 0, mapUse, prgUse2, thirdUse, ticker(), est) }
                if (res2.data.contentEquals(res.data)) { val m = "${t(S.TWICE_OK)} (CRC32 ${res.crcHex})"; say(m); extra += m }
                else {
                    val (n, first) = diffSummary(res.data, res2.data)
                    val m = "${t(S.TWICE_BAD)}: $n ${t(S.BYTES)}, 0x${first.toString(16)} (CRC32 ${res.crcHex} / ${res2.crcHex})"
                    say(t(S.ERR_PREFIX) + ": " + m); extra += m
                }
            }
            val chk = if (accSufami) verifyRom(CartSystem.MOCK, ByteArray(0)) else verifyRom(if (system == CartSystem.GBSMART && mapN != GbSmart.WHOLE) CartSystem.GB else system, res.data)      // o cabeçalho do Sufami Turbo não é o do SNES; um jogo do GB Smart é uma ROM de GB
            if (chk.status == CheckStatus.OK) { val m = "${t(S.CHECKSUM_OK)} (${chk.name} ${chk.hex(chk.expected)})"; say(m); extra += m }
            else if (chk.status == CheckStatus.MISMATCH) { val m = "${t(S.CHECKSUM_BAD)}: ${chk.hex(chk.expected)} / ${chk.hex(chk.computed)}"; say(m); extra += m }
            if (system == CartSystem.GBA && !r369) {                    // o 369-in-1 tem vários jogos: sem tipo de save pela base nem pela ROM
                val known = GbaSaveDb.lookup(res.data)                  // P2 (D160): o SHA-1 do cabeçalho acha o save na base do FlashGBX
                if (known != null) gbaType = known.saveType.toString()   // só preenche o campo: o usuário confere antes de ler ou gravar o save
                val h = if (known != null) null else gbaSaveHint(res.data)
                val m = if (known != null) f(S.GBA_SAVE_DB, known.name, known.label, known.saveSize, known.saveType)
                else if (h != null) "${t(S.GBA_SAVE_IN_ROM)}: ${h.tag}, ${h.label} → ${t(S.GBA_SAVE_TYPE)}: ${h.type}" else t(S.GBA_SAVE_NONE)
                say(m); extra += m
            }
            val ext = if (accSufami) Proto.snesAccExt(Proto.SNES_ACCESSORIES.entries.first { it.value == snesTypeSel }.key) else if ((system == CartSystem.GB || system == CartSystem.GBSMART && mapN != GbSmart.WHOLE) && res.data.size > 0x143 && (res.data[0x143].toInt() and 0x80) != 0) ".gbc" else if (system == CartSystem.GBMEM && mapN == GbMem.MAPPER_MAP) ".map" else system.ext
            if (system == CartSystem.GBMEM && mapN == GbMem.MAPPER_MAP) {      // D250: o mapeamento escondido
                GbMem.parseMap(res.data)?.let { m -> val s = if (m["blank"] == true) t(S.GBM_BLANK) else f(S.GBM_MAP_INFO, m["num_games"] ?: 0, m["title"] ?: "", m["timestamp"] ?: "", m["kiosk_id"] ?: ""); say(s); extra += s }
            } else if (system == CartSystem.GBMEM) {                          // D250: os jogos do menu, no PC
                if (GbMem.isBlank(res.data)) { val s = t(S.GBM_BLANK); say(s); extra += s }
                else {
                    val games = GbMem.parseMenu(res.data)
                    val s = f(S.GBM_GAMES, GbMem.menuKind(res.data) ?: "-", games.size); say(s); extra += s
                    games.forEach { g -> val l = "${g.index}: ${g.title} — ${g.size} ${t(S.BYTES)} @0x${g.offset.toString(16).uppercase()}, CRC32 ${g.crc32}"; say(l); extra += l }
                }
            }
            val game = db?.identify(system, res.data)
            if (db != null) {
                val m = if (game != null) "${t(S.GAME_LABEL)}: ${game.entry.name} (${game.entry.source})" else t(S.GAME_NOT_FOUND)
                say(m); extra += m
            }
            val title = game?.entry?.name ?: detectedNames[system].orEmpty()
            val hashes = Hashes.of(res.data)
            say("CRC32 ${res.crcHex} — ${t(S.RESULT_SIZE)} ${res.data.size} ${t(S.BYTES)}")
            say("SHA-1 ${hashes.sha1} — MD5 ${hashes.md5}")
            val report = reportText(title, res.crcHex, res.data.size, extra, hashes)
            val raw = if (nesRaw && (system == CartSystem.NES || system == CartSystem.FAMICOM)) splitInesRaw(res.data) else null
            if (nesRaw && raw == null && (system == CartSystem.NES || system == CartSystem.FAMICOM)) say(t(S.ERR_PREFIX) + ": " + t(S.NES_RAW_FAIL))
            offerSave(Pending(res.data, safeName(title, "rom_${system.name.lowercase()}") + (if (raw != null) ".prg" else ext), if (raw != null) "PRG + CHR" else "ROM", report, raw))
        }
    }

    fun actReadSave() {
        if (planned != null) return
        val c = client ?: return
        if (accSufami) { say(t(S.ERR_PREFIX) + ": " + t(S.ACC_SUFAMI_IS_ROM)); return }
        if (ramProblem != null) { say(describeProblem(lang, ramProblem)); return }
        run(S.STAGE_READING_SAVE) {
            val mapUse = if (system == CartSystem.N64) (n64Resolve(c, false, true)?.second ?: return@run) else mapperArg()
            val estSave = withContext(Dispatchers.IO) { c.estimateSize(system, true, mapUse, ramArg(), snesTypeArg()) }
            val res = withContext(Dispatchers.IO) { c.readSave(system, 0, mapUse, ramArg(), ticker(), snesTypeArg(), estSave) }
            val hashes = Hashes.of(res.data)
            say("CRC32 ${res.crcHex} — ${t(S.RESULT_SIZE)} ${res.data.size} ${t(S.BYTES)}")
            say("SHA-1 ${hashes.sha1} — MD5 ${hashes.md5}")
            val title = detectedNames[system].orEmpty()
            offerSave(Pending(res.data, safeName(title, if (accGpc) "save_snes_" + Proto.SNES_ACCESSORIES.entries.first { it.value == snesTypeSel }.key.replace('-', '_') else "save_${system.name.lowercase()}") + (if (accGpc) ".bin" else ".sav"), "save", reportText(title, res.crcHex, res.data.size, emptyList(), hashes)))
        }
    }

    fun actWriteChoose() {
        if (planned != null) return
        if (ramProblem != null) { say(describeProblem(lang, ramProblem)); return }
        if (accSufami) { say(t(S.ERR_PREFIX) + ": " + t(S.ACC_SUFAMI_IS_ROM)); return }
        val file = deps.pickOpen(t(S.CHOOSE_FILE)) ?: return
        if (accGpc) { val want = Proto.SNES_SAVE_ACCESSORIES.getValue(Proto.SNES_ACCESSORIES.entries.first { it.value == snesTypeSel }.key); if (file.length() != want.toLong()) { say(t(S.ERR_PREFIX) + ": " + f(S.ACC_GPC_SIZE, file.length(), want)); return } }
        writeReq = WriteRequest(file, file.readBytes())
    }

    /** Abre um arquivo de ROM no diálogo de dados (nome, capa, base e cabeçalho); não usa o dispositivo. */
    fun actHeaderOpen() {
        val file = deps.pickOpen(t(S.CHOOSE_FILE)) ?: return
        try {
            if (file.length() > HEADER_MAX_BYTES) throw HeaderError("no_header")
            headerEdit = HeaderEdit(file, file.readBytes())
        } catch (e: HeaderError) { say(t(S.ERR_PREFIX) + ": " + describeHeaderError(lang, e))
        } catch (e: java.io.IOException) { say(t(S.ERR_PREFIX) + ": " + (e.message ?: e.toString())) }
    }

    fun actWriteConfirmed(req: WriteRequest) {
        val c = client ?: return
        slowNote = system == CartSystem.GBA || system == CartSystem.MD
        run(S.STAGE_WRITING_SAVE) {
            val mapUse = if (system == CartSystem.N64) (n64Resolve(c, false, true)?.second ?: return@run) else mapperArg()
            if (backupFirst) {                                   // lê o save atual e guarda uma cópia ANTES de sobrescrever
                enter(S.BACKUP_SAVED)
                val cur = withContext(Dispatchers.IO) { c.readSave(system, 0, mapUse, ramArg(), ticker(), snesTypeArg()) }
                val dir = File(System.getProperty("user.home"), "oscr_backups").also { it.mkdirs() }
                val bf = File(dir, "${system.name.lowercase()}_${SimpleDateFormat("yyyyMMdd-HHmmss").format(Date())}.sav")
                bf.writeBytes(cur.data)
                say("${t(S.BACKUP_SAVED)}: $bf — CRC32 ${cur.crcHex}")
                enter(S.STAGE_WRITING_SAVE)
            }
            val (wBlock, wTimeout) = Proto.saveWriteTiming(system.id, mapUse, 0)     // Leapster: EEPROM lenta (D278)
            val crc = withContext(Dispatchers.IO) { c.writeSave(system, req.data, wBlock, mapUse, ramArg(), ticker(), snesTypeArg(), wTimeout) }
            say("${t(S.DONE)}: ${req.data.size} ${t(S.BYTES)}, CRC32 ${(crc.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')}")
            if (verifySave) {                                    // o WRITE_SAVE não relê: lê o save de volta e compara
                enter(S.STAGE_VERIFYING_SAVE)
                val v = withContext(Dispatchers.IO) { verifySaveWritten(c, system, req.data, mapUse, ramArg(), ticker(req.data.size), snesTypeArg()) }
                fun hex(x: Int) = (x.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')
                say(if (v.ok) f(S.SAVE_VERIFY_OK, v.readBytes, hex(v.readCrc)) else t(S.ERR_PREFIX) + ": " + f(S.SAVE_VERIFY_BAD, v.firstDiff ?: 0, hex(v.readCrc), hex(v.expectedCrc)))
            }
        }
    }

    /** Aviso do limite de 2 MiB dos cartuchos KY / FlashKit (S29GL): identifica o chip (o mesmo que a gravação faria) e devolve o texto, ou null. */
    suspend fun mdBoardLimitWarning(bytes: Int): String? {
        val c = client ?: return null
        val inf = info ?: return null
        return try {
            val chip = withContext(Dispatchers.IO) { identifyMdFlash(c, inf) } ?: return null
            val limit = chip.boardLimitBytes ?: return null
            if (bytes <= limit) null
            else f(if (chip.reachBytes > 0) S.MD_REACH_WARN else S.MD_LIMIT_WARN, if (bytes % (1 shl 20) == 0) (bytes shr 20).toString() else String.format(Locale.ROOT, "%.2f", bytes / 1048576.0), chip.chip ?: "", limit shr 20)
        } catch (e: Exception) { null }
    }

    /** SNES em automático (D317): mede a fiação do cartucho (só lê) e abre a confirmação com o resultado; com a flash vazia, usa o mapeamento do arquivo. */
    fun actSnesAutoWiring(file: File, img: RomImage) {
        val c = client ?: return
        run(S.STAGE_DETECTING) {
            val cart = withContext(Dispatchers.IO) { SnesWiring.probe(c, ticker()) }
            val wanted = SnesWiring.ofFile(img.rom ?: img.body)
            val found = if (cart == SnesWiring.BLANK) wanted else cart
            val chip = found?.chip
            if (chip == null) { say(t(S.ERR_PREFIX) + ": " + t(S.SNES_AUTO_FAILED)); return@run }
            val note = f(if (cart == SnesWiring.BLANK) S.SNES_AUTO_FILE else S.SNES_AUTO_CART, chip.label) +
                (if (wanted != null && wanted != found) "\n\n" + f(S.SNES_AUTO_MISMATCH, wanted.name, found.name) else "")
            say(note.replace("\n\n", " "))
            romReq = RomWriteRequest(file, chip, img, note)
        }
    }

    /** Game Boy em automático (D318): o firmware identifica a variante sem apagar nada e a confirmação mostra o resultado. */
    fun actGbAutoVariant(file: File, img: RomImage) {
        val c = client ?: return
        run(S.STAGE_IDENT_CHIP) {
            val r = withContext(Dispatchers.IO) { GbVariant.probe(c, img.body) }
            val chip = r.chip
            if (chip == null) { say(t(S.ERR_PREFIX) + ": " + t(if (r.oldFirmware) S.GB_AUTO_OLD_FW else S.RIMG_GB_NEEDS_CHIP)); return@run }
            val note = f(if (r.fromFile) S.GB_AUTO_FILE else S.GB_AUTO_CART, chip.label)
            say(note)
            try { romReq = RomWriteRequest(file, chip, RomImages.splitGb(img.body, chip), note) }       // o Orange FM só aceita 32 KB
            catch (e: RomImageException) { say(t(S.ERR_PREFIX) + ": " + describeRomImage(e)) }
        }
    }

    fun actRomWriteChoose() {
        if (planned != null || !canWriteRom) return
        val file = deps.pickOpen(t(S.CHOOSE_FILE)) ?: return
        try {
            val (chip, img) = RomImages.prepare(file.readBytes(), if (isMd) FlashChip.MD_FLASH else if (isGba) FlashChip.GBA_FLASH else if (isAcan) FlashChip.ACAN_FLASH else if (isPce) FlashChip.PCE_FLASH else if (isWs) FlashChip.WW_OS else if (isCps3) FlashChip.forSystem(CartSystem.CPS3).first { it.code == mapN } else if (isN64) (chipChoice ?: FlashChip.N64_FLASH) else if (isSnes) (chipChoice ?: FlashChip.SNES_LOROM) else if (isGb) (chipChoice ?: FlashChip.GB_DIY_MBC5) else chipChoice,
                if (snesLayout == "1x") snesCapacity.toIntOrNull() else null, snesLayout, flashMb.toIntOrNull(), flashType, sectorKb.toIntOrNull(), bufferBytes.toIntOrNull(), block369.toIntOrNull() ?: 0, if (isNes) nesFill.toIntOrNull() else null)
            if (isMd) run(S.STAGE_IDENT_CHIP) { romReq = RomWriteRequest(file, chip, img, mdBoardLimitWarning(img.body.size)) }      // com etapa na tela e os outros botões travados: a sondagem usa a serial
            else if (isSnes && chipChoice == null) actSnesAutoWiring(file, img)
            else if (isGb && chipChoice == null) actGbAutoVariant(file, img)
            else romReq = RomWriteRequest(file, chip, img)
        } catch (e: RomImageException) { say(t(S.ERR_PREFIX) + ": " + describeRomImage(e)) }
    }

    fun actRomWriteConfirmed(req: RomWriteRequest) {
        val c = client ?: return
        if (info?.writeRom != true) { say(t(S.ERR_PREFIX) + ": " + t(S.ROM_NO_FW)); return }
        run(S.STAGE_WRITING_ROM) {
            if (system == CartSystem.MD) {                       // mostra o chip que vai ser gravado antes de apagar
                enter(S.STAGE_IDENT_CHIP)
                val chip = withContext(Dispatchers.IO) { identifyMdFlash(c, info ?: return@withContext null) }
                say(when {
                    chip == null -> t(S.MD_CHIP_NONE)
                    chip.known -> f(S.MD_CHIP_KNOWN, chip.chip ?: "", chip.sizeBytes / 1024, chip.codes)
                    else -> f(S.MD_CHIP_UNKNOWN, chip.ids)
                })
                enter(S.STAGE_WRITING_ROM)
            }
            if (req.chip.accessory) {                            // a flash do Gameshark e do Xplorer 64 não tem outra cópia: lê e guarda tudo ANTES de apagar (se falhar, nada foi apagado)
                enter(S.BACKUP_FLASH)
                val cur = withContext(Dispatchers.IO) { c.dumpRom(system, 0, req.chip.backupCode, req.chip.backupPrg, req.chip.backupChr, ticker()) }
                val dir = File(System.getProperty("user.home"), "oscr_backups").also { it.mkdirs() }
                val bf = File(dir, "${req.chip.key}_${SimpleDateFormat("yyyyMMdd-HHmmss").format(Date())}.bin")
                bf.writeBytes(cur.data)
                say("${t(S.BACKUP_FLASH)}: $bf — CRC32 ${cur.crcHex}")
                enter(S.STAGE_WRITING_ROM)
            }
            if (!req.chip.accessory) {                           // o jogo detectado antes deixa de valer: sem isto, a próxima leitura sairia com o nome (e, no N64, o tamanho e o save) do jogo antigo
                detectedNames.remove(system)
                if (isN64) { prgKb = "0"; mapper = "0" }
            }
            val crc = withContext(Dispatchers.IO) { c.writeRom(system, req.image.body, req.chip.code, if (req.image.flashKb > 0) req.image.flashKb else req.image.prgKb, req.image.chrKb, Proto.DEFAULT_BLOCK, ticker(), if (system == CartSystem.N64 || system == CartSystem.MD || system == CartSystem.GBA || system == CartSystem.SUPERCAN || system == CartSystem.CPS3 || system == CartSystem.PCE || system == CartSystem.WS) 600_000 else if (req.chip.snesAcc) 300_000 else 90_000) }
            say("${t(S.ROM_WRITTEN)}: ${req.chip.label}, " + (if (req.chip.md || req.chip.gba || req.chip.gb || req.chip.snesAcc || req.chip.acan || req.chip.cps3 || req.chip.pce || req.chip.ws) "${req.image.body.size} bytes" else if (req.image.flashKb > 0) "ROM ${req.image.prgKb} KB / flash ${req.image.flashKb} KB" else "PRG ${req.image.prgKb} KB, CHR ${req.image.chrKb} KB") + ", CRC32 ${(crc.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')}")
            val gbaSkip = (req.chip.gba && (req.image.block != 0 || req.image.body.size > RomImages.GBA_VERIFY_MAX_BYTES)) || req.chip == FlashChip.GB_CAM_SECOND
            if (verifyRom && !gbaSkip) {
                enter(S.STAGE_VERIFYING_ROM)
                val v = withContext(Dispatchers.IO) { verifyWritten(c, system, req.chip, req.image, ticker(req.image.body.size)) }
                fun hex(x: Int) = (x.toLong() and 0xFFFFFFFFL).toString(16).uppercase().padStart(8, '0')
                say(if (v.ok) f(S.ROM_VERIFY_OK, v.readBytes, hex(v.readCrc)) else t(S.ERR_PREFIX) + ": " + f(S.ROM_VERIFY_BAD, v.firstDiff ?: 0, hex(v.readCrc), hex(v.expectedCrc)))
            } else say(t(S.ROM_VERIFY_HINT))
        }
    }

    /** GB Memory Module (D250): o "Erase Flash" do OSCR. Lê e guarda a ROM antes; o firmware apaga e confere o branco. */
    fun actGbmErase() {
        val c = client ?: return
        if (system != CartSystem.GBMEM) return
        run(S.STAGE_READING_ROM) {
            val saved = withContext(Dispatchers.IO) { c.dumpRom(system, 0, GbMem.MAPPER_ROM, 0, 0, ticker()) }
            val dir = File(System.getProperty("user.home"), "oscr_backups").also { it.mkdirs() }
            val bf = File(dir, "gbmem_${SimpleDateFormat("yyyyMMdd-HHmmss").format(Date())}.gb")
            bf.writeBytes(saved.data)
            say("${t(S.BACKUP_SAVED)}: $bf — CRC32 ${saved.crcHex}")
            enter(S.STAGE_ERASING); detectedNames.remove(system)
            withContext(Dispatchers.IO) { c.erase(system, GbMem.MAPPER_ROM, 0, 0, 150_000) }
            say(t(S.GBM_ERASED))
        }
    }

    /** Test RAM do SNES (F-10, D178): guarda o save, sobrescreve a SRAM com 0x0F e 0xF0, grava o save de volta e confere. Restaura mesmo se o preenchimento falhar. */
    fun actRamTest() {
        val c = client ?: return
        if (system != CartSystem.SNES) return
        run(S.STAGE_RAMTEST) {
            val saved = withContext(Dispatchers.IO) { c.readSave(system, 0, 0, 0, ticker(), 0) }
            val dir = File(System.getProperty("user.home"), "oscr_backups").also { it.mkdirs() }
            val bf = File(dir, "snes_ramtest_${SimpleDateFormat("yyyyMMdd-HHmmss").format(Date())}.sav")
            bf.writeBytes(saved.data)
            say("${t(S.BACKUP_SAVED)}: $bf — CRC32 ${saved.crcHex}")
            var failure: Throwable? = null
            try { for (p in listOf(0x0F, 0xF0)) withContext(Dispatchers.IO) { c.erase(system, p, 0, 0) } } catch (e: Exception) { failure = e }
            withContext(Dispatchers.IO) { c.writeSave(system, saved.data, Proto.DEFAULT_BLOCK, 0, 0, ticker(), 0) }
            val v = withContext(Dispatchers.IO) { verifySaveWritten(c, system, saved.data, 0, 0, ticker(), 0) }
            failure?.let { throw it }
            say(if (v.ok) f(S.RAMTEST_OK, saved.crcHex) else t(S.ERR_PREFIX) + ": " + f(S.RAMTEST_BAD, v.firstDiff ?: 0))
        }
    }

    /** Autoteste da placa (P-12): sem cartucho, procura curtos entre os pinos, confere o pull-up do D7 e o Si5351. Demora cerca de 45 s. */
    fun actSelftest() {
        val c = client ?: return
        run(S.STAGE_SELFTEST, needsCart = false) {
            val r = withContext(Dispatchers.IO) { c.selftest() }
            r.findings.forEach { fd ->
                say(when (fd.kind) {
                    "gnd" -> f(S.ST_GND, fd.pins.getOrElse(0) { "" })
                    "pair" -> f(S.ST_PAIR, fd.pins.getOrElse(0) { "" }, fd.pins.getOrElse(1) { "" })
                    "pullup" -> t(S.ST_PULLUP)
                    "clockgen" -> t(S.ST_CLOCKGEN)
                    else -> f(S.ST_UNKNOWN, fd.kind)
                })
            }
            if (r.truncated) say(t(S.ST_TRUNC))
            say(if (r.ok) t(S.ST_OK) else f(S.ST_FOUND, r.findings.size))
        }
    }

    /** Relógio do Si5351 (F-3, P-03): lê o estado, liga/desliga as saídas de teste ou grava o fator (em ppb, calculado da frequência medida). Sem cartucho. */
    fun actClock(action: Int, ppb: Int = 0, fromMeasure: Boolean = false) {
        val c = client ?: return
        run(S.STAGE_CLOCK, needsCart = false) {
            try {
                withContext(Dispatchers.IO) {
                    var st = c.clock(Clock.STATUS)
                    var applied = false
                    var factor = ppb
                    if (fromMeasure) {
                        val m = clkMeasured.replace(',', '.').toDoubleOrNull(); val tg = clkTarget.replace(',', '.').toDoubleOrNull()
                        if (m == null || tg == null || m <= 0 || tg <= 0) { say(t(S.CLK_BAD_MEASURE)); return@withContext }
                        val fx = clockFactorFromMeasure(m, tg, st.ppb)
                        if (Math.abs(fx) > Clock.MAX_PPB) { say(f(S.CLK_RANGE, Clock.MAX_PPB)); return@withContext }
                        factor = fx.toInt()
                    }
                    if (fromMeasure || action == Clock.SET) { st = c.clock(Clock.SET, factor); applied = true }
                    else if (action != Clock.STATUS) st = c.clock(action)
                    val saved = if (st.stored) "EEPROM" else "0"
                    val on = if (st.test) "ON" else "OFF"
                    say(if (st.present) f(S.CLK_STATE, st.ppb, saved, on) else f(S.CLK_STATE_ABSENT, st.ppb, saved))
                    if (applied) say(f(S.CLK_APPLIED, st.ppb))
                }
            } catch (e: DeviceError) {
                say(when (e.code) { 1 -> t(S.CLK_NO_FW); 7 -> t(S.CLK_NO_MODULE); else -> describeError(lang, e) })
            }
        }
    }

    fun actAbort() { client?.abort() }

    fun copyLog() {
        Toolkit.getDefaultToolkit().systemClipboard.setContents(StringSelection(logText(info, log)), null)
        lastMessage = t(S.LOG_COPIED)
    }

    fun saveLog() {
        val f = deps.pickSave(t(S.SAVE_LOG), "oscr_log_${SimpleDateFormat("yyyyMMdd-HHmmss").format(Date())}.txt") ?: return
        f.writeText(logText(info, log))
    }

    // ---- interface
    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { focus.requestFocus() }
    val connected = client != null
    val stub = planned
    var logOpen by remember { mutableStateOf(true) }
    val dbStatus = when { dbLoading -> t(S.DB_LOADING); dbError != null -> f(S.DB_ERROR, dbError ?: ""); db != null -> f(S.DB_LOADED, db?.size ?: 0, db?.files?.size ?: 0); else -> t(S.DB_NONE) }
    val canRun = connected && !busy && stub == null

    // Cartão "Conexão": porta, conectar, baud (em "Avançado")
    val connectionCard: @Composable () -> Unit = {
        SectionCard(t(S.CONNECTION_TITLE)) {
            LabeledField(t(S.PORT)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    ComboBox(value = ports.firstOrNull { it.name == port }?.label ?: "—", enabled = !connected && ports.isNotEmpty(), modifier = Modifier.weight(1f)) { close ->
                        ports.forEach { p -> DropdownMenuItem(text = { Text(p.label) }, onClick = { port = p.name; close() }) }
                    }
                    TextButton(enabled = !connected, onClick = { ports = deps.ports(); if (ports.none { it.name == port }) port = ports.firstOrNull()?.name ?: "" }) { Text(t(S.REFRESH)) }
                }
            }
            if (ports.isEmpty()) Callout(t(S.NO_PORTS), Tone.ERROR)
            LabeledField(t(S.BOARD_LABEL)) {
                ComboBox(value = boardSpec.takeIf { it.isNotEmpty() }?.let { runCatching { BoardPlanner.resolve(it).label }.getOrNull() } ?: t(S.BOARD_NONE), enabled = !connected && !busy, modifier = Modifier.fillMaxWidth()) { close ->
                    DropdownMenuItem(text = { Text(t(S.BOARD_NONE)) }, onClick = { boardSpec = ""; Prefs.board = ""; close() })
                    BoardPlanner.boards.forEach { b -> b.versions.keys.forEach { v ->
                        DropdownMenuItem(text = { Text("${b.board} $v" + if (v == b.current) "  ★" else "") }, onClick = { boardSpec = "${b.board}@$v"; Prefs.board = boardSpec; close() })
                    } }
                }
            }
            Text(t(S.BOARD_HINT), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            if (!connected) {
                Button(enabled = port.isNotEmpty() && !busy, onClick = { actConnect() }, modifier = Modifier.fillMaxWidth().height(48.dp)) {
                    Text(if (lastMessage.startsWith(t(S.ERR_PREFIX)) && info == null && log.isNotEmpty()) t(S.RECONNECT) else t(S.CONNECT))
                }
            } else {
                OutlinedButton(enabled = !busy, onClick = { dropConnection() }, modifier = Modifier.fillMaxWidth().height(48.dp)) { Text(t(S.DISCONNECT)) }
            }
            TextButton(onClick = { showAdvanced = !showAdvanced }) { Text((if (showAdvanced) "▾ " else "▸ ") + t(S.ADVANCED)) }
            if (showAdvanced) LabeledField(t(S.BAUD)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Proto.BAUDS.forEach { b -> FilterChip(selected = baud == b, enabled = !connected, onClick = { baud = b }, label = { Text("$b") }) }
                }
            }
        }
    }

    // Cartão "Firmware": grava o firmware do projeto no Arduino pela USB (avrdude)
    val firmwareCard: @Composable () -> Unit = {
        SectionCard(t(S.FW_TITLE)) {
            Text(t(S.FW_HINT), style = MaterialTheme.typography.bodyMedium)
            Text(fwHex?.let { ".hex: ${it.name}" } ?: t(S.FW_HEX_AUTO), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(enabled = !busy, onClick = { deps.pickOpen(t(S.FW_HEX_CHOOSE))?.let { fwHex = it } }) { Text(t(S.FW_HEX_CHOOSE)) }
                if (fwHex != null) TextButton(enabled = !busy, onClick = { fwHex = null }) { Text(t(S.FW_HEX_CLEAR)) }
            }
            Button(enabled = !busy && port.isNotEmpty(), onClick = { actFwAsk() }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.FW_FLASH)) }
        }
    }

    // Cartão "Arquivo de ROM": nome, capa, base e cabeçalho (F-22); não depende do dispositivo
    val headerCard: @Composable () -> Unit = {
        SectionCard(t(S.HDR_TITLE)) {
            Text(t(S.HDR_HINT), style = MaterialTheme.typography.bodyMedium)
            OutlinedButton(onClick = { actHeaderOpen() }) { Text(t(S.HDR_OPEN)) }
        }
    }
    // Cartão "Autoteste": só com o firmware que tem o SELFTEST (INFO bit6)
    val selftestCard: @Composable () -> Unit = {
        SectionCard(t(S.ST_TITLE)) {
            Text(t(S.ST_HINT), style = MaterialTheme.typography.bodyMedium)
            OutlinedButton(enabled = canRun || (connected && !busy && stub != null), onClick = { actSelftest() }, modifier = Modifier.fillMaxWidth()) { Text(t(S.ST_RUN)) }
        }
    }

    // Cartão "Relógio do Si5351": calibração com frequencímetro (F-3); o firmware sem o comando responde com a mensagem de firmware antigo
    val clockCard: @Composable () -> Unit = {
        SectionCard(t(S.CLK_TITLE)) {
            Text(t(S.CLK_HINT), style = MaterialTheme.typography.bodyMedium)
            Text(t(S.CLK_TARGETS), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(enabled = canRun, onClick = { actClock(Clock.STATUS) }) { Text(t(S.CLK_READ)) }
                OutlinedButton(enabled = canRun, onClick = { actClock(Clock.TEST_ON) }) { Text(t(S.CLK_TEST_ON)) }
                OutlinedButton(enabled = canRun, onClick = { actClock(Clock.TEST_OFF) }) { Text(t(S.CLK_TEST_OFF)) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(clkMeasured, { clkMeasured = it.filter { ch -> ch.isDigit() || ch == '.' || ch == ',' }.take(14) }, label = { Text(t(S.CLK_MEASURED)) }, singleLine = true, modifier = Modifier.weight(1f))
                OutlinedTextField(clkTarget, { clkTarget = it.filter { ch -> ch.isDigit() || ch == '.' || ch == ',' }.take(14) }, label = { Text(t(S.CLK_TARGET)) }, singleLine = true, modifier = Modifier.width(150.dp))
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = canRun, onClick = { actClock(Clock.SET, fromMeasure = true) }) { Text(t(S.CLK_APPLY)) }
                OutlinedButton(enabled = canRun, onClick = { actClock(Clock.SET, 0) }) { Text(t(S.CLK_RESET)) }
            }
        }
    }

    // Cartão "Cartucho": sistema e as opções do sistema escolhido
    val cartridgeCard: @Composable () -> Unit = {
        SectionCard(t(S.CARTRIDGE_TITLE)) {
            voltSt?.takeIf { connected && it.voltageSelect }?.let { vs ->        // seletor 3,3 V/5 V (versões com seletor): a placa sobe em 3,3 V, o padrão é 5 V; de 3,3 V (escolhido) para 5 V pede confirmação
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(t(S.VOLT_LABEL), style = MaterialTheme.typography.labelLarge)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        val is5 = vs.voltage == "5v"
                        if (is5) Button(enabled = !busy, onClick = { actVoltage(5) }) { Text(t(S.VOLT_5V)) } else OutlinedButton(enabled = !busy, onClick = { if (vs.chosen) voltReq = true else actVoltage(5) }) { Text(t(S.VOLT_5V)) }
                        if (!is5) Button(enabled = !busy, onClick = { actVoltage(3) }) { Text(t(S.VOLT_3V3)) } else OutlinedButton(enabled = !busy, onClick = { actVoltage(3) }) { Text(t(S.VOLT_3V3)) }
                    }
                    Text(t(S.VOLT_HINT), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
                }
            }
            LabeledField(t(S.SYSTEM)) {
                SystemPicker(
                    systems = CartSystem.entries.filter { info?.mock == true || it != CartSystem.MOCK },
                    selected = system, stub = planned, adapterTitle = t(S.ADAPTER_TITLE), soonTitle = t(S.SOON_TITLE),
                    onSystem = { sys ->
                        planned = null
                        if (sys != system) { system = sys; prgKb = "0"; chrKb = "0"; ramKb = "0"; mapper = "0"; Prefs.system = sys.name }   // cada sistema começa limpo: nada "vaza" de um para outro
                    },
                    onStub = { planned = it },
                )
            }
            if (stub != null) Callout(f(S.STUB_NOTICE, stub.label), Tone.INFO)
            if (stub == null && isFlash) {
                Callout(t(S.FP_HINT), Tone.INFO)
                LabeledField(t(S.FP_BUS)) {
                    ComboBox(value = t(when (fpBus) { "plcc32" -> S.FP_BUS_PLCC32; "16" -> S.FP_BUS_16; "eprom" -> S.FP_BUS_EPROM; "md" -> S.FP_BUS_MD; else -> S.FP_BUS_8 }), modifier = Modifier.fillMaxWidth()) { close ->
                        listOf("8" to S.FP_BUS_8, "plcc32" to S.FP_BUS_PLCC32, "16" to S.FP_BUS_16, "eprom" to S.FP_BUS_EPROM, "md" to S.FP_BUS_MD).forEach { (k, label) -> DropdownMenuItem(text = { Text(t(label)) }, onClick = { close(); fpBus = k }) }
                    }
                }
                if (fpBus == "md") Callout(t(S.FP_MD_ONLY_ID), Tone.INFO)
                if (fpBus != "eprom" && fpBus != "md") OutlinedTextField(fpKb, { fpKb = it.filter(Char::isDigit).take(4) }, label = { Text(t(S.FP_KB)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (fpBus == "8" || fpBus == "plcc32") {
                    LabeledField(t(S.LBL_FLASH_TYPE)) {
                        ComboBox(value = flashType, modifier = Modifier.fillMaxWidth()) { close ->
                            SnesLayouts.FLASH_TYPES.keys.forEach { k -> DropdownMenuItem(text = { Text(k) }, onClick = { close(); flashType = k }) }
                        }
                    }
                    if (flashType in SnesLayouts.NEED_SECTOR) FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedTextField(sectorKb, { sectorKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.LBL_SECTOR_KB)) }, singleLine = true, modifier = Modifier.width(140.dp))
                        OutlinedTextField(bufferBytes, { bufferBytes = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.LBL_BUFFER)) }, singleLine = true, modifier = Modifier.width(140.dp))
                    }
                }
            }
            if (stub == null && system == CartSystem.GB) Callout(t(S.GB_WARNING), Tone.WARN)
            if (stub == null && system == CartSystem.GB) {                       // P9 (D160): fotos do Game Boy Camera, de um save já lido
                Text(t(S.GBCAM_TITLE), style = MaterialTheme.typography.titleSmall)
                Text(t(S.GBCAM_HINT), style = MaterialTheme.typography.bodySmall)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    LabeledField(t(S.GBCAM_PALETTE)) {
                        ComboBox(value = gbcPalette, modifier = Modifier.width(160.dp)) { close ->
                            GbCamera.PALETTES.keys.forEach { k -> DropdownMenuItem(text = { Text(k) }, onClick = { close(); gbcPalette = k }) }
                        }
                    }
                    OutlinedTextField(gbcScale, { gbcScale = it.filter(Char::isDigit).take(1) }, label = { Text(t(S.GBCAM_SCALE)) }, singleLine = true, modifier = Modifier.width(120.dp))
                    OutlinedButton(onClick = { actGbCamera() }) { Text(t(S.GBCAM_EXTRACT)) }
                }
            }
            if (stub == null && system == CartSystem.GBA) {
                Callout(t(S.GBA_WARNING), Tone.WARN)
                OutlinedTextField(gbaType, { gbaType = it.filter(Char::isDigit).take(1) }, label = { Text(t(S.GBA_SAVE_TYPE)) }, singleLine = true,
                    supportingText = { Text(t(S.GBA_SAVE_HINT)) }, modifier = Modifier.fillMaxWidth())
            }
            if (stub == null && (system == CartSystem.SMS || system == CartSystem.GG || system == CartSystem.SG1000)) {
                Callout(t(S.SEGA_HINT), Tone.INFO)
                OutlinedTextField(mapper, { mapper = it.filter(Char::isDigit).take(1) }, label = { Text(t(S.SEGA_ADAPTER)) }, singleLine = true,
                    supportingText = { Text(t(S.SEGA_ADAPTER_HINT)) }, modifier = Modifier.fillMaxWidth())
            }
            if (stub == null && system == CartSystem.COLECO) Callout(t(S.COLECO_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.NGP) Callout(t(S.NGP_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.VECTREX) Callout(t(S.VECTREX_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.ARCADIA) Callout(t(S.ARCADIA_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.RCA2) Callout(t(S.RCA2_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.PYUUTA) Callout(t(S.PYUUTA_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.SUPERVISION) Callout(t(S.SUPERVISION_HINT), Tone.WARN)
            if (stub == null && system == CartSystem.POKEMINI) Callout(t(S.POKEMINI_HINT), Tone.WARN)
            if (stub == null && system == CartSystem.VSMILE) Callout(t(S.VSMILE_HINT), Tone.WARN)
            if (stub == null && system == CartSystem.TRS80) Callout(t(S.TRS80_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.JAMMER) Callout(t(S.JAMMER_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.VB) Callout(t(S.VB_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.LOOPY) Callout(t(S.LOOPY_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.SUPERCAN) {           // D276: o `mapper` escolhe a parte do save (SRAM ou UM6650)
                Callout(t(S.SUPERACAN_HINT), Tone.INFO)
                LabeledField(t(S.SUPERACAN_SAVE_PART)) {
                    ComboBox(value = t(if (mapN == 1) S.SUPERACAN_UM6650 else S.SUPERACAN_SRAM), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.SUPERACAN_SRAM)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.SUPERACAN_UM6650)) }, onClick = { close(); mapper = "1" })
                    }
                }
            }
            if (stub == null && system == CartSystem.WS) Callout(t(S.WS_HINT), Tone.WARN)
            if (stub == null && system == CartSystem.PCW) Callout(t(S.PCW_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.JAMMERPRO) Callout(t(S.JAMMERPRO_HINT), Tone.WARN)
            if (stub == null && isCps3) {                                  // D280: o `mapper` escolhe a parte (o item do menu do OSCR)
                Callout(t(S.CPS3_HINT), Tone.WARN)
                LabeledField(t(S.CPS3_PART)) {
                    ComboBox(value = t(if (mapN == 1) S.CPS3_SIMM128 else if (mapN == 2) S.CPS3_SIMM64 else S.CPS3_BIOS), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.CPS3_BIOS)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.CPS3_SIMM128)) }, onClick = { close(); mapper = "1" })
                        DropdownMenuItem(text = { Text(t(S.CPS3_SIMM64)) }, onClick = { close(); mapper = "2" })
                    }
                }
            }
            if (stub == null && system == CartSystem.LEAPSTER) {           // D278: o `mapper` escolhe o save (EEPROM ou flash)
                Callout(t(S.LEAPSTER_HINT), Tone.WARN)
                LabeledField(t(S.LEAPSTER_SAVE_PART)) {
                    ComboBox(value = t(if (mapN == 1) S.LEAPSTER_FLASH else S.LEAPSTER_EEPROM), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.LEAPSTER_EEPROM)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.LEAPSTER_FLASH)) }, onClick = { close(); mapper = "1" })
                    }
                }
            }
            if (stub == null && system == CartSystem.VIC20) {
                Callout(t(S.VIC20_HINT), Tone.INFO)
                LabeledField(t(S.VIC20_MAP)) {
                    ComboBox(value = Vic20.label(mapN), modifier = Modifier.fillMaxWidth()) { close ->
                        Vic20.MAPS.indices.forEach { i ->
                            DropdownMenuItem(text = { Text(Vic20.label(i)) }, onClick = { close(); mapper = i.toString(); if (!Vic20.twoBlocks(i)) chrKb = "0" })
                        }
                    }
                }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.PRG_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(140.dp))
                    if (Vic20.twoBlocks(mapN)) OutlinedTextField(chrKb, { chrKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.CHR_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(140.dp))
                }
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.C64) {
                Callout(t(S.C64_HINT), Tone.INFO)
                LabeledField(t(S.C64_MAPPER)) {
                    ComboBox(value = C64.mapper(mapN)?.let { C64.label(it) } ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        C64.MAPPERS.forEach { m ->
                            DropdownMenuItem(text = { Text(C64.label(m)) }, onClick = {
                                close(); mapper = m.id.toString()
                                if (m.rom.size == 1) prgKb = m.rom[0].toString()                 // tamanho fixo: já preenche
                            })
                        }
                    }
                }
                OutlinedTextField(gameQuery, { gameQuery = it }, label = { Text(t(S.C64_SEARCH)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (gameQuery.trim().length >= 2) {
                    val found = remember(gameQuery) { C64Db.search(C64Games.all, gameQuery, 8) }
                    if (found.isEmpty()) Text(t(S.GAME_NO_RESULTS), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                    found.forEach { g ->
                        TextButton(onClick = {
                            mapper = g.mapper.toString(); prgKb = g.kb.toString()
                            say(f(S.GAME_FILLED, g.name)); gameQuery = ""
                            if (g.rounded) say(f(S.C64_ROUNDED, C64Db.SIZES_KB[g.sizeIndex], g.kb))
                        }) { Text("${g.name} — mapper ${g.mapper} (${C64.mapper(g.mapper)?.name ?: "?"}), ROM ${g.kb} KB") }
                    }
                }
                OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(160.dp))
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.PCE) {
                Callout(t(S.PCE_HINT), Tone.INFO)
                LabeledField(t(S.PCE_MODE)) {
                    ComboBox(value = t(if (mapN == 1) S.PCE_MODE_TURBOCHIP else S.PCE_MODE_HUCARD), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.PCE_MODE_HUCARD)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.PCE_MODE_TURBOCHIP)) }, onClick = { close(); mapper = "1" })
                    }
                }
                CheckRow(prgN == 1024, { prgKb = if (it) "1024" else "0" }, t(S.PCE_FORCE))
                LabeledField(t(S.PCE_BANK)) {
                    ComboBox(value = ((pceBank.toIntOrNull() ?: 0) + 1).toString(), modifier = Modifier.fillMaxWidth()) { close ->
                        (0..3).forEach { b -> DropdownMenuItem(text = { Text((b + 1).toString()) }, onClick = { close(); pceBank = b.toString() }) }
                    }
                }
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.TI99) {                // D273: uma parte por leitura (CROM ou GROM n)
                Callout(t(S.TI99_HINT), Tone.INFO)
                val partName: (Int) -> String = { p -> when (p) { 0 -> t(S.TI99_CROM_NORMAL); 1 -> t(S.TI99_CROM_MBX); 2 -> t(S.TI99_CROM_CALC); else -> f(S.TI99_GROM, p) } }
                LabeledField(t(S.TI99_PART)) {
                    ComboBox(value = partName(mapN), modifier = Modifier.fillMaxWidth()) { close ->
                        (0..7).forEach { p -> DropdownMenuItem(text = { Text(partName(p)) }, onClick = { close(); mapper = p.toString() }) }
                    }
                }
                if (mapN == 0) OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(160.dp))
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.INTELLIVISION) {
                Callout(t(S.INTV_HINT), Tone.INFO)
                LabeledField(t(S.INTV_MAPPER)) {
                    ComboBox(value = Intv.mapper(mapN)?.let { Intv.label(it) } ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        Intv.MAPPERS.forEach { m ->
                            DropdownMenuItem(text = { Text(Intv.label(m)) }, onClick = {
                                close(); mapper = m.id.toString()
                                if (m.rom.size == 1) prgKb = m.rom[0].toString()                 // tamanho fixo: já preenche
                            })
                        }
                    }
                }
                OutlinedTextField(gameQuery, { gameQuery = it }, label = { Text(t(S.INTV_SEARCH)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (gameQuery.trim().length >= 2) {
                    val found = remember(gameQuery) { IntvDb.search(IntvGames.all, gameQuery, 8) }
                    if (found.isEmpty()) Text(t(S.GAME_NO_RESULTS), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                    found.forEach { g ->
                        TextButton(onClick = {
                            mapper = g.mapper.toString(); prgKb = g.kb.toString()
                            say(f(S.GAME_FILLED, g.name)); gameQuery = ""
                            if (g.rounded) say(f(S.C64_ROUNDED, g.baseKb, g.kb))
                        }) { Text("${g.name} — mapper ${g.mapper} (${Intv.mapper(g.mapper)?.name ?: "?"}), ROM ${g.kb} KB") }
                    }
                }
                OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(160.dp))
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.GBMEM) {
                Callout(t(S.GBMEM_HINT), Tone.INFO)
                LabeledField(t(S.GBM_WHAT)) {
                    ComboBox(value = t(if (mapN == GbMem.MAPPER_MAP) S.GBM_MAP else S.GBM_ROM), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.GBM_ROM)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.GBM_MAP)) }, onClick = { close(); mapper = "1" })
                    }
                }
                OutlinedButton(enabled = connected && !busy, onClick = { gbmAskErase = true }, colors = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error)) { Text(t(S.GBM_ERASE)) }
            }
            if (stub == null && system == CartSystem.GBSMART) {
                Callout(t(S.GBSMART_HINT), Tone.INFO)
                LabeledField(t(S.GBS_GAME)) {
                    val cur = if (mapN == GbSmart.WHOLE) t(S.GBS_WHOLE) else gbsGames.firstOrNull { it.index == mapN }?.let { "${it.index}: ${it.title.ifEmpty { "?" }}" } ?: mapN.toString()
                    ComboBox(value = cur, modifier = Modifier.fillMaxWidth()) { close ->
                        gbsGames.forEach { g -> DropdownMenuItem(text = { Text("${g.index}: ${g.title.ifEmpty { "?" }} (${g.romSize / 1024} KB)") }, onClick = { close(); mapper = g.index.toString() }) }
                        DropdownMenuItem(text = { Text(t(S.GBS_WHOLE)) }, onClick = { close(); mapper = GbSmart.WHOLE.toString() })
                    }
                }
            }
            if (stub == null && system == CartSystem.MSX) {
                Callout(t(S.MSX_HINT), Tone.INFO)
                LabeledField(t(S.MSX_MAPPER)) {
                    ComboBox(value = Msx.mapper(mapN)?.let { Msx.label(it) } ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        Msx.MAPPERS.forEach { m ->
                            DropdownMenuItem(text = { Text(Msx.label(m)) }, onClick = {
                                close(); mapper = m.id.toString()
                                if (m.rom.size == 1) prgKb = m.rom[0].toString()                 // tamanho fixo: já preenche
                                ramKb = if (m.ram.size == 1) m.ram[0].toString() else "0"
                            })
                        }
                    }
                }
                OutlinedTextField(gameQuery, { gameQuery = it }, label = { Text(t(S.MSX_SEARCH)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (gameQuery.trim().length >= 2) {
                    val found = remember(gameQuery) { MsxDb.search(MsxGames.all, gameQuery, 8) }
                    if (found.isEmpty()) Text(t(S.GAME_NO_RESULTS), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                    found.forEach { g ->
                        TextButton(onClick = {
                            mapper = g.mapper.toString(); prgKb = g.romKb.toString(); ramKb = g.ramKb.toString()
                            say(f(S.GAME_FILLED, g.name)); gameQuery = ""
                        }) { Text("${g.name} — mapper ${g.mapper} (${Msx.mapper(g.mapper)?.name ?: "?"}), ROM ${g.romKb} KB" + (if (g.ramKb > 0) ", SRAM ${g.ramKb} KB" else "")) }
                    }
                }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(4) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(160.dp))
                    OutlinedTextField(ramKb, { ramKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.RAM_KB)) }, singleLine = true, modifier = Modifier.width(120.dp))
                }
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.PV1000) Callout(t(S.PV1000_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.ASTROCADE) Callout(t(S.ASTROCADE_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.ODYSSEY2) {
                Callout(t(S.ODY2_HINT), Tone.INFO)
                LabeledField(t(S.ODY2_MAPPER)) {
                    ComboBox(value = t(if (mapN == 1) S.ODY2_MAPPER_A10 else S.ODY2_MAPPER_STD), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.ODY2_MAPPER_STD)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.ODY2_MAPPER_A10)) }, onClick = { close(); mapper = "1"; prgKb = "4" })
                    }
                }
            }
            if (stub == null && system == CartSystem.CHANNELF) {
                Callout(t(S.CHANNELF_HINT), Tone.INFO)
                LabeledField(t(S.CHF_MODE)) {
                    ComboBox(value = t(if (mapN == 1) S.CHF_MODE_16K else S.CHF_MODE_ROM), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.CHF_MODE_ROM)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.CHF_MODE_16K)) }, onClick = { close(); mapper = "1" })
                    }
                }
            }
            if (stub == null && system == CartSystem.A2600) {
                Callout(t(S.A2600_HINT), Tone.INFO)
                LabeledField(t(S.A2600_MAPPER)) {
                    ComboBox(value = A2600.byId(mapN)?.let { "${it.name} (0x${it.id.toString(16).uppercase()})" } ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        A2600.MAPPERS.forEach { m -> DropdownMenuItem(text = { Text("${m.name} (0x${m.id.toString(16).uppercase()})") }, onClick = { close(); mapper = m.id.toString() }) }
                    }
                }
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && (system == CartSystem.A5200 || system == CartSystem.A7800)) {
                Callout(t(if (system == CartSystem.A5200) S.A5200_HINT else S.A7800_HINT), Tone.INFO)
                val atariMaps = Atari.mappers(system)
                val atariCur = atariMaps.firstOrNull { it.id == mapN }
                LabeledField(t(S.ATARI_MAPPER)) {
                    ComboBox(value = atariCur?.let { "${it.name} (${it.id})" } ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        atariMaps.forEach { m -> DropdownMenuItem(text = { Text("${m.name} (${m.id})") }, onClick = { close(); mapper = m.id.toString() }) }
                    }
                }
                if (atariCur != null && atariCur.sized.isNotEmpty()) {
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null,
                        supportingText = { problem?.let { Text(describeProblem(lang, it)) } }, modifier = Modifier.fillMaxWidth())
                } else problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && system == CartSystem.A8BIT) {
                Callout(t(S.A8_HINT), Tone.INFO)
                LabeledField(t(S.A8_SLOT)) {
                    ComboBox(value = t(if (mapN == 1) S.A8_SLOT_RIGHT else S.A8_SLOT_LEFT), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.A8_SLOT_LEFT)) }, onClick = { close(); mapper = "0" })
                        DropdownMenuItem(text = { Text(t(S.A8_SLOT_RIGHT)) }, onClick = { close(); mapper = "1" })
                    }
                }
                if (mapN != 1) {
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null,
                        supportingText = { problem?.let { Text(describeProblem(lang, it)) } }, modifier = Modifier.fillMaxWidth())
                }
            }
            if (stub == null && system == CartSystem.LYNX) Callout(t(S.LYNX_HINT), Tone.INFO)
            if (stub == null && system == CartSystem.JAGUAR) {
                Callout(t(S.JAGUAR_HINT), Tone.INFO)
                LabeledField(t(S.JAG_SAVE)) {
                    ComboBox(value = Atari.JAGUAR_SAVES.getOrNull(jagSave.toIntOrNull() ?: 0) ?: "-", modifier = Modifier.fillMaxWidth()) { close ->
                        Atari.JAGUAR_SAVES.forEachIndexed { i, n -> DropdownMenuItem(text = { Text(n) }, onClick = { close(); jagSave = i.toString() }) }
                    }
                }
                CheckRow(jagMemRom, { jagMemRom = it }, t(S.JAG_MEMROM))
            }
            if (stub == null && system == CartSystem.N64) {
                Callout(t(S.N64_HINT), Tone.INFO)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.N64_SIZE_MB)) }, singleLine = true, modifier = Modifier.width(160.dp))
                    OutlinedTextField(mapper, { mapper = it.filter(Char::isDigit).take(1) }, label = { Text(t(S.N64_SAVE_TYPE)) }, singleLine = true,
                        supportingText = { Text(t(S.N64_SAVE_HINT)) }, modifier = Modifier.width(260.dp))
                }
            }
            if (stub == null && (system == CartSystem.MD || system == CartSystem.SNES || system == CartSystem.SMS || system == CartSystem.GG || system == CartSystem.SG1000 || system == CartSystem.COLECO || system == CartSystem.NGP || system == CartSystem.VECTREX || system == CartSystem.JAGUAR || system == CartSystem.ARCADIA || system == CartSystem.RCA2 || system == CartSystem.PYUUTA || system == CartSystem.SUPERVISION || system == CartSystem.PV1000 || system == CartSystem.ASTROCADE || system == CartSystem.CHANNELF || system == CartSystem.VSMILE || system == CartSystem.LEAPSTER || system == CartSystem.TRS80 || system == CartSystem.JAMMER || system == CartSystem.VB || system == CartSystem.LOOPY || system == CartSystem.SUPERCAN || system == CartSystem.WS || system == CartSystem.ODYSSEY2)) {
                OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.ROM_SIZE_KB)) }, singleLine = true, isError = problem != null,
                    supportingText = { problem?.let { Text(describeProblem(lang, it)) } }, modifier = Modifier.fillMaxWidth())
            }
            if (stub == null && system == CartSystem.SNES) {
                LabeledField(t(S.SNES_TYPE)) {
                    ComboBox(value = SnesType.CODES.entries.firstOrNull { it.value == snesTypeSel }?.let { SNES_TYPE_NAMES.getValue(it.key) } ?: Proto.SNES_ACCESSORIES.entries.firstOrNull { it.value == snesTypeSel }?.let { SNES_ACC_NAMES.getValue(it.key) } ?: t(S.SNES_TYPE_AUTO), modifier = Modifier.fillMaxWidth()) { close ->
                        DropdownMenuItem(text = { Text(t(S.SNES_TYPE_AUTO)) }, onClick = { close(); snesTypeSel = 0 })
                        SnesType.CODES.forEach { (k, code) -> DropdownMenuItem(text = { Text(SNES_TYPE_NAMES.getValue(k)) }, onClick = { close(); snesTypeSel = code }) }
                        Proto.SNES_ACCESSORIES.forEach { (k, code) -> DropdownMenuItem(text = { Text(SNES_ACC_NAMES.getValue(k)) }, onClick = { close(); snesTypeSel = code }) }
                    }
                }
                Text(t(S.SNES_TYPE_HINT), style = MaterialTheme.typography.bodySmall)
            }
            if (stub == null && isNes) {
                Text(t(S.NES_OPTIONS), style = MaterialTheme.typography.titleSmall)
                LabeledField(t(S.NES_PRESET)) {
                    ComboBox(value = t(S.NES_PRESET_PICK), modifier = Modifier.fillMaxWidth()) { close ->
                        Rules.nesPresets.forEach { p ->
                            DropdownMenuItem(text = { Text(p.name) }, onClick = {
                                close()
                                mapper = p.mapper.toString(); prgKb = p.prgKb.toString(); chrKb = p.chrKb.toString(); ramKb = p.ramKb.toString()
                                say(f(S.NES_PRESET_FILLED, p.name))
                            })
                        }
                    }
                }
                if (dbHasNes) {
                    OutlinedTextField(gameQuery, { gameQuery = it }, label = { Text(t(S.GAME_SEARCH)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    if (gameQuery.trim().length >= 2) {
                        val found = remember(gameQuery, db) { db?.searchNes(gameQuery, 8).orEmpty() }
                        if (found.isEmpty()) Text(t(S.GAME_NO_RESULTS), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                        found.forEach { g ->
                            val o = g.nesOptions() ?: return@forEach
                            TextButton(onClick = {
                                mapper = o.mapper.toString(); prgKb = o.prgKb.toString(); chrKb = o.chrKb.toString()
                                ramKb = if (o.ramKb in setOf(8, 16, 32)) o.ramKb.toString() else "0"
                                say(f(S.GAME_FILLED, g.name)); gameQuery = ""
                            }) { Text("${g.name} — mapper ${o.mapper}, PRG ${o.prgKb} KB, CHR ${o.chrKb} KB") }
                        }
                    }
                }
                val prgBad = problem?.key in setOf(S.V_PRG_REQUIRED, S.V_PRG_MULTIPLE16, S.V_PRG_MULTIPLE32, S.V_TOO_BIG_PRG)
                val chrBad = problem?.key in setOf(S.V_CHR_MULTIPLE8, S.V_NO_CHR, S.V_NEEDS_CHR, S.V_TOO_BIG_CHR)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    OutlinedTextField(mapper, { mapper = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.MAPPER)) }, singleLine = true, isError = problem?.key == S.V_UNSUPPORTED_MAPPER,
                        supportingText = { Text(Rules.mapperName(mapN) ?: "?") }, modifier = Modifier.width(170.dp))
                    OutlinedTextField(prgKb, { prgKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.PRG_KB)) }, singleLine = true, isError = prgBad, modifier = Modifier.width(120.dp))
                    OutlinedTextField(chrKb, { chrKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.CHR_KB)) }, singleLine = true, isError = chrBad, modifier = Modifier.width(120.dp))
                    OutlinedTextField(ramKb, { ramKb = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.RAM_KB)) }, singleLine = true, isError = ramProblem != null, modifier = Modifier.width(120.dp))
                }
                (problem ?: ramProblem)?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
                Text(t(S.NES_HINT), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
                TextButton(onClick = { try { java.awt.Desktop.getDesktop().browse(java.net.URI("https://nescartdb.com")) } catch (_: Throwable) { say("https://nescartdb.com") } }) { Text(t(S.NES_DB_LINK)) }      // H-2: mapper e tamanhos vêm de uma base externa; sem navegador, mostra o endereço no registro
                CheckRow(nesRaw, { nesRaw = it }, t(S.NES_RAW))
            }
        }
    }

    // Leitura (segura) e gravação (destrutiva) em cartões separados: a gravação tem cor própria e fica longe dos botões de leitura
    val readCard: @Composable () -> Unit = {
        SectionCard(t(S.READ_SECTION)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = canRun && problem == null && !(isFlash && fpBus == "md"), onClick = { actDumpRom() }) { Text(t(S.DUMP_ROM)) }
                FilledTonalButton(enabled = canRun && ramProblem == null && !isFlash, onClick = { actReadSave() }) { Text(t(S.READ_SAVE)) }
                OutlinedButton(enabled = canRun, onClick = { actDetect() }) { Text(t(if (isFlash) S.FP_ID else S.DETECT)) }
                OutlinedButton(enabled = canRun && !isFlash, onClick = { actAutoDetect() }) { Text(t(S.AUTO_DETECT)) }
                if (isFlash) OutlinedButton(enabled = canRun && fpBus != "md", onClick = { actFpBlank() }) { Text(t(S.FP_BLANK)) }
                if (busy) Button(onClick = { actAbort() }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.ABORT)) }
            }
            CheckRow(saveReport, { saveReport = it; Prefs.saveReport = it }, t(S.SAVE_REPORT))
            CheckRow(beepDone, { beepDone = it; Prefs.beepDone = it }, t(S.BEEP_DONE))
            if (!isFlash) CheckRow(readTwice, { readTwice = it }, t(S.READ_TWICE))
            if (system == CartSystem.SNES || system == CartSystem.NES || system == CartSystem.FAMICOM || system == CartSystem.MD) Callout(t(S.WARN_5V), Tone.WARN)
            Text(t(S.SHORTCUTS), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
        }
    }
    val writeCard: @Composable () -> Unit = {
        SectionCard(t(S.WRITE_SECTION), container = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.35f), titleColor = MaterialTheme.colorScheme.error) {
            val dangerBorder = BorderStroke(1.dp, MaterialTheme.colorScheme.error)
            val dangerColors = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error)
            if (isFlash) FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(enabled = canRun && fpBus != "eprom" && fpBus != "md", onClick = { actFpEraseAsk() }, border = dangerBorder, colors = dangerColors) { Text(t(S.FP_ERASE)) }
                OutlinedButton(enabled = canRun && fpBus != "md", onClick = { actFpWriteChoose() }, border = dangerBorder, colors = dangerColors) { Text(t(S.FP_WRITE)) }
            }
            if (!isFlash) FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (system == CartSystem.SNES) OutlinedButton(enabled = canRun && !accSufami && !accGpc, onClick = { ramTestAsk = true }, border = dangerBorder, colors = dangerColors) { Text(t(S.RAMTEST_BUTTON)) }
                OutlinedButton(enabled = canRun && ramProblem == null, onClick = { actWriteChoose() }, border = dangerBorder, colors = dangerColors) { Text(t(S.WRITE_SAVE)) }
                OutlinedButton(enabled = canRun && canWriteRom && info?.writeRom == true, onClick = { actRomWriteChoose() }, border = dangerBorder, colors = dangerColors) { Text(t(S.WRITE_ROM)) }
            }
            if (stub == null && canWriteRom && !isMd && !isGba && !isAcan && !isCps3 && !isPce && !isWs && !isFlash) LabeledField(t(S.FLASH_CHIP)) {
                ComboBox(value = chipChoice?.label ?: t(if (isSnes) S.SNES_CHIP_AUTO else if (isGb) S.GB_CHIP_AUTO else S.FLASH_CHIP_AUTO), modifier = Modifier.fillMaxWidth()) { close ->
                    DropdownMenuItem(text = { Text(t(if (isSnes) S.SNES_CHIP_AUTO else if (isGb) S.GB_CHIP_AUTO else S.FLASH_CHIP_AUTO)) }, onClick = { close(); romChip = null })
                    FlashChip.forSystem(system).forEach { ch -> DropdownMenuItem(text = { Text(ch.label) }, onClick = { close(); romChip = ch }) }
                }
            }
            if (stub == null && canWriteRom && isNes && (chipChoice == null || chipChoice == FlashChip.NESMAKER)) LabeledField(t(S.LBL_NES_FILL)) {
                ComboBox(value = if (nesFill.isEmpty()) t(S.NES_FILL_NONE) else "$nesFill KB", modifier = Modifier.fillMaxWidth()) { close ->
                    DropdownMenuItem(text = { Text(t(S.NES_FILL_NONE)) }, onClick = { close(); nesFill = "" })
                    RomImages.NES_FILL_KB.forEach { k -> DropdownMenuItem(text = { Text("$k KB") }, onClick = { close(); nesFill = k.toString() }) }
                }
            }
            if (stub == null && isGba) OutlinedTextField(block369, { block369 = it.filter(Char::isDigit).take(2) }, label = { Text(t(S.LBL_BLOCK369)) }, singleLine = true, modifier = Modifier.width(200.dp))
            if (stub == null && isGba) CheckRow(read369, { read369 = it }, t(S.LBL_READ369))
            if (stub == null && isGba && read369) {
                OutlinedTextField(size369, { size369 = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.LBL_SIZE369)) }, singleLine = true, isError = problem != null, modifier = Modifier.width(200.dp))
                problem?.let { Callout(describeProblem(lang, it), Tone.ERROR) }
            }
            if (stub == null && isSnes) {
                if (chipChoice?.generic == true) {
                    LabeledField(t(S.LBL_FLASH_TYPE)) {
                        ComboBox(value = flashType, modifier = Modifier.fillMaxWidth()) { close ->
                            SnesLayouts.FLASH_TYPES.keys.forEach { k -> DropdownMenuItem(text = { Text(k) }, onClick = { close(); flashType = k }) }
                        }
                    }
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedTextField(flashMb, { flashMb = it.filter(Char::isDigit).take(1) }, label = { Text(t(S.LBL_FLASH_MB)) }, singleLine = true, modifier = Modifier.width(120.dp))
                        if (flashType in SnesLayouts.NEED_SECTOR) {
                            OutlinedTextField(sectorKb, { sectorKb = it.filter(Char::isDigit).take(5) }, label = { Text(t(S.LBL_SECTOR_KB)) }, singleLine = true, modifier = Modifier.width(140.dp))
                            OutlinedTextField(bufferBytes, { bufferBytes = it.filter(Char::isDigit).take(3) }, label = { Text(t(S.LBL_BUFFER)) }, singleLine = true, modifier = Modifier.width(140.dp))
                        }
                    }
                } else {
                    LabeledField(t(S.LBL_LAYOUT)) {
                        ComboBox(value = snesLayout, modifier = Modifier.fillMaxWidth()) { close ->
                            SnesLayouts.NAMES.keys.forEach { k -> DropdownMenuItem(text = { Text(k) }, onClick = { close(); snesLayout = k }) }
                        }
                    }
                    if (snesLayout == "1x") LabeledField(t(S.LBL_CAPACITY)) {
                        ComboBox(value = if (snesCapacity.isEmpty()) t(S.LBL_CAPACITY_AUTO) else "$snesCapacity KB", modifier = Modifier.fillMaxWidth()) { close ->
                            DropdownMenuItem(text = { Text(t(S.LBL_CAPACITY_AUTO)) }, onClick = { close(); snesCapacity = "" })
                            RomImages.SNES_CAPACITIES_KB.forEach { c -> DropdownMenuItem(text = { Text("$c KB") }, onClick = { close(); snesCapacity = c.toString() }) }
                        }
                    }
                }
            }
            if (stub == null && canWriteRom) CheckRow(verifyRom, { verifyRom = it; Prefs.verifyRom = it }, t(S.VERIFY_AFTER))
            Text(if (stub == null && canWriteRom) (if (info?.writeRom == false && connected) t(S.ROM_NO_FW) else t(if (isSnes) S.ROM_WRITE_HINT_SNES else if (isMd) S.ROM_WRITE_HINT_MD else if (isGba) S.ROM_WRITE_HINT_GBA else if (isAcan) S.ROM_WRITE_HINT_ACAN else if (isPce) S.ROM_WRITE_HINT_PCE else if (isWs) S.ROM_WRITE_HINT_WW else if (isCps3) S.ROM_WRITE_HINT_CPS3 else if (isGb) S.ROM_WRITE_HINT_GB else S.ROM_WRITE_HINT)) else t(S.ROM_ONLY_NES),
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
        }
    }
    val pendingCard: @Composable () -> Unit = {
        pending?.let { p ->
            SectionCard("${t(S.PENDING_TITLE)}: ${p.label}, ${p.data.size} ${t(S.BYTES)}", container = MaterialTheme.colorScheme.tertiaryContainer, titleColor = MaterialTheme.colorScheme.onTertiaryContainer) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { deps.pickSave(t(S.CHOOSE_FILE), p.defaultName)?.let { savePending(it) } }) { Text(t(S.SAVE_AS)) }
                    OutlinedButton(onClick = { pending = null }) { Text(t(S.DISCARD)) }
                }
            }
        }
    }

    Column(
        Modifier.fillMaxSize().background(MaterialTheme.colorScheme.surface).focusRequester(focus).focusable().onPreviewKeyEvent { ev ->
            if (ev.type != KeyEventType.KeyDown) return@onPreviewKeyEvent false
            when {
                ev.key == Key.Escape && busy -> { actAbort(); true }
                ev.isCtrlPressed && ev.key == Key.D && connected && !busy -> { actDetect(); true }
                ev.isCtrlPressed && ev.key == Key.R && connected && !busy -> { actDumpRom(); true }
                ev.isCtrlPressed && ev.key == Key.S && connected && !busy -> { actReadSave(); true }
                ev.isCtrlPressed && (ev.key == Key.Equals || ev.key == Key.Plus || ev.key == Key.NumPadAdd) -> { onFontPercent(ZOOM_STEPS.firstOrNull { it > fontPercent } ?: fontPercent); true }
                ev.isCtrlPressed && (ev.key == Key.Minus || ev.key == Key.NumPadSubtract) -> { onFontPercent(ZOOM_STEPS.lastOrNull { it < fontPercent } ?: fontPercent); true }
                ev.isCtrlPressed && (ev.key == Key.Zero || ev.key == Key.NumPad0) -> { onFontPercent(100); true }
                else -> false
            }
        },
    ) {
        // cabeçalho: título, estado da conexão e configurações; o aviso de segurança fica logo abaixo, sempre visível
        Row(Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 16.dp), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(t(S.TITLE), style = MaterialTheme.typography.headlineSmall, modifier = Modifier.weight(1f))
            StatusPill(connected, if (connected) "${t(S.STATUS_CONNECTED)}: ${info?.firmware ?: ""}${if (info?.mock == true) " — ${t(S.MOCK_MODE)}" else ""}" else t(S.STATUS_DISCONNECTED))
            OutlinedButton(onClick = { showSettings = !showSettings }) { Text((if (showSettings) "▾ " else "▸ ") + t(S.SETTINGS)) }
        }
        Box(Modifier.padding(horizontal = 24.dp)) { Callout(t(S.ONE_CART_ONLY), Tone.ERROR) }

        // área central: rola se a janela for pequena; duas colunas quando larga (conexão à esquerda, trabalho à direita), uma coluna quando estreita
        BoxWithConstraints(Modifier.weight(1f).fillMaxWidth()) {
            val wide = maxWidth >= 840.dp
            Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Column(Modifier.widthIn(max = 1120.dp).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    if (showSettings) SettingsPanel(lang, { lang = it; Prefs.lang = it.tag }, fontPercent, onFontPercent, dbPaths, dbStatus, dbLoading, { addDatabase() }, { loadDatabases(emptyList()) })
                    if (firstRun) FirstRunCard(lang) { firstRun = false; Prefs.firstRunDone = true }
                    if (wide) Row(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.Top) {
                        Column(Modifier.weight(0.38f), verticalArrangement = Arrangement.spacedBy(16.dp)) { connectionCard(); if (connected && info?.selftest == true) selftestCard(); if (connected) clockCard(); firmwareCard(); headerCard() }
                        Column(Modifier.weight(0.62f), verticalArrangement = Arrangement.spacedBy(16.dp)) { pendingCard(); cartridgeCard(); readCard(); writeCard() }
                    } else Column(verticalArrangement = Arrangement.spacedBy(16.dp)) { connectionCard(); pendingCard(); cartridgeCard(); readCard(); writeCard(); if (connected && info?.selftest == true) selftestCard(); if (connected) clockCard(); firmwareCard(); headerCard() }
                }
            }
        }

        // painel de estado: sempre visível (etapa, progresso, última mensagem e registro)
        Surface(tonalElevation = 3.dp, modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(t(stage ?: S.STAGE_IDLE), style = MaterialTheme.typography.titleSmall)
                    if (busy && elapsed > 0) Text(f(S.ELAPSED, "%d:%02d".format(Locale.ROOT, elapsed / 60, elapsed % 60)), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                    if (speed.isNotEmpty()) Text(speed, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
                }
                val pct = if (busy) progress else 0f
                val barDesc = t(stage ?: S.STAGE_IDLE); val barState = if (pct == null) t(S.A11Y_WORKING) else f(S.A11Y_PROGRESS, (pct * 100).toInt())
                val barMod = Modifier.fillMaxWidth().height(6.dp).semantics { contentDescription = barDesc; stateDescription = barState }
                if (pct == null) LinearProgressIndicator(modifier = barMod, strokeCap = androidx.compose.ui.graphics.StrokeCap.Round)
                else LinearProgressIndicator(progress = { pct }, modifier = barMod, strokeCap = androidx.compose.ui.graphics.StrokeCap.Round)
                if (slowNote && busy) Text("⏳ " + t(S.SLOW_NOTE), style = MaterialTheme.typography.bodyMedium)
                if (busy && (stage == S.STAGE_WRITING_ROM || stage == S.STAGE_ERASING)) Callout(t(S.FLASH_ABORT_WARN), Tone.WARN)
                if (lastMessage.isNotEmpty()) Text(lastMessage, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, style = MaterialTheme.typography.bodyLarge,
                    color = if (lastMessage.startsWith(t(S.ERR_PREFIX) + ":")) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = { logOpen = !logOpen }) { Text((if (logOpen) "▾ " else "▸ ") + t(S.LOG), style = MaterialTheme.typography.titleSmall) }
                    Spacer(Modifier.weight(1f))
                    TextButton(enabled = log.isNotEmpty(), onClick = { copyLog() }) { Text(t(S.COPY_LOG)) }
                    TextButton(enabled = log.isNotEmpty(), onClick = { saveLog() }) { Text(t(S.SAVE_LOG)) }
                }
                if (logOpen) SelectionContainer {
                    Column(Modifier.fillMaxWidth().height(88.dp).background(MaterialTheme.colorScheme.surfaceContainerLowest, RoundedCornerShape(8.dp)).padding(8.dp).verticalScroll(logScroll)) {
                        log.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
                    }
                }
            }
        }
    }

    if (voltReq) {                       // 5 V sobre cartucho marcado como 3,3 V: alerta vermelho e confirmação (D138)
        AlertDialog(
            onDismissRequest = { voltReq = false },
            title = { Text(t(S.VOLT_WARN_TITLE), color = MaterialTheme.colorScheme.error, fontWeight = FontWeight.Bold) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(t(S.VOLT_WARN_1), fontWeight = FontWeight.Bold)
                    Text(t(S.VOLT_WARN_2), color = MaterialTheme.colorScheme.error)
                    Text(t(S.VOLT_WARN_3))
                }
            },
            confirmButton = { OutlinedButton(onClick = { voltReq = false; actVoltage(5) }, colors = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error)) { Text(t(S.VOLT_CONFIRM)) } },
            dismissButton = { Button(onClick = { voltReq = false }) { Text(t(S.CANCEL)) } },       // o botão destacado é o seguro: cancelar
        )
    }

    romReq?.let { req ->
        AlertDialog(
            onDismissRequest = { romReq = null },
            title = { Text(t(S.CONFIRM_ROM_TITLE)) },
            text = { Text(f(S.CONFIRM_ROM_BODY, req.file.name, "PRG ${req.image.prgKb} KB, CHR ${req.image.chrKb} KB", req.chip.label) + (req.limitWarn?.let { "\n\n$it" } ?: "")) },
            confirmButton = { Button(onClick = { romReq = null; actRomWriteConfirmed(req) }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.WRITE_ROM)) } },
            dismissButton = { OutlinedButton(onClick = { romReq = null }) { Text(t(S.CANCEL)) } },
        )
    }

    if (gbmAskErase) {
        AlertDialog(
            onDismissRequest = { gbmAskErase = false },
            title = { Text(t(S.CONFIRM_ROM_TITLE)) },
            text = { Text(t(S.GBM_CONFIRM_ERASE)) },
            confirmButton = { Button(onClick = { gbmAskErase = false; actGbmErase() }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.GBM_ERASE)) } },
            dismissButton = { OutlinedButton(onClick = { gbmAskErase = false }) { Text(t(S.CANCEL)) } },
        )
    }

    fpReq?.let { req ->
        AlertDialog(
            onDismissRequest = { fpReq = null },
            title = { Text(t(S.CONFIRM_ROM_TITLE)) },
            text = { Text(if (req.file == null) f(S.FP_CONFIRM_ERASE, req.job.prgKb) else f(S.FP_CONFIRM_WRITE, req.file.name, "${req.job.rom.size / 1024} KB")) },
            confirmButton = { Button(onClick = { fpReq = null; actFpConfirmed(req) }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(if (req.file == null) S.FP_ERASE else S.FP_WRITE)) } },
            dismissButton = { OutlinedButton(onClick = { fpReq = null }) { Text(t(S.CANCEL)) } },
        )
    }

    boardReq?.let { req ->
        AlertDialog(
            onDismissRequest = { boardReq = null; say(t(S.BOARD_CANCELLED)) },
            title = { Text(f(S.BOARD_CONFIRM_TITLE, req.profile.label)) },
            text = { Text(f(S.BOARD_CONFIRM_BODY, req.profile.label, req.reasons, req.plan.image?.firmwareStr ?: "", req.plan.image?.hex?.name ?: "", req.port)) },
            confirmButton = { Button(onClick = { boardReq = null; actBoardConfirmed(req) }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.BOARD_CONFIRM_YES)) } },
            dismissButton = { OutlinedButton(onClick = { boardReq = null; say(t(S.BOARD_CANCELLED)) }) { Text(t(S.CANCEL)) } },
        )
    }

    fwReq?.let { req ->
        AlertDialog(
            onDismissRequest = { fwReq = null },
            title = { Text(t(S.FW_CONFIRM_TITLE)) },
            text = { Text(f(S.FW_CONFIRM_BODY, req.hex.name, req.port)) },
            confirmButton = { Button(onClick = { fwReq = null; actFwConfirmed(req) }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.FW_FLASH)) } },
            dismissButton = { OutlinedButton(onClick = { fwReq = null }) { Text(t(S.CANCEL)) } },
        )
    }

    dumpAsk?.let { st ->
        AlertDialog(
            onDismissRequest = { dumpAsk = null },
            title = { Text(f(S.DUMP_ASK_TITLE, system.name)) },
            text = { Text(f(S.DUMP_ASK_BODY, system.name, detectStatusText(st))) },
            confirmButton = { OutlinedButton(onClick = { dumpAsk = null; actDumpRom(force = true) }) { Text(t(S.DUMP_ASK_YES)) } },
            dismissButton = { Button(onClick = { dumpAsk = null }) { Text(t(S.CANCEL)) } },       // o botão destacado é o seguro: cancelar
        )
    }

    headerEdit?.let { h ->
        RomHeaderDialog(lang, h, RomFileDeps(db, { deps.pickOpen(t(S.RF_COVER_PICK)) }, deps.fetch) { loadDatabases(dbPaths) }, { name -> deps.pickSave(t(S.CHOOSE_FILE), name) }, { file, crc ->
            headerEdit = null
            say("${t(S.SAVED_TO)} ${file.path}, CRC32 ${"%08X".format(crc)}")
        }) { headerEdit = null }
    }
    if (ramTestAsk) {
        AlertDialog(
            onDismissRequest = { ramTestAsk = false },
            title = { Text(t(S.RAMTEST_BUTTON)) },
            text = { Text(t(S.RAMTEST_BODY)) },
            confirmButton = { Button(onClick = { ramTestAsk = false; actRamTest() }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.RAMTEST_BUTTON)) } },
            dismissButton = { OutlinedButton(onClick = { ramTestAsk = false }) { Text(t(S.CANCEL)) } },
        )
    }
    writeReq?.let { req ->
        AlertDialog(
            onDismissRequest = { writeReq = null },
            title = { Text(t(S.CONFIRM_WRITE_TITLE)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(f(S.CONFIRM_WRITE_BODY, req.file.name, req.data.size, system.name))
                    CheckRow(backupFirst, { backupFirst = it }, t(S.BACKUP_FIRST))
                    CheckRow(verifySave, { verifySave = it }, t(S.VERIFY_SAVE_AFTER))
                }
            },
            confirmButton = { Button(onClick = { writeReq = null; actWriteConfirmed(req) }, colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error)) { Text(t(S.WRITE)) } },
            dismissButton = { OutlinedButton(onClick = { writeReq = null }) { Text(t(S.CANCEL)) } },
        )
    }
}

private fun logText(info: DeviceInfo?, log: List<String>): String =
    (listOf("oscr_minimal GUI $APP_VERSION", "java ${System.getProperty("java.version")} / ${System.getProperty("os.name")} ${System.getProperty("os.version")}",
        info?.let { "firmware ${it.firmware} proto ${it.proto} flags 0x${it.flags.toString(16)} sistemas 0x${it.systemsMask.toString(16)} payload ${it.maxPayload}" } ?: "firmware: -", "") + log).joinToString("\n") + "\n"

fun describeProblem(lang: Lang, p: Problem): String { val a = p.arg; return if (a != null) I18n.f(lang, p.key, a) else I18n.t(lang, p.key) }

@Composable
fun FirstRunCard(lang: Lang, onDismiss: () -> Unit) {
    fun t(k: S) = I18n.t(lang, k)
    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(t(S.FIRST_RUN_TITLE), style = MaterialTheme.typography.titleSmall)
            listOf(S.FIRST_RUN_1, S.FIRST_RUN_2, S.FIRST_RUN_3, S.FIRST_RUN_4).forEach { Text(t(it), style = MaterialTheme.typography.bodyMedium) }
            OutlinedButton(onClick = onDismiss) { Text(t(S.FIRST_RUN_DISMISS)) }
        }
    }
}

@Composable
private fun Section(title: String, content: @Composable ColumnScope.() -> Unit) {
    var open by remember { mutableStateOf(true) }
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        TextButton(onClick = { open = !open }) { Text((if (open) "▾ " else "▸ ") + title, style = MaterialTheme.typography.titleSmall) }
        if (open) content()
    }
}

/** Configurações: idioma, base de dados de jogos e ajuda (a ajuda e o idioma deixaram a tela principal). */
@Composable
private fun SettingsPanel(lang: Lang, onLang: (Lang) -> Unit, fontPercent: Int, onFontPercent: (Int) -> Unit, dbPaths: List<String>, dbStatus: String, dbLoading: Boolean, onAddDb: () -> Unit, onClearDb: () -> Unit) {
    fun t(k: S) = I18n.t(lang, k)
    var helpOpen by remember { mutableStateOf(false) }
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(t(S.SETTINGS), style = MaterialTheme.typography.titleMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(t(S.LANGUAGE))
                Lang.entries.forEach { l -> FilterChip(selected = lang == l, onClick = { onLang(l) }, label = { Text(l.label) }) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(t(S.FONT_SIZE), Modifier.weight(1f, fill = false))
                ZOOM_STEPS.forEach { z -> FilterChip(selected = fontPercent == z, onClick = { onFontPercent(z) }, label = { Text("$z%") }) }
            }
            HorizontalDivider()
            Text(t(S.DB_TITLE), style = MaterialTheme.typography.titleSmall)
            Text(t(S.DB_HINT), style = MaterialTheme.typography.bodyMedium)
            dbPaths.forEach { Text("• $it", style = MaterialTheme.typography.bodySmall) }
            Text(dbStatus, style = MaterialTheme.typography.bodyMedium)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !dbLoading, onClick = onAddDb) { Text(t(S.DB_CHOOSE)) }
                OutlinedButton(enabled = dbPaths.isNotEmpty() && !dbLoading, onClick = onClearDb) { Text(t(S.DB_CLEAR)) }
            }
            HorizontalDivider()
            TextButton(onClick = { helpOpen = !helpOpen }) { Text((if (helpOpen) "▾ " else "▸ ") + t(S.HELP_BUTTON), style = MaterialTheme.typography.titleSmall) }
            if (helpOpen) HelpPanel(lang)
        }
    }
}

internal enum class Tone { INFO, WARN, ERROR }

/** Idioma atual, para componentes soltos (avisos) dizerem "Erro"/"Aviso" ao leitor de tela. */
private object CurrentLang { var value by mutableStateOf(Lang.EN) }

/** Cartão com título: agrupa o que é do mesmo assunto (proximidade) e dá um nível de hierarquia. */
@Composable
internal fun SectionCard(title: String, container: Color = MaterialTheme.colorScheme.surfaceContainerLow, titleColor: Color = MaterialTheme.colorScheme.onSurface, content: @Composable ColumnScope.() -> Unit) {
    Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = container)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, color = titleColor)
            content()
        }
    }
}

/** Rótulo pequeno acima do campo (padrão único para todos os campos do formulário). */
@Composable
internal fun LabeledField(label: String, content: @Composable ColumnScope.() -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.outline)
        CompositionLocalProvider(LocalFieldLabel provides label) { content() }
    }
}

/** Rótulo do campo em volta, para o leitor de tela dizer qual é a lista suspensa. */
private val LocalFieldLabel = compositionLocalOf { "" }

/** Passos do zoom da interface, em %. */
private val SNES_ACC_NAMES: Map<String, String> = mapOf("sufami-a" to "Sufami Turbo (A)", "sufami-b" to "Sufami Turbo (B)", "gpc" to "Game Processor RAM (GPC)",
    "bsx-pack" to "BS-X Memory Pack (ROM)", "bsx-sram" to "BS-X SRAM", "sfm-flash" to "SF Memory (flash 4 MB)", "sfm-map" to "SF Memory (mapeamento)") + (0..6).associate { "sfm-game-$it" to "SF Memory (jogo ${it + 1})" }      // nomes próprios
private val SNES_TYPE_NAMES = mapOf("lorom" to "LoROM", "hirom" to "HiROM", "sa1" to "SA-1", "exhirom" to "ExHiROM")      // nomes próprios: iguais em todos os idiomas
private val ZOOM_STEPS = listOf(100, 125, 150, 175, 200)

/** Caixa de seleção com o rótulo no mesmo alvo: o leitor de tela lê "rótulo, caixa de seleção, marcada" e o clique no texto também marca. */
@Composable
private fun CheckRow(checked: Boolean, onChange: (Boolean) -> Unit, label: String) {
    Row(Modifier.toggleable(value = checked, role = Role.Checkbox, onValueChange = onChange).heightIn(min = 40.dp), verticalAlignment = Alignment.CenterVertically) {
        Checkbox(checked, null)
        Text(label, style = MaterialTheme.typography.bodyMedium)
    }
}

/** Aviso em linha, com cor por gravidade, no lugar de texto vermelho solto. */
@Composable
internal fun Callout(text: String, tone: Tone) {
    val cs = MaterialTheme.colorScheme
    val (bg, fg, icon) = when (tone) {
        Tone.ERROR -> Triple(cs.errorContainer, cs.onErrorContainer, "⚠")
        Tone.WARN -> Triple(cs.tertiaryContainer, cs.onTertiaryContainer, "⚠")
        Tone.INFO -> Triple(cs.secondaryContainer, cs.onSecondaryContainer, "ℹ")
    }
    val lang = CurrentLang.value
    val toneName = I18n.t(lang, when (tone) { Tone.ERROR -> S.A11Y_ERROR; Tone.WARN -> S.A11Y_WARNING; Tone.INFO -> S.A11Y_INFO })
    Row(Modifier.fillMaxWidth().background(bg, RoundedCornerShape(12.dp)).padding(horizontal = 12.dp, vertical = 10.dp)
        .semantics(mergeDescendants = true) { contentDescription = "$toneName: $text"; if (tone == Tone.ERROR) liveRegion = LiveRegionMode.Assertive },
        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(icon, color = fg)
        Text(text, color = fg, style = MaterialTheme.typography.bodyMedium)
    }
}

/** Estado da conexão como "pílula": cor e ponto, não só texto. */
@Composable
private fun StatusPill(connected: Boolean, text: String) {
    val color = if (connected) Color(0xFF2E7D32) else MaterialTheme.colorScheme.outline
    Row(Modifier.background(color.copy(alpha = 0.12f), CircleShape).padding(horizontal = 12.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(8.dp).background(color, CircleShape))
        Text(text, style = MaterialTheme.typography.labelLarge, color = color)
    }
}

/** Combo box: botão com o valor atual e um menu; [content] recebe a função que fecha o menu. */
@Composable
internal fun ComboBox(value: String, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable ColumnScope.(close: () -> Unit) -> Unit) {
    var open by remember { mutableStateOf(false) }
    val label = LocalFieldLabel.current
    Box(modifier) {
        // leitor de tela: "rótulo: valor, lista suspensa" (o rótulo vem do LabeledField em volta)
        OutlinedButton(enabled = enabled, onClick = { open = true }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp).semantics { role = Role.DropdownList; contentDescription = if (label.isEmpty()) value else "$label: $value" }) {
            Text(value, Modifier.weight(1f), maxLines = 1); Text("▾")
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }, modifier = Modifier.heightIn(max = 420.dp)) { content { open = false } }
    }
}

/** Sistemas suportados, depois (sob um título) os stubs dos outros cartuchos do OSCR, que só mostram um aviso. */
private val collator: java.text.Collator = java.text.Collator.getInstance(Locale.ROOT)   // ordem alfabética que ignora maiúsculas e acentos (Pokémon vem com o P)

@Composable
private fun SystemPicker(systems: List<CartSystem>, selected: CartSystem, stub: PlannedSystem?, adapterTitle: String, soonTitle: String, onSystem: (CartSystem) -> Unit, onStub: (PlannedSystem) -> Unit) {
    ComboBox(value = stub?.label ?: selected.name, modifier = Modifier.fillMaxWidth()) { close ->
        val (needAdapter, direct) = systems.sortedWith(compareBy(collator) { it.name }).partition { it.needsAdapter }
        direct.forEach { s -> DropdownMenuItem(text = { Text(s.name) }, onClick = { close(); onSystem(s) }) }
        if (needAdapter.isNotEmpty()) {
            HorizontalDivider()
            Text(adapterTitle, Modifier.padding(horizontal = 12.dp, vertical = 6.dp), style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.outline)
            needAdapter.forEach { s -> DropdownMenuItem(text = { Text(s.name) }, onClick = { close(); onSystem(s) }) }
        }
        HorizontalDivider()
        Text(soonTitle, Modifier.padding(horizontal = 12.dp, vertical = 6.dp), style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.outline)
        PLANNED_SYSTEMS.sortedWith(compareBy(collator) { it.label }).forEach { p -> DropdownMenuItem(text = { Text(p.label) }, onClick = { close(); onStub(p) }) }
    }
}

@Composable
fun HelpPanel(lang: Lang) {
    fun t(k: S) = I18n.t(lang, k)
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            var query by remember { mutableStateOf("") }
            Text(t(S.HELP_TITLE), style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(query, { query = it }, label = { Text(t(S.HELP_SEARCH)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
            val use = HelpTopics.filter(lang, HelpTopics.use, query)
            val fix = HelpTopics.filter(lang, HelpTopics.fix, query)
            if (use.isEmpty() && fix.isEmpty()) Text(t(S.HELP_NO_RESULTS), Modifier.semantics { liveRegion = LiveRegionMode.Polite }, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.outline)
            if (use.isNotEmpty()) Section(t(S.HELP_USE_TITLE)) { use.forEach { Text("• " + t(it), style = MaterialTheme.typography.bodyMedium) } }
            if (fix.isNotEmpty()) Section(t(S.HELP_FIX_TITLE)) { fix.forEach { Text("• " + t(it), style = MaterialTheme.typography.bodyMedium) } }
            Text(t(S.HELP_DOCS), style = MaterialTheme.typography.bodySmall)
        }
    }
}
