// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/**
 * Prepara um arquivo para o WRITE_ROM: tira o cabeçalho iNES e acha chip, PRG e CHR. Igual a host/oscr_host/romimage.py.
 * No OSCR original isso era feito pelo firmware lendo o arquivo do SD; aqui é o PC.
 */
enum class FlashChip(val key: String, val code: Int, val mapper: Int, val label: String, val snes: Boolean = false, val md: Boolean = false, val generic: Boolean = false, val gba: Boolean = false, val gb: Boolean = false, val n64: Boolean = false, val snesAcc: Boolean = false, val acan: Boolean = false, val cps3: Boolean = false, val pce: Boolean = false, val ws: Boolean = false) {
    NESMAKER("nesmaker", 1, 30, "NES Maker (SST 39SF010A/020A/040, mapper 30)"),
    A29040B("a29040b", 2, 0, "A29040B (mapper 0)"),
    /** SNES: flash CFI de um chip só, com a fiação de LoROM ou de HiROM (menu "CFI LoROM / CFI HiROM" do OSCR). */
    SNES_LOROM("snes-lorom", 1, 0, "SNES flash CFI (fiação LoROM)", true),
    SNES_HIROM("snes-hirom", 2, 0, "SNES flash CFI (fiação HiROM)", true),
    /** SNES, menus "LoROM/HiROM (P0)" e "ExLoROM/ExHiROM (P1)": flash de 8 bits de tipo informado pelo usuário (no OSCR vinha do banco CRDB). */
    SNES_LOROM_P0("snes-lorom-p0", 1, 0, "SNES flash de 8 bits, LoROM (P0)", true, generic = true),
    SNES_HIROM_P0("snes-hirom-p0", 2, 0, "SNES flash de 8 bits, HiROM (P0)", true, generic = true),
    SNES_EXLOROM_P1("snes-exlorom-p1", 3, 0, "SNES flash de 8 bits, ExLoROM (P1)", true, generic = true),
    SNES_EXHIROM_P1("snes-exhirom-p1", 4, 0, "SNES flash de 8 bits, ExHiROM (P1)", true, generic = true),
    /** Game Boy (GB.cpp): menus "GB 29F/39SF Repro" (seis variantes) e "GB CFI Repro"; o campo chip é o número do item. */
    GB_DIY_MBC3("gb-diy-mbc3", 1, 0, "GB flash 29F, DIY MBC3 (WR)", gb = true),
    GB_DIY_MBC5("gb-diy-mbc5", 2, 0, "GB flash 29F, DIY MBC5 (WR)", gb = true),
    GB_HDR_MBC30("gb-hdr-mbc30", 3, 0, "GB flash 29F, HDR MBC30 (WE no pino de áudio)", gb = true),
    GB_CAM_FIRST("gb-cam-first", 4, 0, "GB flash 29F, HDR GameBoy Cam, 1º jogo (apaga)", gb = true),
    GB_CAM_SECOND("gb-cam-second", 5, 0, "GB flash 29F, HDR GameBoy Cam, 2º jogo (sem apagar)", gb = true),
    GB_ORANGE_FM("gb-orange-fm", 6, 0, "GB flash 39SF010 sem MBC, Orange FM (32 KB)", gb = true),
    GB_39SF_MBC5("gb-39sf-mbc5", 7, 0, "GB flash 39SF040, MBC5 (WE no pino de áudio)", gb = true),
    GB_CFI("gb-cfi", 8, 0, "GB flash CFI", gb = true),
    /** Game Boy, acessórios (F-17, D188): a flash do próprio acessório. Backup e conferência pela leitura do D186 (`DUMP_ROM` com `mapper` 1 a 3). */
    GB_PELICAN("gb-pelican", 9, 0, "Pelican do GB (W29C020/29EE020 de 256 KB ou SST 28LF040 de 512 KB)", gb = true),
    GB_MEGAMEM("gb-megamem", 10, 0, "Datel Mega Memory Card do GB (chip de dados SST 28LF040, 512 KB)", gb = true),
    GB_GAMESHARK("gb-gameshark", 11, 0, "Datel GameShark GBC (SST 39SF010, 128 KB)", gb = true),
    /** Game Boy, módulos da Nintendo (F-17, D189). Backup e conferência pela leitura do D186 (`DUMP_ROM` com `mapper` 4 a 6). */
    GB_MEMORY("gb-memory", 12, 0, "GB Memory Module da Nintendo (flash de 1 MB)", gb = true),
    GB_MEMORY_MAP("gb-memory-map", 13, 0, "GB Memory Module: mapeamento escondido (128 bytes)", gb = true),
    GB_SMART("gb-smart", 14, 0, "GB Smart Card 32M (duas LH28F016SUT, 4 MB)", gb = true),
    /** SNES, acessórios (F-11, D190): Memory Pack do BS-X, flash e mapeamento do SF Memory Cassette. O campo chip é o valor inteiro (sem disposição); backup e conferência pela leitura do D187 (`chr_kb` 0x8004, 0x8006 e 0x8007). */
    BSX_PACK("bsx-pack", 0x2001, 0, "Memory Pack do Satellaview BS-X (flash de 8 Mbit, 1 MB)", snes = true, snesAcc = true),
    SFM_FLASH("sfm-flash", 0x2002, 0, "SF Memory Cassette: flash inteira (duas MX29F1601, 4 MB)", snes = true, snesAcc = true),
    SFM_MAP("sfm-map", 0x2003, 0, "SF Memory Cassette: mapeamento (512 bytes)", snes = true, snesAcc = true),
    /** GBA: o firmware identifica o chip pelo ID (Intel 4000/4400, MX29GL128E, MSP55LV128, PC28F256M29, M29W128GH, 369-in-1). */
    GBA_FLASH("gba-flash", 1, 0, "GBA flash (Intel 4000/4400, MX29GL128E, MSP55LV128, PC28F256M29, M29W128GH, 369-in-1)", gba = true),
    /** N64: o firmware identifica o chip pelo ID (S29GL128N/256N, M29W128GL, MX29LV640, Intel 4400L0ZDQ0 e 512M29EW, MSP55LV100S/512). */
    N64_FLASH("n64-flash", 1, 0, "N64 flash (S29GL128N/256N, M29W128GL, MX29LV640, Intel 4400L0ZDQ0 e 512M29EW, MSP55LV100S/512)", n64 = true),
    /** N64, acessórios (F-19, D177): a flash do próprio Gameshark (2 chips SST 29LE010, AT29LV010A, SST 29EE010 ou SST 28LF040) e do Xplorer 64 (2 x SST 29LE010). */
    GAMESHARK("gameshark", 2, 0, "Gameshark (2 chips: SST 29LE010, AT29LV010A, SST 29EE010 ou SST 28LF040)", n64 = true),
    XPLORER64("xplorer64", 3, 0, "Xplorer 64 (2 x SST 29LE010, 256 KB)", n64 = true),
    /** Mega Drive: o firmware identifica o chip (MX29F1610 de 2 MB ou S29GL064N de 4 MB) pelo ID. */
    MD_FLASH("md-flash", 1, 0, "Mega Drive flash (o firmware identifica o chip: MX29F1610, S29GL064N, M29W/MX29LV 32 e 64 Mbit, MX29L3211, PA28F400, LH28F320BJE, AM29F800, SST39VF)", md = true),
    /** Super A'can (D277): o firmware identifica a flash do repro pelo ID (29LV de 512 KB, 1 MB ou 2 MB) e apaga chip a chip antes do primeiro ACK. */
    ACAN_FLASH("acan-flash", 1, 0, "Super A'can flash repro (29LV de 512 KB, 1 MB ou 2 MB, identificada pelo ID)", acan = true),
    /** Capcom CPS3 (D280): o código é a parte (o item do menu do OSCR); o firmware identifica o chip pelo ID e apaga antes do primeiro ACK. */
    /** PC Engine (D305): HuCard repro; o firmware identifica a flash pelo ID, recusa ROM maior que ela e apaga antes do primeiro ACK. */
    PCE_FLASH("pce-flash", 1, 0, "PC Engine flash de HuCard repro (SST39SF010A/020A/040, MX29F040/080, identificada pelo ID)", pce = true),
    /** WonderSwan (D306): o sistema operacional do WonderWitch, no penúltimo banco da MBM29DL400TC; a BIOS não é tocada. */
    WW_OS("ww-os", 1, 0, "WonderWitch: sistema operacional (arquivo .fbin, até 65520 bytes)", ws = true),
    CPS3_BIOS("cps3-bios", 0, 0, "CPS3: BIOS do cartucho (MBM29F400TC/BC, AM29F400 ou flash de 1 MB da lista do OSCR)", cps3 = true),
    CPS3_SIMM128("cps3-simm128", 1, 1, "CPS3: SIMM de 32/128 Mbit (MBM29F016A, 2x8 bits)", cps3 = true),
    CPS3_SIMM64("cps3-simm64", 2, 2, "CPS3: SIMM de 64 Mbit (MBM29F016A, 4x8 bits)", cps3 = true);

    /** Gameshark e Xplorer 64: a flash do acessório, que não tem outra cópia (o backup é lido antes de apagar). */
    val accessory: Boolean get() = this == GAMESHARK || this == XPLORER64 || gbAccessory || snesAcc || cps3 || ws   // CPS3: a BIOS e os SIMMs só têm esta cópia
    /** Acessórios do Game Boy (F-17, D188). */
    val gbAccessory: Boolean get() = this == GB_PELICAN || this == GB_MEGAMEM || this == GB_GAMESHARK || this == GB_MEMORY || this == GB_MEMORY_MAP || this == GB_SMART
    /** Campo `mapper` do DUMP_ROM que lê a flash do acessório (N64: bit 15 mais o chip; GB: 1 a 3). Igual a backup_code em romimage.py. */
    val backupCode: Int get() = when (this) { GB_PELICAN -> 1; GB_MEGAMEM -> 2; GB_GAMESHARK -> 3; GB_MEMORY -> 4; GB_MEMORY_MAP -> 5; GB_SMART -> 6; BSX_PACK, SFM_FLASH, SFM_MAP, WW_OS -> 0; CPS3_BIOS, CPS3_SIMM128, CPS3_SIMM64 -> code; else -> 0x8000 or code }
    /** Segundo campo (`prg_kb`) do DUMP_ROM: no WonderWitch, os dois últimos bancos (o sistema e a BIOS); 0 nos outros. */
    val backupPrg: Int get() = if (ws) RomImages.WW_READ_KB else 0
    /** Terceiro campo (`chr_kb`) do DUMP_ROM que lê o acessório do SNES (D187); 0 nos outros. */
    val backupChr: Int get() = when (this) { BSX_PACK -> 0x8004; SFM_FLASH -> 0x8006; SFM_MAP -> 0x8007; else -> 0 }

    companion object {
        fun byKey(k: String) = entries.firstOrNull { it.key == k }
        /** Chips que o sistema aceita ([CartSystem.MOCK] aceita todos, para o simulador). */
        fun forSystem(s: CartSystem) = entries.filter { s == CartSystem.MOCK || (it.snes == (s == CartSystem.SNES) && it.md == (s == CartSystem.MD) && it.gba == (s == CartSystem.GBA) && it.gb == (s == CartSystem.GB) && it.n64 == (s == CartSystem.N64) && it.acan == (s == CartSystem.SUPERCAN) && it.cps3 == (s == CartSystem.CPS3) && it.pce == (s == CartSystem.PCE) && it.ws == (s == CartSystem.WS)) }
    }
}

/**
 * [flashKb] só no SNES: capacidade do flash em KB (vai no campo prg_kb do WRITE_ROM); [prgKb] é o tamanho da ROM.
 * [layout] só no SNES: disposição ([SnesLayouts]) ou [SnesLayouts.GENERIC]; [wireChr]: campo chr_kb do WRITE_ROM no modo genérico (tipo | setor << 4 | buffer << 9);
 * [rom]: a ROM original, que a conferência compara com a leitura ([body] vem reordenado e completado).
 */
class RomImage(val body: ByteArray, val prgKb: Int, val chrKb: Int, val mapper: Int?, val flashKb: Int = 0,
               val layout: Int = 0, val wireChr: Int = 0, val rom: ByteArray? = null, val block: Int = 0, val mirroredFrom: Int = 0)

/** Disposições do flash CFI do SNES (parte alta do campo chip do WRITE_ROM); igual a SNES_LAYOUTS em romimage.py e a SnesPlan.h no firmware. */
/** Campos do comando do programador de flash genérico (sistema 7); [body] é o que vai ao chip e [rom] o arquivo original, que a conferência compara com a leitura. */
class FlashJob(val chip: Int, val prgKb: Int, val chrWord: Int, val body: ByteArray = ByteArray(0), val rom: ByteArray = ByteArray(0))

/** Programador de flash genérico (firmware/oscr/include/dumper/FlashProg.h). Igual a flashprog_params e split_flashprog em romimage.py. */
object FlashProg {
    val BUS = linkedMapOf("8" to 1, "plcc32" to 2, "16" to 3, "eprom" to 4, "md" to 5)    // "md" só identifica (flash-id)
    /** Barramentos que só valem em flash-id; ler, apagar e gravar o cartucho de Mega Drive são `dump` e `rom-write`. */
    val DETECT_ONLY = setOf("md")
    const val EPROM_KB = 4096

    fun params(bus: String, flashKb: Int?, flashType: String? = null, sectorKb: Int? = null, buffer: Int? = null, needType: Boolean = false, detect: Boolean = false): FlashJob {
        val code = BUS[bus] ?: throw RomImageException(RomImageProblem.FP_BUS)
        if (bus in DETECT_ONLY) {
            if (!detect) throw RomImageException(RomImageProblem.FP_DETECT_ONLY)
            if ((flashKb ?: 0) != 0 || flashType != null || sectorKb != null || buffer != null) throw RomImageException(RomImageProblem.FP_MD_OPTIONS)
            return FlashJob(code, 0, 0)
        }
        if (bus == "eprom") return FlashJob(code, EPROM_KB, 0)
        if (flashKb == null || flashKb !in 1..8192) throw RomImageException(RomImageProblem.FP_KB)
        var word = 0
        if (bus == "8" || bus == "plcc32") {
            if (flashType == null) { if (needType) throw RomImageException(RomImageProblem.FP_NEEDS_TYPE) }
            else word = RomImages.typeWord(flashType, sectorKb, buffer)
        }
        return FlashJob(code, flashKb, word)
    }

    fun split(data: ByteArray, bus: String, flashKb: Int?, flashType: String? = null, sectorKb: Int? = null, buffer: Int? = null): FlashJob {
        val j = params(bus, flashKb, flashType, sectorKb, buffer, needType = bus == "8" || bus == "plcc32")
        if (data.isEmpty() || data.size % 512 != 0) throw RomImageException(RomImageProblem.FP_SIZE)
        if (data.size > j.prgKb * 1024) throw RomImageException(RomImageProblem.FP_NO_FIT, data.size / 1024, j.prgKb)
        var body = data
        if (flashType == "29gl" && (bus == "8" || bus == "plcc32")) {
            val sector = sectorKb!! * 1024
            body = data + ByteArray((sector - data.size % sector) % sector) { 0xFF.toByte() }
            if (body.size > j.prgKb * 1024) throw RomImageException(RomImageProblem.FP_PADDED_NO_FIT, body.size / 1024, j.prgKb)
        }
        return FlashJob(j.chip, j.prgKb, j.chrWord, body, data)
    }
}

object SnesLayouts {
    val NAMES = linkedMapOf("1x" to 0, "2x2mb" to 1, "2x4mb" to 2, "4x2mb" to 3, "1x8mb" to 4)
    const val GENERIC = 0x10
    const val MB = 1 shl 20
    val TOTAL_KB = mapOf(1 to 4096, 2 to 8192, 3 to 8192, 4 to 8192)
    /** FlashType do OSCR (Flash.h). */
    val FLASH_TYPES = linkedMapOf("29f032" to 1, "29f1610" to 2, "lh28f0xx" to 3, "29f1601" to 4, "29lv640" to 5, "29f800" to 6, "29gl" to 7, "e28fxxxj3a" to 8)
    val NEED_SECTOR = setOf("29gl", "lh28f0xx", "e28fxxxj3a")

    /** (chip 1..4, endereço no chip, bytes, deslocamento no arquivo). */
    data class Seg(val chip: Int, val addr: Int, val len: Int, val src: Int)

    /** Espelho de `plan()` em SnesPlan.h. Lista vazia = tamanho ou disposição inválidos. */
    fun plan(layout: Int, size: Int, capBytes: Int = 0): List<Seg> {
        if (size == 0 || size % 512 != 0) return emptyList()
        return when (layout) {
            0 -> if ((capBytes == 2 * MB || capBytes == 4 * MB) && size <= capBytes) listOf(Seg(1, 0, size, 0)) else emptyList()
            1 -> if (size <= 4 * MB) listOf(Seg(1, 0, minOf(size, 2 * MB), 0), Seg(2, 0, maxOf(size - 2 * MB, 0), 2 * MB)) else emptyList()
            2 -> if (size in 6 * MB..8 * MB) listOf(Seg(1, 0, size - 4 * MB, 4 * MB), Seg(2, 0, 4 * MB, 0)) else emptyList()
            3 -> if (size in 6 * MB..8 * MB) listOf(Seg(1, 0, 2 * MB, 4 * MB), Seg(2, 0, if (size > 6 * MB) 2 * MB else 0, 6 * MB), Seg(3, 0, 2 * MB, 0), Seg(4, 0, 2 * MB, 2 * MB)) else emptyList()
            4 -> if (size == 6 * MB || size == 8 * MB) listOf(Seg(1, 0, size - 4 * MB, 4 * MB), Seg(1, 4 * MB, 4 * MB, 0)) else emptyList()
            else -> emptyList()
        }
    }
}

enum class RomImageProblem { TRUNCATED_HEADER, TRAINER, SIZE_MISMATCH, NEEDS_HEADER, RAW_SIZE, CHIP_UNKNOWN, SNES_SIZE, SNES_TOO_BIG, SNES_NO_FIT, SNES_CAPACITY, SNES_NEEDS_CHIP, MD_SIZE, MD_TOO_BIG, MD_SMD,
    SNES_LAYOUT, SNES_BAD_LAYOUT, SNES_CAPACITY_FIXED, GEN_TYPE, GEN_MB, GEN_NO_FIT, GEN_NEEDS_SECTOR, GEN_SECTOR, GEN_BUFFER, GEN_PADDED_NO_FIT, GBA_BLOCK, GBA_SIZE, ACAN_SIZE, ACAN_TOO_BIG, PCE_SIZE, PCE_TOO_BIG, WW_SIZE, WW_TOO_BIG, WW_NO_OS, CPS3_SIZE, CPS3_TOO_BIG, GBA_TOO_BIG, N64_HEADER, N64_SIZE, N64_TOO_BIG, GS_SIZE, GS_TOO_BIG, XP_SIZE, SNES_ACC_SIZE, GB_SIZE, GB_TOO_BIG, GB_ORANGE, GB_ACC_SIZE, GB_NEEDS_CHIP, FP_BUS, FP_KB, FP_NEEDS_TYPE, FP_SIZE, FP_NO_FIT, FP_PADDED_NO_FIT, FP_DETECT_ONLY, FP_MD_OPTIONS, MIRROR_CHIP, MIRROR_FILL, MIRROR_SIZE }

class RomImageException(val problem: RomImageProblem, val a: Int = 0, val b: Int = 0, val c: Int = 0) : Exception(problem.name)

object RomImages {
    /** Tamanhos dos chips SST39SF010A, 020A e 040 (o mapper 30 do foxcarts usa o de 512 KB). Igual a NES_FILL_KB em romimage.py. */
    val NES_FILL_KB = listOf(128, 256, 512)

    /**
     * NES Maker (mapper 30): repete a PRG até [fillKb]. O último banco da flash é o fixo em `$C000` e tem o vetor de reset; uma ROM menor, gravada nos
     * primeiros bancos, deixaria esse banco vazio. Repetida, o último banco da ROM cai no último da flash (31 mod 8 = 7 numa ROM de 128 KB). Só PRG.
     */
    fun mirrorPrg(img: RomImage, chip: FlashChip, fillKb: Int): RomImage {
        if (chip != FlashChip.NESMAKER || img.chrKb != 0) throw RomImageException(RomImageProblem.MIRROR_CHIP)
        if (fillKb !in NES_FILL_KB) throw RomImageException(RomImageProblem.MIRROR_FILL)
        if (img.prgKb > fillKb || fillKb % img.prgKb != 0 || (img.prgKb and (img.prgKb - 1)) != 0) throw RomImageException(RomImageProblem.MIRROR_SIZE, img.prgKb, fillKb)
        val times = fillKb / img.prgKb
        val body = ByteArray(img.body.size * times) { img.body[it % img.body.size] }
        return RomImage(body, fillKb, 0, img.mapper, mirroredFrom = if (times > 1) img.prgKb else 0)
    }

    fun split(data: ByteArray, chip: FlashChip): RomImage {
        if (data.size >= 4 && data[0] == 'N'.code.toByte() && data[1] == 'E'.code.toByte() && data[2] == 'S'.code.toByte() && data[3] == 0x1A.toByte()) {
            if (data.size < 16) throw RomImageException(RomImageProblem.TRUNCATED_HEADER)
            if (data.u8(6) and 4 != 0) throw RomImageException(RomImageProblem.TRAINER)
            val prg = data.u8(4) * 16; val chr = data.u8(5) * 8
            val mapper = (data.u8(6) shr 4) or (data.u8(7) and 0xF0)
            val body = data.copyOfRange(16, data.size)
            if (body.size != (prg + chr) * 1024) throw RomImageException(RomImageProblem.SIZE_MISMATCH, body.size, prg, chr)
            return RomImage(body, prg, chr, mapper)
        }
        if (chip == FlashChip.A29040B) throw RomImageException(RomImageProblem.NEEDS_HEADER)
        if (data.isEmpty() || data.size % 16384 != 0) throw RomImageException(RomImageProblem.RAW_SIZE)
        return RomImage(data, data.size / 1024, 0, null)
    }

    val SNES_CAPACITIES_KB = listOf(2048, 4096)     // as opções "1x 2MB" e "1x 4MB" do OSCR

    /**
     * ROM de SNES para o flash CFI: tira o cabeçalho de copiadora (512 bytes, quando o tamanho é múltiplo de 1024 mais 512) e acha a capacidade
     * do chip (a menor de 2 MB ou 4 MB em que a ROM cabe, ou a pedida). Igual a split_snes em romimage.py.
     */
    private fun snesStripHeader(data: ByteArray): ByteArray {
        val d = if (data.size % 1024 == 512) data.copyOfRange(512, data.size) else data
        if (d.isEmpty() || d.size % 1024 != 0) throw RomImageException(RomImageProblem.SNES_SIZE)
        return d
    }

    fun splitSnes(data: ByteArray, capacityKb: Int? = null, layoutName: String = "1x"): RomImage {
        val lay = SnesLayouts.NAMES[layoutName] ?: throw RomImageException(RomImageProblem.SNES_LAYOUT)
        val rom = snesStripHeader(data)
        val kb = rom.size / 1024
        val cap: Int
        if (lay == 0) {
            cap = when {
                capacityKb == null -> SNES_CAPACITIES_KB.firstOrNull { kb <= it } ?: throw RomImageException(RomImageProblem.SNES_TOO_BIG, kb)
                capacityKb !in SNES_CAPACITIES_KB -> throw RomImageException(RomImageProblem.SNES_CAPACITY)
                kb > capacityKb -> throw RomImageException(RomImageProblem.SNES_NO_FIT, kb, capacityKb)
                else -> capacityKb
            }
        } else {
            if (capacityKb != null) throw RomImageException(RomImageProblem.SNES_CAPACITY_FIXED)
            cap = SnesLayouts.TOTAL_KB.getValue(lay)
        }
        val segs = SnesLayouts.plan(lay, rom.size, if (lay == 0) cap * 1024 else 0)
        if (segs.isEmpty()) throw RomImageException(RomImageProblem.SNES_BAD_LAYOUT, kb)
        val out = java.io.ByteArrayOutputStream()
        segs.filter { it.len > 0 }.forEach { out.write(rom, it.src, it.len) }
        return RomImage(out.toByteArray(), kb, 0, null, cap, lay, 0, rom)
    }

    /**
     * ROM de SNES para os menus "LoROM/HiROM (P0)" e "ExLoROM/ExHiROM (P1)": flash de 8 bits de tipo informado. Igual a split_snes_generic em romimage.py.
     * No 29gl o arquivo é completado com 0xFF até um múltiplo do setor.
     */
    /** Campo chr_kb do modo genérico de flash de 8 bits: tipo | (log2 do setor em bytes << 4) | (log2 do buffer << 9). Igual a _type_word em romimage.py. */
    fun typeWord(flashType: String, sectorKbIn: Int?, bufferIn: Int?): Int {
        val typeCode = SnesLayouts.FLASH_TYPES[flashType] ?: throw RomImageException(RomImageProblem.GEN_TYPE)
        var sectorKb = sectorKbIn; var buffer = bufferIn
        if (flashType == "e28fxxxj3a") { sectorKb = sectorKb ?: 128; buffer = buffer ?: 32 }
        var secExp = 0; var bufExp = 0
        if (flashType in SnesLayouts.NEED_SECTOR) {
            if (sectorKb == null || buffer == null || sectorKb == 0 || buffer == 0) throw RomImageException(RomImageProblem.GEN_NEEDS_SECTOR)
            if (sectorKb and (sectorKb - 1) != 0 || sectorKb !in 1..16384) throw RomImageException(RomImageProblem.GEN_SECTOR)
            if (buffer and (buffer - 1) != 0 || buffer !in 2..128) throw RomImageException(RomImageProblem.GEN_BUFFER)
            secExp = Integer.numberOfTrailingZeros(sectorKb * 1024); bufExp = Integer.numberOfTrailingZeros(buffer)
        }
        return typeCode or (secExp shl 4) or (bufExp shl 9)
    }

    fun splitSnesGeneric(data: ByteArray, flashMb: Int, flashType: String, sectorKbIn: Int? = null, bufferIn: Int? = null): RomImage {
        val typeCode = SnesLayouts.FLASH_TYPES[flashType] ?: throw RomImageException(RomImageProblem.GEN_TYPE)
        if (flashMb !in 1..8) throw RomImageException(RomImageProblem.GEN_MB)
        val rom = snesStripHeader(data)
        if (rom.size > flashMb * SnesLayouts.MB) throw RomImageException(RomImageProblem.GEN_NO_FIT, rom.size / 1024, flashMb)
        val typeWordValue = typeWord(flashType, sectorKbIn, bufferIn)
        val sectorKb = if (flashType == "e28fxxxj3a") (sectorKbIn ?: 128) else sectorKbIn
        var body = rom
        if (flashType == "29gl") {
            val sector = sectorKb!! * 1024
            val pad = (sector - rom.size % sector) % sector
            body = rom + ByteArray(pad) { 0xFF.toByte() }
            if (body.size > flashMb * SnesLayouts.MB) throw RomImageException(RomImageProblem.GEN_PADDED_NO_FIT, body.size / 1024, flashMb)
        }
        return RomImage(body, rom.size / 1024, 0, null, flashMb * 1024, SnesLayouts.GENERIC, typeWordValue, rom)
    }

    /** Tamanho exato do arquivo de cada acessório do SNES (F-11, D190). Igual a SNES_ACCESSORY_SIZES em romimage.py. */
    fun snesAccessoryBytes(chip: FlashChip): Int = when (chip) { FlashChip.BSX_PACK -> 1 shl 20; FlashChip.SFM_FLASH -> 4 shl 20; FlashChip.SFM_MAP -> 512; else -> 0 }

    /** Imagem do Memory Pack do BS-X, da flash ou do mapeamento do SFM: vai como está, com o tamanho exato do chip. Igual a split_snes_accessory em romimage.py. */
    fun splitSnesAccessory(data: ByteArray, chip: FlashChip): RomImage {
        val want = snesAccessoryBytes(chip)
        if (data.size != want) throw RomImageException(RomImageProblem.SNES_ACC_SIZE, want)
        return RomImage(data, want / 1024, 0, null)
    }

    const val GB_MAX_BYTES = 4 * 1024 * 1024

    /** ROM de Game Boy para o flash repro: múltiplo de 16 KB, de 32 KB a 4 MB; o Orange FM (sem MBC) grava só 32 KB. Igual a split_gb em romimage.py. */
    fun splitGb(data: ByteArray, chip: FlashChip): RomImage {
        if (chip.gbAccessory) {
            // tamanhos aceitos em KB (a segunda é 0 se só há uma); 0 KB = o mapeamento de 128 bytes
            val (kbA, kbB) = when (chip) { FlashChip.GB_PELICAN -> 256 to 512; FlashChip.GB_MEGAMEM -> 512 to 0; FlashChip.GB_GAMESHARK -> 128 to 0; FlashChip.GB_MEMORY -> 1024 to 0; FlashChip.GB_SMART -> 4096 to 0; else -> 0 to 0 }
            val ok = if (chip == FlashChip.GB_MEMORY_MAP) data.size == 128 else data.size == kbA * 1024 || (kbB != 0 && data.size == kbB * 1024)
            if (!ok) throw RomImageException(RomImageProblem.GB_ACC_SIZE, kbA, kbB)
            return RomImage(data, data.size / 1024, 0, null)
        }
        if (data.size < 32768 || data.size % 16384 != 0) throw RomImageException(RomImageProblem.GB_SIZE)
        if (data.size > GB_MAX_BYTES) throw RomImageException(RomImageProblem.GB_TOO_BIG, data.size / 1024)
        if (chip == FlashChip.GB_ORANGE_FM && data.size != 32768) throw RomImageException(RomImageProblem.GB_ORANGE)
        return RomImage(data, data.size / 1024, 0, null)
    }

    const val N64_SECTOR = 128 * 1024               // o `flashRepro` do OSCR lê o arquivo em setores de 128 KB (firmware/oscr/include/dumper/N64Core.h)
    const val N64_MAX_BYTES = 64 * 1024 * 1024

    /** ROM de N64 em qualquer ordem de bytes (z64, v64 ou n64) para z64 (big-endian, a ordem do barramento). Igual a n64_to_z64 em romimage.py. */
    fun n64ToZ64(d: ByteArray): ByteArray {
        if (d.size < 4) throw RomImageException(RomImageProblem.N64_HEADER)
        val h = (0 until 4).map { d[it].toInt() and 0xFF }
        fun whole(group: Int) { if (d.size % group != 0) throw RomImageException(RomImageProblem.N64_SIZE) }      // arquivo cortado: não dá para saber a ordem dos últimos bytes
        return when (h) {
            listOf(0x80, 0x37, 0x12, 0x40) -> d
            listOf(0x37, 0x80, 0x40, 0x12) -> { whole(2); ByteArray(d.size) { i -> d[i xor 1] } }          // pares de bytes trocados
            listOf(0x40, 0x12, 0x37, 0x80) -> { whole(4); ByteArray(d.size) { i -> d[i xor 3] } }          // palavras de 4 bytes invertidas
            else -> throw RomImageException(RomImageProblem.N64_HEADER)
        }
    }

    /**
     * ROM de N64 para o flash repro: converte v64 e n64 para z64 e completa com $FF até um múltiplo de 128 KB (o tamanho de um setor), até 64 MB.
     * [RomImage.prgKb] é o tamanho em KB limitado a 65535. Igual a split_n64 em romimage.py.
     */
    fun splitN64(data: ByteArray): RomImage {
        if (data.size < 4096) throw RomImageException(RomImageProblem.N64_SIZE)
        val z = n64ToZ64(data)
        val pad = (N64_SECTOR - z.size % N64_SECTOR) % N64_SECTOR
        if (z.size.toLong() + pad > N64_MAX_BYTES) throw RomImageException(RomImageProblem.N64_TOO_BIG, ((z.size.toLong() + pad) / (1024 * 1024)).toInt())
        val body = z.copyOf(z.size + pad).also { for (i in z.size until it.size) it[i] = 0xFF.toByte() }
        return RomImage(body, minOf(body.size / 1024, 65535), 0, null)
    }

    const val GAMESHARK_SECTOR = 16 * 1024
    const val GAMESHARK_MAX_BYTES = 1024 * 1024
    const val XPLORER_BYTES = 256 * 1024

    /** Imagem da flash de um Gameshark: múltiplo de 16 KB, até 1 MB; vai como está. Igual a split_gameshark em romimage.py. */
    fun splitGameshark(data: ByteArray): RomImage {
        if (data.size < GAMESHARK_SECTOR || data.size % GAMESHARK_SECTOR != 0) throw RomImageException(RomImageProblem.GS_SIZE)
        if (data.size > GAMESHARK_MAX_BYTES) throw RomImageException(RomImageProblem.GS_TOO_BIG, data.size / 1024)
        return RomImage(data, data.size / 1024, 0, null)
    }

    /** Permutação dos 12 bits baixos do endereço (em meias-palavras) do Xplorer 64: a mesma de `unscramble` em N64.cpp do OSCR. */
    fun xplorerUnscramble(a: Int): Int =
        ((a shr 4) and 0x001) or ((a shr 8) and 0x002) or ((a.inv() shr 9) and 0x004) or ((a shr 3) and 0x008) or ((a shr 6) and 0x010) or ((a shr 2) and 0x020) or
        ((a.inv() shl 5) and 0x0C0) or ((a.inv() shl 8) and 0x100) or ((a.inv() shl 6) and 0x200) or ((a.inv() shl 2) and 0x400) or ((a shl 6) and 0x800) or (a and 0x1F000)

    /**
     * Imagem de 256 KB do Xplorer 64. O `writeXplorer` do OSCR busca cada palavra do arquivo em `unscramble(j)` com `seekSet`, e o fluxo serial não anda para trás;
     * então o PC manda o arquivo já na ordem em que o OSCR o consome: palavra j do fluxo = palavra `unscramble(j)` do arquivo. [RomImage.rom] guarda a original,
     * que a conferência compara com a leitura de volta. Igual a split_xplorer em romimage.py.
     */
    fun splitXplorer(data: ByteArray): RomImage {
        if (data.size != XPLORER_BYTES) throw RomImageException(RomImageProblem.XP_SIZE)
        val body = ByteArray(data.size)
        for (j in 0 until data.size / 2) {
            val u = xplorerUnscramble(j) * 2
            body[2 * j] = data[u]; body[2 * j + 1] = data[u + 1]
        }
        return RomImage(body, data.size / 1024, 0, null, rom = data)
    }

    const val GBA_369_MAX_BYTES = 256 * 1024 * 1024
    const val GBA_VERIFY_MAX_BYTES = 64 * 1024 * 1024 - 1024      // prg_kb do DUMP_ROM é u16 (KB)

    /**
     * ROM de GBA para o flash repro: tamanho múltiplo de 1 KB, até 256 MB no bloco 0 do 369-in-1 (ou até o fim da memória a partir do bloco N, de 4 MB).
     * [RomImage.prgKb] é o tamanho em KB limitado a 65535. Igual a split_gba em romimage.py.
     */
    fun splitGba(data: ByteArray, block: Int = 0): RomImage {
        if (block !in 0..63) throw RomImageException(RomImageProblem.GBA_BLOCK)
        if (data.isEmpty() || data.size % 1024 != 0) throw RomImageException(RomImageProblem.GBA_SIZE)
        val limit = if (block == 0) GBA_369_MAX_BYTES.toLong() else 4L * 1024 * 1024 * (64 - block)
        if (data.size > limit) throw RomImageException(RomImageProblem.GBA_TOO_BIG, data.size / 1024, block)
        return RomImage(data, minOf(data.size / 1024, 65535), 0, null, block = block)
    }

    /** Valor do campo `chip` do WRITE_ROM. No SNES: (disposição << 8) | fiação; no GBA: (bloco << 8) | 1; nos demais, o número do chip. */
    fun chipCode(chip: FlashChip, img: RomImage): Int = if (chip.snesAcc) chip.code else if (chip.snes) (img.layout shl 8) or chip.code else if (chip.gba) (img.block shl 8) or 1 else chip.code

    const val PCE_STEP = 8192                    // um banco do HuCard; arquivo com o cabeçalho de 512 bytes das copiadoras não passa
    const val PCE_MAX_BYTES = 1024 * 1024        // o maior chip da lista do OSCR (MX29F080)
    const val PCE_READ_KB = 1024                 // a conferência lê com o tamanho forçado: a detecção por espelhamento pode dar menos que o arquivo

    /** ROM do PC Engine para o HuCard repro (D305): múltiplo de 8 KB, até 1 MB (`writeSizeOk` em PceCore.h). Igual a split_pce em romimage.py. */
    fun splitPce(data: ByteArray): RomImage {
        if (data.isEmpty() || data.size % PCE_STEP != 0) throw RomImageException(RomImageProblem.PCE_SIZE)
        if (data.size > PCE_MAX_BYTES) throw RomImageException(RomImageProblem.PCE_TOO_BIG, data.size / 1024)
        return RomImage(data, data.size / 1024, 0, null)
    }

    const val WW_BANK = 65536                    // o sistema do WonderWitch ocupa o penúltimo banco de 64 KB; a BIOS, o último
    const val WW_MAX_BYTES = WW_BANK - 16        // os 16 últimos bytes do banco são o código de partida
    const val WW_READ_KB = 128                   // DUMP_ROM dos dois últimos bancos: backup e conferência
    private val WW_LAUNCH = byteArrayOf(0xEA.toByte(), 0, 0, 0, 0xE0.toByte(), 0)      // `wwLaunchCode` do núcleo; depois, o número de blocos de 128 bytes

    /** O que o `writeWitchOS` do OSCR grava: em cada bloco de 128 bytes, byte XOR o byte codificado anterior ($FF no primeiro). Igual a ww_decode em romimage.py. */
    fun wwDecode(d: ByteArray) = ByteArray(d.size) { i -> (d[i].toInt() xor (if (i % 128 == 0) 0xFF else d[i - 1].toInt())).toByte() }

    /** O inverso de [wwDecode]. */
    fun wwEncode(d: ByteArray): ByteArray {
        val out = ByteArray(d.size)
        for (i in d.indices) out[i] = (d[i].toInt() xor (if (i % 128 == 0) 0xFF else out[i - 1].toInt())).toByte()
        return out
    }

    /** Sistema do WonderWitch (D306): o arquivo .fbin, ou um dump do cartucho (o backup), de onde sai o sistema recodificado. Igual a split_ww em romimage.py. */
    fun splitWw(file: ByteArray): RomImage {
        var data = file
        if (data.size >= 2 * WW_BANK && data.size % WW_BANK == 0) {
            val bank = data.copyOfRange(data.size - 2 * WW_BANK, data.size - WW_BANK)
            val n = ((bank[WW_MAX_BYTES + 6].toInt() and 0xFF) or ((bank[WW_MAX_BYTES + 7].toInt() and 0xFF) shl 8)) * 128
            if (!bank.copyOfRange(WW_MAX_BYTES, WW_MAX_BYTES + 6).contentEquals(WW_LAUNCH) || n == 0 || n > WW_MAX_BYTES) throw RomImageException(RomImageProblem.WW_NO_OS)
            data = wwEncode(bank.copyOf(n))
        }
        if (data.size > WW_MAX_BYTES) throw RomImageException(RomImageProblem.WW_TOO_BIG, data.size)
        if (data.size < 128 || data.size % 2 != 0) throw RomImageException(RomImageProblem.WW_SIZE)
        val bank = ByteArray(WW_BANK) { 0xFF.toByte() }
        wwDecode(data).copyInto(bank); WW_LAUNCH.copyInto(bank, WW_MAX_BYTES)
        bank[WW_MAX_BYTES + 6] = (data.size / 128).toByte(); bank[WW_MAX_BYTES + 7] = (data.size / 128 shr 8).toByte()
        return RomImage(data, (data.size + 1023) / 1024, 0, null, rom = bank)
    }

    const val ACAN_STEP = 512 * 1024             // o `getRomSize` do OSCR anda em passos de 512 KB
    const val ACAN_MAX_BYTES = 8 * 1024 * 1024

    /** ROM do Super A'can para o flash repro (D277): múltiplo de 512 KB, até 8 MB (`writeSizeOk` em AcanCore.h). Igual a split_acan em romimage.py. */
    fun splitAcan(data: ByteArray): RomImage {
        if (data.isEmpty() || data.size % ACAN_STEP != 0) throw RomImageException(RomImageProblem.ACAN_SIZE)
        if (data.size > ACAN_MAX_BYTES) throw RomImageException(RomImageProblem.ACAN_TOO_BIG, data.size / 1024)
        return RomImage(data, data.size / 1024, 0, null)
    }

    const val CPS3_MAX_BYTES = 16 * 1024 * 1024  // SIMM de 128 Mbit

    /** Imagem de uma parte do CPS3 (D280): múltiplo de 512 bytes, até 16 MB; o firmware confere contra o tamanho do chip (`writeSizeOk` em Cps3Core.h). Igual a split_cps3 em romimage.py. */
    fun splitCps3(data: ByteArray): RomImage {
        if (data.isEmpty() || data.size % 512 != 0) throw RomImageException(RomImageProblem.CPS3_SIZE)
        if (data.size > CPS3_MAX_BYTES) throw RomImageException(RomImageProblem.CPS3_TOO_BIG, data.size / 1024)
        return RomImage(data, data.size / 1024, 0, null)
    }

    const val MD_MAX_BYTES = 8 * 1024 * 1024

    /**
     * ROM de Mega Drive para o flash repro: arquivo binário de tamanho par, até 4 MB; ROM entrelaçada (.smd) não é aceita.
     * [RomImage.prgKb] é o tamanho arredondado para cima (o firmware recebe o tamanho exato em bytes). Igual a split_md em romimage.py.
     */
    fun splitMd(data: ByteArray): RomImage {
        if (data.isEmpty() || data.size % 2 != 0) throw RomImageException(RomImageProblem.MD_SIZE)
        if (data.size > MD_MAX_BYTES) throw RomImageException(RomImageProblem.MD_TOO_BIG, data.size / 1024)
        fun sega(off: Int) = data.size >= off + 0x104 && String(data, off + 0x100, 4, Charsets.ISO_8859_1) == "SEGA"
        if (data.size % 1024 == 512 && !sega(0) && sega(512)) throw RomImageException(RomImageProblem.MD_SMD)
        return RomImage(data, (data.size + 1023) / 1024, 0, null)
    }

    private fun withFill(chip: FlashChip, img: RomImage, fillKb: Int?): RomImage = if (fillKb == null) img else mirrorPrg(img, chip, fillKb)

    /** [chip] null = pelo mapper do cabeçalho (30 = NES Maker, 0 = A29040B); arquivo cru = NES Maker. */
    fun prepare(data: ByteArray, chip: FlashChip?, capacityKb: Int? = null, layout: String = "1x",
                flashMb: Int? = null, flashType: String? = null, sectorKb: Int? = null, buffer: Int? = null, block: Int = 0, fillKb: Int? = null): Pair<FlashChip, RomImage> {
        if (chip != null && chip.generic) {
            if (flashType == null) throw RomImageException(RomImageProblem.GEN_TYPE)
            if (flashMb == null) throw RomImageException(RomImageProblem.GEN_MB)
            return chip to splitSnesGeneric(data, flashMb, flashType, sectorKb, buffer)
        }
        if (chip != null && chip.snesAcc) return chip to splitSnesAccessory(data, chip)
        if (chip != null && chip.snes) return chip to splitSnes(data, capacityKb, layout)
        if (chip != null && chip.md) return chip to splitMd(data)
        if (chip != null && chip.acan) return chip to splitAcan(data)
        if (chip != null && chip.pce) return chip to splitPce(data)
        if (chip != null && chip.ws) return chip to splitWw(data)
        if (chip != null && chip.cps3) return chip to splitCps3(data)
        if (chip != null && chip.gba) return chip to splitGba(data, block)
        if (chip != null && chip.n64) return chip to (if (chip == FlashChip.GAMESHARK) splitGameshark(data) else if (chip == FlashChip.XPLORER64) splitXplorer(data) else splitN64(data))
        if (chip != null && chip.gb) return chip to splitGb(data, chip)
        if (chip != null) return chip to withFill(chip, split(data, chip), fillKb)
        val first = split(data, FlashChip.NESMAKER)
        val inferred = if (first.mapper == null) FlashChip.NESMAKER else FlashChip.entries.firstOrNull { it.mapper == first.mapper } ?: throw RomImageException(RomImageProblem.CHIP_UNKNOWN)
        return inferred to withFill(inferred, split(data, inferred), fillKb)
    }
}

/**
 * Leitura "raw" do NES: separa o iNES que o firmware devolve em PRG e CHR (sem o cabeçalho de 16 bytes, sem trainer). Igual a _save_nes_raw em cli.py.
 * Devolve null se não houver cabeçalho iNES ou se ele for maior que os dados. CHR vazio = cartucho com CHR-RAM.
 */
class NesRaw(val prg: ByteArray, val chr: ByteArray)

fun splitInesRaw(d: ByteArray): NesRaw? {
    if (d.size < 16 || d[0] != 'N'.code.toByte() || d[1] != 'E'.code.toByte() || d[2] != 'S'.code.toByte() || d[3] != 0x1A.toByte()) return null
    val prgN = (d[4].toInt() and 0xFF) * 16384; val chrN = (d[5].toInt() and 0xFF) * 8192
    if (d.size < 16 + prgN + chrN) return null
    return NesRaw(d.copyOfRange(16, 16 + prgN), d.copyOfRange(16 + prgN, 16 + prgN + chrN))
}

/** Chip de flash de um cartucho de Mega Drive, como o firmware o identifica (DETECT do sistema 7, chip 5). Igual a _md_flash_chip em cli.py. */
class MdFlashChip(val known: Boolean, val ids: String, val chip: String?, val sizeBytes: Long, /** Até onde a flash responde no slot (MD-13); 0 = não sondado ou firmware antigo. */ val reachBytes: Long = 0) {
    /** Códigos do autoselect (ciclos 1 a 4, ex. 017E1000): o ID de 16 bits não diz o layout dos setores do S29GL064N. */
    val codes: String get() = if (' ' in ids) ids.substringAfterLast(' ') else ""

    /**
     * Limite de ROM da placa do cartucho. Se o firmware mediu até onde a flash responde (`reachBytes`), vale a medida; sem ela, a regra é pelo chip: os cartuchos KY / FlashKit com S29GL selecionam a flash só nos 2 MiB de baixo (74HC139 sem registrador) e o resto é a SRAM
     * de save (bancada do md_rewriter, 2026-11-13). Só um aviso: outra placa com o mesmo chip pode ligar os 8 MiB. Igual a board_limit_bytes em md_chip.py.
     */
    val boardLimitBytes: Long? get() = when {
        known && reachBytes > 0 -> reachBytes.takeIf { it < sizeBytes }
        known && chip in BOARD_LIMITED_CHIPS -> BOARD_LIMIT_BYTES
        else -> null
    }

    companion object {
        val BOARD_LIMITED_CHIPS = setOf("S29GL064N", "S29GL-7E")
        const val BOARD_LIMIT_BYTES = 2L shl 20
    }
}

/**
 * Identifica o chip de flash do cartucho de Mega Drive; null se o firmware não tem o programador de flash.
 * A sondagem escreve comandos de ID no cartucho (ROM de máscara os ignora): só use quando o usuário pede ou antes de gravar.
 */
fun identifyMdFlash(client: OscrClient, info: DeviceInfo): MdFlashChip? {
    if (!info.flashProg) return null
    val r = client.detect(CartSystem.FLASH, FlashProg.BUS.getValue("md"), 0, 0)
    val known = r.status == 0
    return MdFlashChip(known, r.name, if (known) r.name.substringBeforeLast(' ') else null, if (known || r.name.startsWith("CFI ")) r.romSize else 0L, if (known) r.saveSize else 0L)
}

class VerifyResult(val ok: Boolean, val readCrc: Int, val expectedCrc: Int, val firstDiff: Int?, val readBytes: Int)

/**
 * Confere a gravação do save: lê o save de volta (READ_SAVE com as mesmas opções) e compara com o que foi enviado. Igual a verify_save_written em romimage.py.
 * O WRITE_SAVE do fork não relê (o OSCR relia o arquivo do cartão SD), então a conferência fica no PC. Tamanho diferente conta como diferença.
 */
fun verifySaveWritten(client: OscrClient, system: CartSystem, data: ByteArray, mapper: Int = 0, ramKb: Int = 0, progress: Progress? = null, snesType: Int = 0): VerifyResult {
    val read = client.readSave(system, 0, mapper, ramKb, progress, snesType).data
    var diff: Int? = null
    if (!read.contentEquals(data)) {
        val n = minOf(read.size, data.size)
        diff = (0 until n).firstOrNull { read[it] != data[it] } ?: n
    }
    return VerifyResult(diff == null, crc32(read), crc32(data), diff, read.size)
}

/**
 * (prgKb, chrKb) do DUMP_ROM que confere uma gravação de SNES (D324). O tamanho sobe até um múltiplo de 128 KB (o firmware conta em Mbit).
 * Com um cabeçalho legível, a leitura segue por ele (tipo 0): assim a conferência também acusa uma ROM gravada com a fiação errada. Sem cabeçalho legível
 * (homebrew, imagem de teste) o firmware recusaria o cartucho, então o tipo vem da fiação que foi gravada. Igual a snes_verify_params em romimage.py.
 */
fun snesVerifyParams(chip: FlashChip, rom: ByteArray): Pair<Int, Int> {
    val kb = (rom.size + 128 * 1024 - 1) / (128 * 1024) * 128
    if (SnesWiring.ofFile(rom) != null) return kb to 0
    val type = if (chip.code == 1 || chip.code == 3) "lorom" else if (kb > 4096) "exhirom" else "hirom"      // 1 e 3: LoROM e ExLoROM
    return kb to SnesType.CODES.getValue(type)
}

/**
 * Confere a gravação: lê o cartucho de volta (DUMP_ROM com o mapper do chip e os tamanhos gravados) e compara com o que foi enviado.
 * O OSCR original só confere cada byte durante a gravação; esta leitura completa pega também o que mudou depois. Igual a verify_written em romimage.py.
 */
fun verifyWritten(client: OscrClient, system: CartSystem, chip: FlashChip, img: RomImage, progress: Progress? = null): VerifyResult {
    // N64: prg_kb do DUMP_ROM é o tamanho em MB (1 a 64); a ROM tem sempre um número inteiro de setores de 128 KB, então lê-se o MB seguinte e compara-se o prefixo
    val snesGame = chip.snes && !chip.snesAcc
    val snes = if (snesGame) snesVerifyParams(chip, img.rom ?: img.body) else null
    val res = if (snes != null) client.dumpRom(system, 0, 0, snes.first, snes.second, progress)
              else if (chip.accessory) client.dumpRom(system, 0, chip.backupCode, chip.backupPrg, chip.backupChr, progress)       // Gameshark e Xplorer 64: o backup do próprio acessório (mapper com o bit 15), sem tamanho
              else client.dumpRom(system, 0, chip.mapper, if (chip.n64) (img.body.size + (1 shl 20) - 1) shr 20 else if (chip.pce) RomImages.PCE_READ_KB else img.prgKb, img.chrKb, progress)
    val d = res.data
    val hasHeader = d.size >= 4 && d[0] == 'N'.code.toByte() && d[1] == 'E'.code.toByte() && d[2] == 'S'.code.toByte() && d[3] == 0x1A.toByte()
    val read0 = if (chip == FlashChip.GB_MEGAMEM && d.size >= 16384) d.copyOfRange(16384, d.size) else if (hasHeader) d.copyOfRange(16, d.size) else d       // GB Mega Memory: a ROM de 16 KB vem antes dos dados gravados; NES: cabeçalho iNES sintético
    val exp = img.rom ?: img.body
    val read = if ((snesGame || chip.n64 || chip.cps3 || chip.pce || chip.ws) && read0.size > exp.size) read0.copyOf(exp.size) else read0   // SNES: o tamanho lido é múltiplo de 128 KB; CPS3: a leitura traz o chip inteiro; PC Engine: sempre 1 MB
    var diff: Int? = null
    if (!read.contentEquals(exp)) {
        val n = minOf(read.size, exp.size)
        diff = (0 until n).firstOrNull { read[it] != exp[it] } ?: n
    }
    return VerifyResult(diff == null, crc32(read), crc32(exp), diff, read.size)
}

