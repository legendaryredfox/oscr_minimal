// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

/** Variante do cartucho repro de Game Boy para o WRITE_ROM (D318), sondada pelo firmware sem apagar nada. Igual a host/oscr_host/gbvariant.py e GbProbe.h. */
object GbVariant {
    const val REQUEST = 0x8000              // campo mapper do DETECT que pede a sondagem
    const val NAME = "GBFLASH"              // nome fixo da resposta; outro nome = firmware sem a sondagem
    const val MBC_UNKNOWN = 254             // flash 29F pelo WR, mas vazia: o MBC não dá para medir
    private val CHIP = mapOf(1 to FlashChip.GB_DIY_MBC3, 2 to FlashChip.GB_DIY_MBC5, 3 to FlashChip.GB_HDR_MBC30, 6 to FlashChip.GB_ORANGE_FM, 7 to FlashChip.GB_39SF_MBC5, 8 to FlashChip.GB_CFI)

    /** [chip] null = não achou; [fromFile] = o MBC veio do arquivo porque a flash está vazia; [oldFirmware] = o firmware não conhece a sondagem. */
    data class Result(val chip: FlashChip?, val fromFile: Boolean = false, val oldFirmware: Boolean = false)

    /** Variante 29F pelo tipo de cartucho do cabeçalho da ROM ($147): MBC3 ou MBC5; null nos outros. */
    fun fileChip(rom: ByteArray): FlashChip? = when (if (rom.size > 0x147) rom.u8(0x147) else 0) {
        in 0x0F..0x13 -> FlashChip.GB_DIY_MBC3
        in 0x19..0x1E -> FlashChip.GB_DIY_MBC5
        else -> null
    }

    fun decide(r: DetectResult, rom: ByteArray): Result = when {
        r.name != NAME -> Result(null, oldFirmware = true)
        r.status != 0 -> Result(null)
        r.saveType == MBC_UNKNOWN -> Result(fileChip(rom), fromFile = true)
        else -> Result(CHIP[r.saveType])
    }

    fun probe(client: OscrClient, rom: ByteArray): Result = decide(client.detect(CartSystem.GB, REQUEST), rom)
}
