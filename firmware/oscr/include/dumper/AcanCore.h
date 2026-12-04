// SPDX-License-Identifier: GPL-3.0-or-later
// Funtech Super A'can (F-20, D276): 5 V, o adaptador da comunidade (PR #715 do OSCR: PCB de 1,2 mm no slot SNES com um slot de NES de 72 pinos
// modificado) serve sem mudança, porque o slot SNES daqui tem a pinagem da HW5. O `checkROM` do OSCR reseta o cartucho e acha o tamanho pela assinatura
// em $2000 (CRC32 de 128 bytes = 0xA2BC9D7A) e pelo espelho dela a cada 512 KB; o save é a SRAM em $EC0000 (byte baixo de cada palavra, 32 KB) e o
// UM6650 (256 bytes). Aqui só as regras em volta. Código puro: testado no PC em pc-tests/test_acan.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace acan
{
  enum : uint8_t
  {
    kOk = 0,           ///< o `checkROM` achou a assinatura em $2000
    kNoCart = 1,       ///< sem assinatura e a amostra de $2000 lê um valor só: barramento solto
    kOddHeader = 4,    ///< sem assinatura, mas com dados: o PC tem que dizer o tamanho da ROM
  };

  constexpr uint32_t kSramBytes = 0x8000UL;   ///< `readSRAM`: 64 blocos de 1024 endereços, 512 bytes (o byte baixo) de cada
  constexpr uint32_t kUmBytes = 256;          ///< `readUM6650`: 256 bytes
  constexpr uint8_t kSaveSram = 0, kSaveUm6650 = 1;   ///< campo `mapper` do save

  /// Bytes do save pela parte pedida (0 = parte que não existe).
  inline uint32_t saveBytes(uint16_t part) { return part == kSaveSram ? kSramBytes : part == kSaveUm6650 ? kUmBytes : 0; }

  /// `--prg` (KB): 0 = o `checkROM` diz; senão múltiplo de 512 KB até 8192 (os passos e o teto do `getRomSize`).
  inline bool romKbValid(uint16_t kb) { return kb == 0 || (kb % 512 == 0 && kb <= 8192); }
  inline uint32_t romFor(uint16_t kb, uint32_t detected) { return kb ? (romKbValid(kb) ? uint32_t(kb) * 1024UL : 0) : detected; }

  /// WRITE_ROM nos repro (D277): múltiplo de 512 KB (os blocos de 512 bytes do `flashCart` e os passos do `getRomSize`) até 8 MB.
  inline bool writeSizeOk(uint32_t bytes) { return bytes && bytes % 0x80000UL == 0 && bytes <= 0x800000UL; }

  /// `found` = tamanho que o `checkROM` achou (0 = sem assinatura); `w` = amostra de palavras de $2000 quando não achou.
  inline uint8_t classify(uint32_t found, const uint16_t * w, uint8_t n)
  {
    if (found) return kOk;
    for (uint8_t i = 1; i < n; i++) if (w[i] != w[0]) return kOddHeader;
    return kNoCart;
  }
}}
