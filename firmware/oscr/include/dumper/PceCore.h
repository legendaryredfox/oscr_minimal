// SPDX-License-Identifier: GPL-3.0-or-later
// PC Engine / TurboGrafx-16 (F-20, D267): 5 V, adaptador passivo de HuCard (38 contatos) no slot SNES; o núcleo PCEngine.cpp do OSCR usa o barramento do
// próprio slot (A0 a A19 em PF, PK e PL0 a PL3, /CS no PL4, D0 a D7 em PC, RD no PH3, WR no PH5, RESET no PH0). As regras que o fork acrescenta em volta
// do núcleo: o modo de leitura (o menu "HuCard" / "TurboChip" do OSCR), o tamanho forçado (o "Set 1024K ROM size" do menu), o banco do Tennokoe Bank,
// os tamanhos que o `detect_rom_size` do núcleo devolve e a classificação do slot. Código puro: testado no PC em pc-tests/test_pce.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace pce
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho
    kNoCart = 1,       ///< slot vazio: o barramento lê sempre o mesmo valor ($00 ou $FF)
    kBadArgs = 2,      ///< modo, tamanho ou banco que o núcleo não tem
  };

  /// `mode` do núcleo (enum `Mode` de PCEngine.cpp): HuCard inverte a ordem dos bits do dado, TurboChip lê como vem ("HuCard Not Swapped" no menu).
  constexpr uint8_t kModeHuCard = 0;
  constexpr uint8_t kModeTurboChip = 1;
  constexpr uint8_t kModeFlash = 2;        ///< HuCard repro com flash (D305): a mesma ordem de bits do HuCard
  constexpr uint16_t kForcedKb = 1024;     ///< FORCED_SIZE do núcleo: o único tamanho que o menu do OSCR força
  constexpr uint8_t kBankCount = 4;        ///< Tennokoe Bank: 4 bancos de 2 KB (o menu vai do banco 1 ao 4)
  constexpr uint16_t kBankKb = 2;
  constexpr uint32_t kBankBytes = 2048UL;

  inline bool modeValid(uint16_t mode) { return mode == kModeHuCard || mode == kModeTurboChip; }

  /// ROM: 0 = o núcleo detecta pelo espelhamento (`detect_rom_size`), 1024 = forçado.
  inline bool romKbValid(uint16_t kb) { return kb == 0 || kb == kForcedKb; }

  /// WRITE_ROM nos HuCards repro (D305): múltiplo de 8 KB (um banco; um arquivo com cabeçalho de 512 bytes não passa) até 1 MB, o maior chip do OSCR.
  inline bool writeSizeOk(uint32_t bytes) { return bytes && bytes % 8192UL == 0 && bytes <= 1048576UL; }

  /// Save (Tennokoe Bank): o `mapper` é o banco (0 a 3) e o `prg_kb` é 0 ou 2.
  inline bool bankValid(uint16_t bank, uint16_t kb) { return bank < kBankCount && (kb == 0 || kb == kBankKb); }

  /// Tamanhos, em KB, que o `detect_rom_size` do núcleo põe em `romSize` (2560 = Street Fighter II' com troca de banco; 384 lê dois trechos).
  inline bool detectedKbValid(uint32_t kb)
  {
    static const uint16_t kTab[] = { 16, 32, 128, 256, 384, 512, 768, 1024, 2560 };
    for (uint8_t i = 0; i < sizeof kTab / sizeof kTab[0]; i++) if (kTab[i] == kb) return true;
    return false;
  }

  /// Bytes do arquivo de ROM: o tamanho forçado, ou o que o núcleo detectou (0 se não for um dos dele).
  inline uint32_t romBytes(uint16_t forcedKb, uint32_t detectedKb)
  {
    if (forcedKb == kForcedKb) return uint32_t(kForcedKb) * 1024UL;
    return detectedKbValid(detectedKb) ? detectedKb * 1024UL : 0;
  }

  /// `sample` são `n` bytes lidos a partir do endereço 0. Slot vazio = amostra com um valor só, $00 ou $FF (a inversão de bits do HuCard não muda nenhum dos dois).
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }
} }  // namespace oscr::pce
