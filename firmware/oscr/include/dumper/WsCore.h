// SPDX-License-Identifier: GPL-3.0-or-later
// Bandai WonderSwan / WonderSwan Color e Benesse Pocket Challenge V2 (F-20, D268): 3,3 V, adaptador de 48 pinos (1,25 mm) no slot SNES; o núcleo
// WonderSwan.cpp do OSCR usa o barramento do próprio slot (A-1 a A6 em PF, A7 a A14 em PK, A15 a A18 em PL0 a PL3, D0 a D7 em PC, D8 a D15 em PA,
// /RST no PH0, /CART no PH3, /MMC no PH4, /WE no PH5, /OE no PH6, CLK no PE5, IO no PE4, INT no PG5). O `getCartInfo` do núcleo lê o cabeçalho do fim
// da ROM; as regras que o fork acrescenta em volta dele: as tabelas de tamanho do cabeçalho (espelho dos `switch` do núcleo), o tamanho forçado pelo
// PC e os bytes do save. Código puro: testado no PC em pc-tests/test_ws.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace ws
{
  enum : uint8_t
  {
    kOk = 0,           ///< o MMC destravou e o cabeçalho passou no `headerCheck` do núcleo
    kNoCart = 1,       ///< o `cartOn` do núcleo não destravou o MMC ou não achou cabeçalho válido (slot vazio, cartucho mal encaixado)
    kBadArgs = 2,      ///< tamanho forçado que o laço de bancos do núcleo não lê
  };

  /// `saveType` do `getCartInfo`: 0 sem save, 1 SRAM, 2 EEPROM, 0xFF byte do cabeçalho que o núcleo não conhece.
  constexpr uint8_t kSaveNone = 0;
  constexpr uint8_t kSaveSram = 1;
  constexpr uint8_t kSaveEeprom = 2;
  constexpr uint8_t kSaveUnknown = 0xFF;

  constexpr uint16_t kBankKb = 64;           ///< o `readROM` troca o banco do segmento 2 (porta $C2) de 64 em 64 KB, do banco 256 - n até $FF
  constexpr uint16_t kMaxKb = 16384;         ///< 256 bancos: o maior tamanho do cabeçalho (byte $09, 128 Mbit)

  /// Bytes da ROM pelo byte de tamanho do cabeçalho ($FFFFA), como o `switch (romSize)` do `getCartInfo` (o núcleo deixa de fora $00, $05 e $07).
  inline uint32_t headerRomBytes(uint8_t sizeByte)
  {
    switch (sizeByte)
    {
    case 0x01: return 131072UL * 2;
    case 0x02: return 131072UL * 4;
    case 0x03: return 131072UL * 8;
    case 0x04: return 131072UL * 16;
    case 0x06: return 131072UL * 32;
    case 0x08: return 131072UL * 64;
    case 0x09: return 131072UL * 128;
    default: return 0;
    }
  }

  /// `sramSize` do núcleo depois do `getCartInfo` (em Kbit) e o tipo: bytes do save (`sramSize << 7`, a conta do `readSRAM` e do `readEEPROM`).
  inline uint32_t saveBytes(uint8_t saveType, uint32_t sramKbit)
  {
    if (saveType != kSaveSram && saveType != kSaveEeprom) return 0;
    return sramKbit << 7;
  }

  /// Tamanho forçado pelo PC (`prg_kb`): 0 = o cabeçalho diz; senão múltiplo de 64 KB, de 64 KB a 16 MB (o laço de bancos do `readROM`).
  inline bool romKbValid(uint16_t kb) { return kb == 0 || (kb % kBankKb == 0 && kb <= kMaxKb); }

  constexpr uint32_t kWitchMaxBytes = 65520;  ///< sistema do WonderWitch: o banco $FE menos os 16 bytes do código de partida

  /// WRITE_ROM do WonderWitch (D306): arquivo .fbin de tamanho par. Maior que 65520 bytes é recusado (o OSCR cortava e gravava um sistema incompleto).
  inline bool witchSizeOk(uint32_t bytes) { return bytes >= 128 && bytes % 2 == 0 && bytes <= kWitchMaxBytes; }

  /// Bytes do arquivo de ROM: o tamanho forçado ou o do cabeçalho (0 = nenhum dos dois: o PC tem que dizer).
  inline uint32_t romBytes(uint16_t forcedKb, uint32_t headerBytes)
  {
    if (forcedKb != 0) return romKbValid(forcedKb) ? uint32_t(forcedKb) * 1024UL : 0;
    return headerBytes;
  }
} }  // namespace oscr::ws
