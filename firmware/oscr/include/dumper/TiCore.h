// SPDX-License-Identifier: GPL-3.0-or-later
// Texas Instruments TI-99/4A (F-20, D273): 5 V, adaptador de 36 pinos (2,54 mm) no slot SNES; pinagem no cabeçalho de src/cores/TI99.cpp do OSCR.
// O cartucho tem até duas memórias: a CROM ($6000-$7FFF, barramento comum, com troca de banco) e até cinco GROMs de 6 KB (GROM 3 a 7, endereço e dado
// multiplexados em D0 a D7 com o clock GRC). Cada `DUMP_ROM` lê uma parte, escolhida pelo campo `mapper`: 0 a 2 = CROM com o mapper do OSCR (Normal,
// MBX, TI-CALC) e `prg_kb` = tamanho; 3 a 7 = GROM n. Aqui só as regras em volta do núcleo. Código puro: testado no PC em pc-tests/test_ti99.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace ti99
{
  enum : uint8_t
  {
    kOk = 0,           ///< CROM ou GROM 3 começa com $AA (cabeçalho padrão do TI-99)
    kNoCart = 1,       ///< as duas amostras leem um valor só ($00 ou $FF): slot vazio
    kOddHeader = 4,    ///< há dados, mas nenhum dos dois começa com $AA (a leitura segue)
  };

  constexpr uint8_t kMapperNormal = 0, kMapperMbx = 1, kMapperCalc = 2;   ///< `mapperDetail->id` do `readCROM` do núcleo
  constexpr uint8_t kGromFirst = 3, kGromLast = 7;
  constexpr uint32_t kGromBytes = 0x1800;   ///< `readSegmentGROM(0x6000, 0x7800)` e os outros quatro: 6 KB cada
  constexpr uint8_t kBadIndex = 0xFF;
  constexpr uint8_t kHeader = 0xAA;

  inline bool isCrom(uint8_t part) { return part <= kMapperCalc; }
  inline bool isGrom(uint8_t part) { return part >= kGromFirst && part <= kGromLast; }

  /// Índice de `romSizes` do núcleo ({0, 4, 8, 12, 16} KB) para a CROM. Normal: 4, 8, 12 ou 16 KB. MBX e TI-CALC leem sempre 16 KB (0 ou 16 aceitos).
  inline uint8_t cromIndex(uint8_t mapper, uint16_t kb)
  {
    if (mapper == kMapperNormal) return (kb == 4 || kb == 8 || kb == 12 || kb == 16) ? uint8_t(kb / 4) : kBadIndex;
    if (mapper == kMapperMbx || mapper == kMapperCalc) return (kb == 0 || kb == 16) ? 4 : kBadIndex;
    return kBadIndex;
  }

  /// Bytes do arquivo da parte pedida (0 se as opções não valem). MBX: 3 KB de ROM, 1 KB de RAM em $FF e 3 bancos de 4 KB = 16 KB.
  inline uint32_t partBytes(uint8_t part, uint16_t kb)
  {
    if (isGrom(part)) return kGromBytes;
    uint8_t idx = cromIndex(part, kb);
    return idx == kBadIndex ? 0 : uint32_t(idx) * 4096UL;
  }

  inline bool constant(uint8_t const * s, uint8_t n)
  {
    for (uint8_t i = 1; i < n; i++) if (s[i] != s[0]) return false;
    return s[0] == 0x00 || s[0] == 0xFF;
  }

  /// `crom` e `grom`: `n` bytes de $6000 de cada memória (a sondagem `probe` do fork).
  inline uint8_t classify(uint8_t const * crom, uint8_t const * grom, uint8_t n)
  {
    if (n < 2) return kNoCart;
    if (crom[0] == kHeader || grom[0] == kHeader) return kOk;
    return (constant(crom, n) && constant(grom, n)) ? kNoCart : kOddHeader;
  }
} }  // namespace oscr::ti99
