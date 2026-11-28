// SPDX-License-Identifier: GPL-3.0-or-later
// Commodore VIC-20 (F-20, D256): 5 V, adaptador de 44 pinos no slot SNES (pinagem no cabeçalho de src/cores/VIC20.cpp do OSCR).
// As regras que o fork acrescenta em volta do núcleo: mapa (índice da tabela `VIC20MAP` do núcleo) e tamanho de cada bloco em KB
// -> índice da tabela `VIC20SIZE` do núcleo, tamanho do arquivo, bloco que a sondagem seleciona e classificação do que o slot devolveu.
// A leitura (um ou dois blocos, /BLK1, /BLK2, /BLK3 ou /BLK5) é o `readROM` do OSCR.
// Código puro: testado no PC em pc-tests/test_vic20.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace vic20
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho
    kNoCart = 1,       ///< slot vazio: o bloco lê sempre o mesmo valor ($00 ou $FF)
  };

  constexpr uint8_t kMapCount = 9;
  constexpr uint8_t kSizeCount = 7;
  constexpr uint8_t kBadIndex = 0xFF;

  /// Tabela `VIC20MAP` do núcleo, na mesma ordem (o índice vai para `vic20map`): nibble alto = primeiro bloco, nibble baixo = segundo (0 = não tem).
  /// $2 = /BLK1 ($2000), $4 = /BLK2 ($4000), $6 = /BLK3 ($6000), $7 = metade alta do /BLK3, $A = /BLK5 ($A000), $B = metade alta do /BLK5.
  inline uint8_t mapCode(uint8_t index)
  {
    static const uint8_t kTab[kMapCount] = { 0x20, 0x24, 0x2A, 0x46, 0x60, 0x6A, 0x70, 0xA0, 0xB0 };
    return index < kMapCount ? kTab[index] : 0;
  }

  /// Tabela `VIC20SIZE` do núcleo, na mesma ordem (o índice vai para `romSize`): nibble alto = KB do primeiro bloco, nibble baixo = do segundo.
  inline uint8_t sizeCode(uint8_t index)
  {
    static const uint8_t kTab[kSizeCount] = { 0x20, 0x40, 0x80, 0x44, 0x48, 0x84, 0x88 };
    return index < kSizeCount ? kTab[index] : 0;
  }

  /// KB que o `readROM` do núcleo lê de fato num bloco de código `blk` quando o tamanho pedido é `kb` (0 = combinação que o núcleo não lê como pedido).
  /// /BLK1, /BLK2 e /BLK3 leem 4 KB e, com 8, mais 4; a metade alta do /BLK3 lê só 4; o /BLK5 lê 2, 4 ou 8; a metade alta do /BLK5, 2 ou 4.
  inline bool blockSizeValid(uint8_t blk, uint16_t kb)
  {
    switch (blk)
    {
    case 0x2: case 0x4: case 0x6: return kb == 4 || kb == 8;
    case 0x7: return kb == 4;
    case 0xA: return kb == 2 || kb == 4 || kb == 8;
    case 0xB: return kb == 2 || kb == 4;
    default: return false;
    }
  }

  /// Mapa e KB de cada bloco (o segundo é 0 nos mapas de um bloco só) -> índice da tabela `VIC20SIZE` (`kBadIndex` se não existe).
  inline uint8_t sizeIndex(uint16_t map, uint16_t kb1, uint16_t kb2)
  {
    if (map >= kMapCount) return kBadIndex;
    uint8_t code = mapCode(uint8_t(map)), hi = code >> 4, lo = code & 0x0F;
    if (!blockSizeValid(hi, kb1)) return kBadIndex;
    if (lo == 0 ? kb2 != 0 : !blockSizeValid(lo, kb2)) return kBadIndex;
    for (uint8_t i = 0; i < kSizeCount; i++)
      if ((sizeCode(i) >> 4) == kb1 && (sizeCode(i) & 0x0F) == kb2) return i;
    return kBadIndex;
  }

  /// Bytes do arquivo: o primeiro bloco e, logo depois, o segundo (o núcleo cria dois "arquivos" seguidos; no fluxo serial eles saem concatenados).
  inline uint32_t fileBytes(uint16_t map, uint16_t kb1, uint16_t kb2)
  {
    return sizeIndex(map, kb1, kb2) == kBadIndex ? 0 : (uint32_t(kb1) + kb2) * 1024UL;
  }

  /// Bit de PORTH que seleciona o bloco de código `blk` (o mesmo que o `readROM` do núcleo baixa): PH3 /BLK1, PH4 /BLK2, PH5 /BLK3, PH6 /BLK5.
  inline uint8_t blockBit(uint8_t blk)
  {
    switch (blk)
    {
    case 0x2: return 3;
    case 0x4: return 4;
    case 0x6: case 0x7: return 5;
    case 0xA: case 0xB: return 6;
    default: return 0xFF;
    }
  }

  /// Endereço onde a sondagem começa a ler: o início do primeiro bloco do mapa (`$2000`, `$4000`, `$6000`, `$7000`, `$A000` ou `$B000`).
  inline uint16_t probeBase(uint16_t map)
  {
    return map < kMapCount ? uint16_t(mapCode(uint8_t(map)) >> 4) << 12 : 0;
  }

  /// `sample` são `n` bytes lidos do primeiro bloco. Slot vazio = amostra com um valor só, $00 ou $FF (a mesma heurística do TRS-80 e do ColecoVision).
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }

  /// Cartucho de partida automática em $A000: "A0CBM" em PETSCII ($41 $30 $C3 $C2 $CD) a partir de $A004. `sample` começa em $A000 e tem `n` bytes.
  inline bool autostart(uint8_t const * sample, uint8_t n)
  {
    static const uint8_t kSig[5] = { 0x41, 0x30, 0xC3, 0xC2, 0xCD };
    if (n < 9) return false;
    for (uint8_t i = 0; i < 5; i++) if (sample[4 + i] != kSig[i]) return false;
    return true;
  }
} }  // namespace oscr::vic20
