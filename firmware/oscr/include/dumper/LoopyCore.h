// SPDX-License-Identifier: GPL-3.0-or-later
// Casio Loopy (F-20, D274): 5 V, adaptador do slot SNES para o conector de 90 pinos (2,1 mm) do cartucho; pinagem no cabeçalho de
// src/cores/CasioLoopy.cpp do OSCR. O cabeçalho do cartucho traz, em palavras big-endian, os ponteiros da ROM no mapa do SH-1 ($0E000000: primeira palavra
// depois do cabeçalho e última palavra), a soma interna e os ponteiros da SRAM ($02000000: primeiro e último byte). O `refreshCart` do OSCR faz
// `cartSize` = último + 2 e `sramSize` = último - primeiro + 1 sem conferir nada ("TODO sanity check"); aqui as conferências que o DETECT e o
// `prepare` fazem antes de chamar o `readROM` e o `readSRAM` do núcleo. Código puro: testado no PC em pc-tests/test_loopy.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace loopy
{
  enum : uint8_t
  {
    kOk = 0,           ///< ponteiros da ROM dentro do mapa do SH-1
    kNoCart = 1,       ///< as 12 palavras do cabeçalho iguais: barramento solto
    kOddHeader = 4,    ///< dados sem ponteiros válidos: o PC tem que dizer o tamanho da ROM
  };

  constexpr uint32_t kRomBase = 0x0E000000UL;     ///< LOOPY_MAP_ROM_ZERO do núcleo
  constexpr uint32_t kSramBase = 0x02000000UL;    ///< LOOPY_MAP_SRAM_ZERO do núcleo
  constexpr uint32_t kRomMax = 0x400000UL;        ///< A0 a A21 do conector: 4 MB
  constexpr uint32_t kSramMax = 0x20000UL;        ///< teto de sanidade da SRAM (os jogos usam 8 a 32 KB)
  constexpr uint32_t kBlock = 512;                ///< o `readROM` e o `readSRAM` do núcleo só gravam blocos inteiros de 512 bytes

  inline uint32_t dword(const uint16_t * h, uint8_t i) { return (uint32_t(h[i]) << 16) | h[i + 1]; }

  /// Bytes da ROM pelo cabeçalho (`h` = 12 palavras de $00 a $16), como o `refreshCart` calcula; 0 se os ponteiros saem do mapa ou o tamanho
  /// não é múltiplo de 512 (o `readROM` perderia o fim).
  inline uint32_t romBytes(const uint16_t * h)
  {
    uint32_t start = dword(h, 0), end = dword(h, 2);
    if (start < kRomBase || end < start || end >= kRomBase + kRomMax || (end & 1)) return 0;
    uint32_t n = end - kRomBase + 2;
    return n % kBlock ? 0 : n;
  }

  /// Bytes da SRAM pelo cabeçalho; 0 = sem save (ponteiros fora do mapa, tamanho acima do teto ou fora dos blocos de 512).
  inline uint32_t sramBytes(const uint16_t * h)
  {
    uint32_t s = dword(h, 8), e = dword(h, 10);
    if (s < kSramBase || e < s || e - kSramBase >= kSramMax) return 0;
    uint32_t n = e - s + 1;
    return n % kBlock ? 0 : n;
  }

  /// `--prg` (KB) do PC: 0 = o cabeçalho diz; senão múltiplo de 512 KB até 4096.
  inline bool romKbValid(uint16_t kb) { return kb == 0 || (kb % 512 == 0 && kb <= 4096); }
  inline uint32_t romFor(uint16_t kb, uint32_t detected) { return kb ? (romKbValid(kb) ? uint32_t(kb) * 1024UL : 0) : detected; }

  inline uint8_t classify(const uint16_t * h)
  {
    bool same = true;
    for (uint8_t i = 1; i < 12; i++) if (h[i] != h[0]) same = false;
    if (same) return kNoCart;
    return romBytes(h) ? kOk : kOddHeader;
  }
}}
