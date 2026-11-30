// SPDX-License-Identifier: GPL-3.0-or-later
// Benesse Pocket Challenge W (F-20, D269): 5 V, adaptador de 38 pinos (1,27 mm) no slot SNES; o núcleo PocketChallengeW.cpp do OSCR usa o barramento do
// próprio slot com o endereço baixo multiplexado (AD0 a AD7 em PC, travados no HC573 do cartucho pelo LE no PH0), A8 a A15 em PK e A16 a A21 em PL0 a PL5;
// 1A (PH3) e 1B (PH4) escolhem ROM, SRAM ou a RAM interna da CPU, WE no PH5 e OE no PH6. O `check_multi` e o `detect_rom_size` do núcleo acham o tamanho;
// as regras que o fork acrescenta em volta deles: os tamanhos que eles devolvem, o tamanho do save e a classificação do slot. Código puro: testado no PC em
// pc-tests/test_pcw.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace pcw
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho
    kNoCart = 1,       ///< slot vazio: o barramento lê sempre o mesmo valor ($00 ou $FF; o `DATA_READ` do núcleo liga os pull-ups)
  };

  constexpr uint32_t kSramBytes = 0x8000;    ///< o `readSRAM` e o `writeSRAM` do núcleo leem e gravam sempre 32 KB (de 0 a $7FFF)

  /// Tamanhos que o `detect_rom_size` (espelho em 1 ou 2 MB, senão 4 MB) e o `check_multi` (2 ou 4 MB) do núcleo põem em `romSize`.
  inline bool romBytesValid(uint32_t bytes) { return bytes == 0x100000UL || bytes == 0x200000UL || bytes == 0x400000UL; }

  /// `sample` são `n` bytes lidos a partir do endereço 0. Slot vazio = amostra com um valor só, $00 ou $FF.
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }
} }  // namespace oscr::pcw
