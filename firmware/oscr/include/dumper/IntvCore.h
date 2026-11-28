// SPDX-License-Identifier: GPL-3.0-or-later
// Mattel Intellivision (F-20, D265): 5 V, adaptador de 44 pinos (2,54 mm) no slot SNES; pinagem no cabeçalho de src/cores/Intellivision.cpp do OSCR.
// O cartucho não diz o mapper nem o tamanho: vêm do PC (como o "Set Mapper" do OSCR). As regras que o fork acrescenta em volta do núcleo: o KB
// que o `readROM` do OSCR lê para cada mapper e índice de tamanho (os trechos do `switch (mapperDetail->id)`), os pares válidos, o tamanho do
// arquivo, o endereço onde a sondagem lê e a classificação do slot. Código puro: testado no PC em pc-tests/test_intv.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace intv
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho
    kNoCart = 1,       ///< slot vazio: o barramento lê sempre o mesmo valor ($00 ou $FF)
  };

  constexpr uint8_t kMapperCount = 10;   ///< casos 0 a 9 do `readROM`
  constexpr uint8_t kSizeCount = 6;
  constexpr uint8_t kBadIndex = 0xFF;

  /// Tabela `romSizes` do núcleo, em KB (o índice vai para `romSize`).
  inline uint8_t sizeKb(uint8_t index)
  {
    static const uint8_t kTab[kSizeCount] = { 8, 12, 16, 24, 32, 48 };
    return index < kSizeCount ? kTab[index] : 0;
  }

  inline uint8_t sizeIndex(uint16_t kb)
  {
    for (uint8_t i = 0; i < kSizeCount; i++) if (sizeKb(i) == kb) return i;
    return kBadIndex;
  }

  /// KB que o `readROM` do núcleo grava com `mapper` e `romSize` = `index` (cada trecho de $1000 palavras dá 8 KB; 0 se o mapper não existe).
  inline uint8_t readKb(uint8_t mapper, uint8_t index)
  {
    switch (mapper)
    {
    case 0: return index == 0 ? 8 : index == 1 ? 12 : index == 2 ? 16 : index == 3 ? 24 : 32;
    case 1:
    case 2: return index <= 2 ? 16 : index == 3 ? 24 : index == 4 ? 32 : 48;
    case 3: return 48;
    case 4: return 16;
    case 5: return index <= 3 ? 24 : 32;
    case 6: case 7: case 8: return 16;
    case 9: return 32;
    default: return 0;
    }
  }

  /// Índice de tamanho para o par (mapper, KB) do PC, ou `kBadIndex` se o `readROM` não lê exatamente esse tamanho com esse mapper.
  inline uint8_t pickIndex(uint16_t mapper, uint16_t kb)
  {
    uint8_t i = sizeIndex(kb);
    if (mapper >= kMapperCount || i == kBadIndex) return kBadIndex;
    return readKb(uint8_t(mapper), i) == kb ? i : kBadIndex;
  }

  inline uint32_t fileBytes(uint16_t mapper, uint16_t kb)
  {
    return pickIndex(mapper, kb) == kBadIndex ? 0 : uint32_t(kb) * 1024UL;
  }

  /// Primeiro endereço (de palavra) que o `readROM` lê com /MSYNC alto: $4800 no Imagic, $6000 no Centipede e no xadrez (o primeiro trecho do
  /// xadrez é lido com /MSYNC baixo), $5000 nos outros. A sondagem lê daí.
  inline uint16_t probeBase(uint16_t mapper)
  {
    return mapper == 7 ? 0x4800 : (mapper == 6 || mapper == 4) ? 0x6000 : 0x5000;
  }

  /// `sample` são `n` bytes (palavras desmontadas) lidos a partir de `probeBase`. Slot vazio = amostra com um valor só, $00 ou $FF.
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }
} }  // namespace oscr::intv
