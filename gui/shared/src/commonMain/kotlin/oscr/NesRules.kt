// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** Um problema nos campos digitados: a chave do texto e um número para o marcador {0} (ou null). */
data class Problem(val key: S, val arg: Int? = null)

/**
 * Regras do firmware para os campos de tamanho e mapper (iguais a oscr_carts_nes.cpp e docs/referencia/protocolo.md), para avisar enquanto o usuário
 * digita em vez de só depois do envio. O firmware continua sendo a palavra final (erro 0x0002 ou 0x0004).
 */
/** Uma placa comum do NES: o nome técnico (igual em todos os idiomas) e os campos que ela preenche. */
data class NesPreset(val name: String, val mapper: Int, val prgKb: Int, val chrKb: Int, val ramKb: Int = 0)

object Rules {
    /**
     * Placas comuns, para quem não acha o jogo na base. Cada uma passa por [nes] e [nesRam] (teste em RevisaoTest), então o firmware as aceita.
     * RAM 0 = sem PRG-RAM com bateria (o campo fica em 0, que o firmware lê como 8 KB só quando o mapper tem save).
     */
    val nesPresets: List<NesPreset> = listOf(
        NesPreset("NROM-128 (16 KB PRG, 8 KB CHR)", 0, 16, 8),
        NesPreset("NROM-256 (32 KB PRG, 8 KB CHR)", 0, 32, 8),
        NesPreset("CNROM (32 KB PRG, 32 KB CHR)", 3, 32, 32),
        NesPreset("UxROM (128 KB PRG, CHR-RAM)", 2, 128, 0),
        NesPreset("UxROM (256 KB PRG, CHR-RAM)", 2, 256, 0),
        NesPreset("AxROM (128 KB PRG, CHR-RAM)", 7, 128, 0),
        NesPreset("GxROM (64 KB PRG, 16 KB CHR)", 66, 64, 16),
        NesPreset("MMC1 SNROM (128 KB PRG, CHR-RAM, 8 KB RAM)", 1, 128, 0, 8),
        NesPreset("MMC1 SxROM (256 KB PRG, 128 KB CHR)", 1, 256, 128),
        NesPreset("MMC3 TxROM (128 KB PRG, 128 KB CHR)", 4, 128, 128),
        NesPreset("MMC3 TxROM (256 KB PRG, 256 KB CHR)", 4, 256, 256),
        NesPreset("MMC3 TKROM (256 KB PRG, 256 KB CHR, 8 KB RAM)", 4, 256, 256, 8),
        NesPreset("MMC5 ExROM (512 KB PRG, 256 KB CHR, 32 KB RAM)", 5, 512, 256, 32),
    )

    val mapperNames: Map<Int, String> = mapOf(
        0 to "NROM", 1 to "MMC1", 2 to "UxROM", 3 to "CNROM", 4 to "MMC3", 5 to "MMC5", 7 to "AxROM", 9 to "MMC2", 10 to "MMC4",
        11 to "Color Dreams", 33 to "Taito TC0190", 48 to "Taito TC0190", 66 to "GxROM", 69 to "FME-7", 70 to "Jaleco/Bandai", 71 to "Camerica",
        75 to "VRC1", 78 to "Irem 74HC161", 79 to "NINA-003/006", 87 to "Jaleco JF-xx", 118 to "TxSROM", 206 to "Namco 108",
        13 to "CPROM", 30 to "UNROM 512", 34 to "BxROM/NINA-001", 67 to "Sunsoft 3", 68 to "Sunsoft 4", 72 to "Jaleco JF-17", 73 to "VRC3", 86 to "Jaleco JF-13",
        92 to "Jaleco JF-19", 93 to "Sunsoft 2", 94 to "UN1ROM", 140 to "Jaleco JF-11/14", 152 to "Bandai 74161", 180 to "UNROM invertido", 184 to "Sunsoft 1",
        16 to "Bandai FCG", 159 to "Bandai FCG (24C01)", 18 to "Jaleco SS8806", 19 to "Namco 163", 32 to "Irem G-101", 65 to "Irem H-3001", 80 to "Taito X1-005",
        82 to "Taito X1-017", 85 to "VRC7", 153 to "Bandai (CHR-RAM)", 154 to "Namco 3453", 155 to "MMC1A", 207 to "Taito X1-005 (var.)",
        21 to "VRC4a/c", 22 to "VRC2a", 23 to "VRC2b/VRC4e", 24 to "VRC6a", 25 to "VRC2c/VRC4b/d", 26 to "VRC6b",
    )

    /** (PRG máx., CHR máx.) em KB por mapper, como no `probe` do firmware. */
    private val limits: Map<Int, Pair<Int, Int>> = mapOf(
        1 to (256 to 128), 4 to (512 to 256), 5 to (1024 to Int.MAX_VALUE), 9 to (128 to 128), 10 to (256 to 128), 11 to (128 to 128),
        33 to (256 to 256), 48 to (256 to 256), 66 to (128 to 32), 69 to (512 to 256), 70 to (256 to 128), 75 to (128 to 128), 78 to (128 to 128),
        79 to (64 to 64), 87 to (32 to 32), 118 to (512 to 256), 206 to (128 to 64),
        13 to (32 to 0), 30 to (512 to 0), 34 to (512 to 64), 67 to (128 to 128), 68 to (256 to 256), 72 to (128 to 128), 73 to (128 to 0), 86 to (128 to 64), 92 to (256 to 128),
        93 to (128 to 0), 94 to (128 to 0), 140 to (128 to 128), 152 to (128 to 128), 180 to (128 to 0), 184 to (32 to 32),
        155 to (256 to 128), 16 to (256 to 256), 159 to (256 to 256), 18 to (256 to 256), 19 to (256 to 256), 65 to (256 to 256), 32 to (256 to 128),
        80 to (128 to 256), 82 to (128 to 256), 21 to (256 to 256), 22 to (256 to 128), 23 to (256 to 256), 24 to (256 to 128), 25 to (256 to 256), 26 to (256 to 256), 207 to (256 to 128), 85 to (512 to 128), 153 to (512 to 0), 154 to (128 to 128),
    )
    private val chrRam = setOf(2, 7, 71, 13, 30, 73, 93, 94, 180, 153)
    private val chrRom = setOf(79, 87, 78, 75, 70, 33, 48, 118, 206, 67, 68, 72, 92, 86, 140, 152, 184, 16, 159, 18, 32, 65, 80, 82, 154, 207, 21, 22, 23, 24, 25, 26)
    private val prg32 = setOf(7, 11, 66, 79, 34, 86, 140, 13)

    fun mapperName(m: Int): String? = mapperNames[m]

    /** null = campos aceitáveis. Mapper 0 com PRG 0 é o modo automático. */
    fun nes(mapper: Int, prg: Int, chr: Int): Problem? {
        if (mapper == 0 && prg == 0 && chr == 0) return null
        if (mapper !in mapperNames) return Problem(S.V_UNSUPPORTED_MAPPER, mapper)
        if (prg == 0) return Problem(S.V_PRG_REQUIRED)
        if (prg % 16 != 0) return Problem(S.V_PRG_MULTIPLE16)
        if (mapper in prg32 && prg % 32 != 0) return Problem(S.V_PRG_MULTIPLE32)
        if (chr % 8 != 0) return Problem(S.V_CHR_MULTIPLE8)
        if (mapper in chrRam && chr != 0) return Problem(S.V_NO_CHR)
        if (mapper in chrRom && chr == 0) return Problem(S.V_NEEDS_CHR)
        limits[mapper]?.let { (p, c) ->
            if (prg > p) return Problem(S.V_TOO_BIG_PRG, p)
            if (chr > c) return Problem(S.V_TOO_BIG_CHR, c)
        }
        return null
    }

    /** RAM do save do NES: 0 (8 KB), 8, 16 ou 32; 16 e 32 só nos mappers 1 e 5; 1 = os 128 bytes de RAM interna do mapper 19 (D184). */
    fun nesRam(mapper: Int, ram: Int): Problem? = when {
        ram == 0 || ram == 8 -> null
        ram == 1 && mapper == 19 -> null
        (ram == 16 || ram == 32) && (mapper == 1 || mapper == 5) -> null
        else -> Problem(S.V_RAM_VALUES)
    }

    /** Campo "Tamanho da ROM" do SNES (vale para todos os tipos; troca o tamanho lido do cabeçalho) e do Mega Drive. */
    fun romSize(system: CartSystem, kb: Int): Problem? = when (system) {
        CartSystem.SNES -> if (kb == 0 || (kb % 64 == 0 && kb <= 8064)) null else Problem(S.V_SNES_SIZE)
        CartSystem.MD -> if (kb == 0 || kb in 32..8192) null else Problem(S.V_MD_SIZE)
        CartSystem.NGP -> if (kb in setOf(0, 512, 1024, 2048, 4096)) null else Problem(S.V_NGP_SIZE)     // 0 = pelo ID do chip (NgpCore.h)
        CartSystem.VECTREX -> if (kb in setOf(4, 8, 12, 16, 32, 64)) null else Problem(S.V_VECTREX_SIZE)     // o cartucho não informa o tamanho (VecCore.h)
        CartSystem.JAGUAR -> if (kb in setOf(1024, 2048, 4096)) null else Problem(S.V_JAGUAR_SIZE)     // o cartucho não informa o tamanho (AtariCore.h, `jag::sizeIndex`)
        CartSystem.SUPERVISION -> if (kb in setOf(32, 64, 512)) null else Problem(S.V_SUPERVISION_SIZE)     // o cartucho não informa o tamanho (SvCore.h)
        CartSystem.PV1000 -> if (kb in setOf(8, 16)) null else Problem(S.V_PV1000_SIZE)     // o cartucho não informa o tamanho (PvCore.h)
        CartSystem.ODYSSEY2 -> if (kb in setOf(2, 4, 8, 12, 16)) null else Problem(S.V_ODY2_SIZE)     // o cartucho não informa o tamanho (OdyCore.h)
        CartSystem.VSMILE -> if (kb in setOf(4096, 6144, 8192, 16384)) null else Problem(S.V_VSMILE_SIZE)     // o cartucho não informa o tamanho (VsmCore.h)
        CartSystem.LEAPSTER -> if (kb in setOf(4096, 8192, 16384)) null else Problem(S.V_LEAPSTER_SIZE)     // o cartucho não informa o tamanho (LeapCore.h)
        CartSystem.SUPERCAN -> if (kb == 0 || (kb % 512 == 0 && kb <= 8192)) null else Problem(S.V_SUPERACAN_SIZE)     // 0 = a assinatura em $2000 diz (AcanCore.h)
        CartSystem.LOOPY -> if (kb == 0 || (kb % 512 == 0 && kb <= 4096)) null else Problem(S.V_LOOPY_SIZE)     // 0 = o cabeçalho diz (LoopyCore.h)
        CartSystem.VB -> if (kb == 0 || kb in setOf(64, 512, 1024, 2048, 4096)) null else Problem(S.V_VB_SIZE)     // 0 = o serial do cabeçalho diz (VbCore.h)
        CartSystem.WS -> if (kb == 0 || (kb % 64 == 0 && kb <= 16384)) null else Problem(S.V_WS_SIZE)     // 0 = o cabeçalho diz (WsCore.h)
        CartSystem.JAMMER -> if (kb in setOf(1024, 2048, 4096)) null else Problem(S.V_JAMMER_SIZE)     // o cartucho não informa o tamanho (LjCore.h)
        CartSystem.TRS80 -> if (kb in setOf(2, 4, 8, 10, 16, 32, 64, 128)) null else Problem(S.V_TRS80_SIZE)     // o cartucho não informa o tamanho (TrsCore.h)
        CartSystem.CHANNELF -> if (kb in setOf(2, 3, 4, 6)) null else Problem(S.V_CHANNELF_SIZE)     // o cartucho não informa o tamanho (ChfCore.h)
        CartSystem.ASTROCADE -> if (kb in setOf(2, 4, 8)) null else Problem(S.V_ASTROCADE_SIZE)     // o cartucho não informa o tamanho (BallyCore.h)
        CartSystem.PYUUTA -> if (kb in setOf(8, 16, 32)) null else Problem(S.V_PYUUTA_SIZE)     // o cartucho não informa o tamanho (PyuCore.h)
        CartSystem.RCA2 -> if (kb == 1) null else Problem(S.V_RCA2_SIZE)     // o cartucho não informa o tamanho; o readROM do OSCR lê 1 KB (RcaCore.h)
        CartSystem.ARCADIA -> if (kb in setOf(2, 4, 6, 8)) null else Problem(S.V_ARCADIA_SIZE)     // o cartucho não informa o tamanho (ArcCore.h)
        CartSystem.COLECO -> if (kb in setOf(8, 12, 16, 20, 24, 32)) null else Problem(S.V_COLECO_SIZE)     // o cartucho não informa o tamanho (ColvCore.h)
        else -> null
    }

    /** Atari 2600 (F-20, D206): o mapper tem que ser um dos ids do `readROM` do OSCR. */
    fun a2600(mapper: Int): Problem? = if (A2600.byId(mapper) != null) null else Problem(S.V_A2600_MAPPER)

    /** Atari 5200 e 7800 (F-20, D209): o mapper tem que ser um dos ids do `readROM` do OSCR e, nos que pedem tamanho, o `prg` tem que ser um dos aceitos. */
    fun atari(system: CartSystem, mapper: Int, kb: Int): Problem? {
        val m = Atari.mappers(system).firstOrNull { it.id == mapper } ?: return Problem(S.V_ATARI_MAPPER)
        return if (m.sized.isEmpty() || kb in m.sized || (kb == 0 && m.default != 0)) null else Problem(S.V_ATARI_SIZE)
    }

    /** Atari 8 bits (D210): o slot direito ignora o tamanho; o esquerdo pede um dos tamanhos da tabela do núcleo. */
    /** Odyssey 2 (F-20, D226): mapper 0 (A10 sem ligação) com 2, 4, 8, 12 ou 16 KB; mapper 1 (A10 ligado) só com 4 KB, como `OdyCore.h` (`argsValid`). */
    fun odyssey2(mapper: Int, kb: Int): Problem? = when {
        mapper == 1 && kb != 4 -> Problem(S.V_ODY2_A10)
        mapper != 0 && mapper != 1 -> Problem(S.V_UNSUPPORTED_MAPPER, mapper)
        else -> romSize(CartSystem.ODYSSEY2, kb)
    }

    /** MSX (F-20, D230): mapper 0 a 14 e KB de ROM na faixa do mapper (Msx.kt, igual a MsxCore.h). */
    fun msx(mapper: Int, kb: Int): Problem? {
        val m = Msx.mapper(mapper) ?: return Problem(S.V_UNSUPPORTED_MAPPER, mapper)
        return if (kb in m.rom) null else Problem(S.V_MSX_SIZE)
    }

    /** MSX: KB de SRAM na faixa do mapper; 0 = o usuário ainda não pediu save (só a leitura do save confere). */
    fun msxRam(mapper: Int, kb: Int): Problem? {
        val m = Msx.mapper(mapper) ?: return Problem(S.V_UNSUPPORTED_MAPPER, mapper)
        return if (kb in m.ram) null else Problem(S.V_MSX_RAM)
    }

    /** VIC-20 (D256): mapa do núcleo e KB de cada bloco (o segundo é 0 nos mapas de um bloco só). */
    fun vic20(map: Int, kb1: Int, kb2: Int): Problem? = if (map !in Vic20.MAPS.indices) Problem(S.V_UNSUPPORTED_MAPPER, map) else if (Vic20.valid(map, kb1, kb2)) null else Problem(S.V_VIC20_SIZE)

    /** Commodore 64 (D257): mapper 0 a 21 do núcleo e KB que o `readROM` lê nele (C64.kt, igual a C64Core.h). */
    fun c64(mapper: Int, kb: Int): Problem? = if (C64.mapper(mapper) == null) Problem(S.V_UNSUPPORTED_MAPPER, mapper) else if (C64.valid(mapper, kb)) null else Problem(S.V_C64_SIZE)

    /** PC Engine (D267): modo 0 (HuCard) ou 1 (TurboChip) e tamanho 0 (o núcleo detecta) ou 1024 (forçado), como PceCore.h. */
    fun pce(mode: Int, kb: Int): Problem? = if (mode != 0 && mode != 1) Problem(S.V_UNSUPPORTED_MAPPER, mode) else if (kb == 0 || kb == 1024) null else Problem(S.V_PCE_SIZE)

    /** TI-99/4A (D273): `mapper` = parte (0 a 2 = CROM Normal, MBX, TI-CALC; 3 a 7 = GROM n), `prg` = KB da CROM Normal (4, 8, 12 ou 16). Igual a TiCore.h. */
    fun ti99Bytes(part: Int, kb: Int): Int = when (part) {
        0 -> if (kb in setOf(4, 8, 12, 16)) kb * 1024 else 0
        1, 2 -> if (kb == 0 || kb == 16) 16384 else 0
        in 3..7 -> 6144
        else -> 0
    }
    fun ti99(part: Int, kb: Int): Problem? = if (part !in 0..7) Problem(S.V_UNSUPPORTED_MAPPER, part) else if (ti99Bytes(part, kb) != 0) null else Problem(S.V_TI99_SIZE)

    fun intv(mapper: Int, kb: Int): Problem? = if (Intv.mapper(mapper) == null) Problem(S.V_UNSUPPORTED_MAPPER, mapper) else if (Intv.valid(mapper, kb)) null else Problem(S.V_INTV_SIZE)

    fun atari8(slot: Int, kb: Int): Problem? = if (Atari.a8Kb(slot, kb) != 0) null else Problem(S.V_A8_SIZE)

    /** Leitura do GBA 369-in-1 (F-18, D174): bloco (0 a 63) e tamanho em MB, as mesmas regras do firmware (Gba369.kt). */
    fun gba369(block: Int, mb: Int): Problem? = when (Gba369.errorKey(block, mb)) {
        null -> null
        "gba369.block" -> Problem(S.V_G369_BLOCK)
        "gba369.size0" -> Problem(S.V_G369_SIZE0)
        "gba369.size" -> Problem(S.V_G369_SIZE)
        else -> Problem(S.V_G369_BANK)
    }
}
