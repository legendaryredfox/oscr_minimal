// SPDX-License-Identifier: GPL-3.0-or-later
// Commodore 64 (F-20, D257): 5 V, adaptador de 44 pinos no slot SNES (pinagem no cabeçalho de src/cores/Commodore64.cpp do OSCR).
// As regras que o fork acrescenta em volta do núcleo: mapper (0 a 21, o `switch (mapper)` do `readROM`) e tamanho em KB -> índice da
// tabela `romSizes` do núcleo (o menu "Set Mapper" do OSCR lê a faixa de cada mapper do arquivo `c64-mappers` do cartão SD, que aqui
// não existe), tamanho do arquivo (o que o `readROM` lê de fato) e classificação do que o slot devolveu. A leitura é o `readROM` do OSCR.
// Código puro: testado no PC em pc-tests/test_c64.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace c64
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho
    kNoCart = 1,       ///< slot vazio: ROML e ROMH leem sempre o mesmo valor ($00 ou $FF)
  };

  constexpr uint8_t kMapperCount = 22;   ///< mappers 0 a 21 do `readROM` do núcleo
  constexpr uint8_t kSizeCount = 10;
  constexpr uint8_t kBadIndex = 0xFF;
  constexpr uint8_t kNormal = 0;         ///< Normal (4, 8 e 16 KB) e Ultimax (8 e 16 KB)
  constexpr uint8_t kOcean = 5;          ///< Ocean: 32 a 512 KB (bancos de 8 KB pelo $DE00)
  constexpr uint8_t kMagicDesk = 19;     ///< Magic Desk, Domark, HES Australia: 32, 64 ou 128 KB

  /// Tabela `romSizes` do núcleo, em KB (o índice vai para `romSize`).
  inline uint16_t romKb(uint8_t index)
  {
    static const uint16_t kTab[kSizeCount] = { 4, 8, 12, 16, 20, 32, 64, 128, 256, 512 };
    return index < kSizeCount ? kTab[index] : 0;
  }

  /// KB que o `readROM` do núcleo lê nos mappers de tamanho fixo; 0 nos de tamanho variável (0, 5 e 19) e fora da faixa.
  /// Os nomes e tamanhos são os do `switch (mapper)` do núcleo (a mesma lista do `c64mapsize[]` do OSCR legado, vendor/oscr/legacy/Cart_Reader/C64.ino).
  inline uint16_t fixedKb(uint8_t mapper)
  {
    static const uint16_t kTab[kMapperCount] = {
      0,     //  0 Normal / Ultimax (variável)
      32,    //  1 Action Replay
      16,    //  2 KCS Power Cartridge
      64,    //  3 Final Cartridge III
      16,    //  4 Simons Basic
      0,     //  5 Ocean (variável)
      8,     //  6 Expert Cartridge
      128,   //  7 Fun Play, Power Play
      64,    //  8 Super Games
      32,    //  9 Atomic Power
      8,     // 10 Epyx Fastload
      16,    // 11 Westermann Learning
      8,     // 12 Rex Utility
      16,    // 13 Final Cartridge I
      64,    // 14 Magic Formel
      512,   // 15 C64 Game System, System 3
      16,    // 16 WarpSpeed
      128,   // 17 Dinamic
      20,    // 18 Zaxxon, Super Zaxxon (SEGA)
      0,     // 19 Magic Desk, Domark, HES Australia (variável)
      64,    // 20 Super Snapshot 5
      64,    // 21 Comal-80
    };
    return mapper < kMapperCount ? kTab[mapper] : 0;
  }

  /// Índice da `romSizes` cujo tamanho é `kb` (`kBadIndex` se não existe).
  inline uint8_t indexOfKb(uint16_t kb)
  {
    for (uint8_t i = 0; i < kSizeCount; i++) if (romKb(i) == kb) return i;
    return kBadIndex;
  }

  /// Mapper e tamanho em KB -> índice da `romSizes` (`kBadIndex` se o `readROM` não lê esse tamanho como pedido).
  /// Normal/Ultimax: 4, 8 ou 16 (com o índice 2, 12 KB, o núcleo lê 16 KB). Ocean: 32 a 512. Magic Desk: 32, 64 ou 128.
  /// Tamanho fixo: o do mapper, ou 0 para "o do mapper".
  inline uint8_t sizeIndex(uint16_t mapper, uint16_t kb)
  {
    if (mapper >= kMapperCount) return kBadIndex;
    switch (mapper)
    {
    case kNormal: return (kb == 4 || kb == 8 || kb == 16) ? indexOfKb(kb) : kBadIndex;
    case kOcean: return (kb >= 32 && kb <= 512) ? indexOfKb(kb) : kBadIndex;
    case kMagicDesk: return (kb == 32 || kb == 64 || kb == 128) ? indexOfKb(kb) : kBadIndex;
    default:
      {
        uint16_t f = fixedKb(uint8_t(mapper));
        return (kb == 0 || kb == f) ? indexOfKb(f) : kBadIndex;
      }
    }
  }

  /// Bytes do arquivo: o que o `readROM` lê. No modo Ultimax (/EXROM alto e /GAME baixo) o mapper 0 lê 8 KB em $E000 e, com 16 KB, mais 8 KB em $8000;
  /// com 4 KB pedidos, o núcleo lê os 8 KB de $E000. 0 sem combinação válida.
  inline uint32_t fileBytes(uint16_t mapper, uint16_t kb, bool ultimax)
  {
    uint8_t idx = sizeIndex(mapper, kb);
    if (idx == kBadIndex) return 0;
    uint16_t real = romKb(idx);
    if (mapper == kNormal && ultimax && real < 8) real = 8;
    return uint32_t(real) * 1024UL;
  }

  /// `readPorts` do núcleo: bit 0 = /GAME (PH3), bit 1 = /EXROM (PH4). Ultimax = 2 (/EXROM alto, /GAME baixo), o mesmo teste do `readROM`.
  inline bool isUltimax(uint8_t ports) { return (ports & 3) == 2; }

  /// `sample` são `n` bytes lidos com ROML ou ROMH baixo. Slot vazio = amostra com um valor só, $00 ou $FF (a mesma heurística do VIC-20).
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }

  /// Cartucho de partida automática em $8000: "CBM80" ($C3 $C2 $CD $38 $30) a partir de $8004. `sample` começa em $8000 e tem `n` bytes.
  inline bool cbm80(uint8_t const * sample, uint8_t n)
  {
    static const uint8_t kSig[5] = { 0xC3, 0xC2, 0xCD, 0x38, 0x30 };
    if (n < 9) return false;
    for (uint8_t i = 0; i < 5; i++) if (sample[4 + i] != kSig[i]) return false;
    return true;
  }
} }  // namespace oscr::c64
