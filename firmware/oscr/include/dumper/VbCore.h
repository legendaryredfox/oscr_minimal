// SPDX-License-Identifier: GPL-3.0-or-later
// Nintendo Virtual Boy (F-20, D264): 5 V, adaptador de 60 pinos (2,00 mm) no slot SNES; pinagem no cabeçalho de src/cores/VirtualBoy.cpp do OSCR.
// O núcleo acha o jogo pelo serial do cabeçalho (`checkCart`: tamanho da ROM e SRAM de 8 KB dos jogos conhecidos). As regras que o fork acrescenta em
// volta: o tamanho que o PC pode impor (cartucho desconhecido, menu "Set Size" do OSCR), os bytes de ROM e de save e a classificação do slot.
// A janela de leitura (`readWindow`) é a do `readROM` do OSCR legado (VBOY.ino), que o fork restaurou no núcleo (D264). Testado em pc-tests/test_vb.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace vb
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados (ou o núcleo reconheceu o serial): há cartucho
    kNoCart = 1,       ///< slot vazio: o barramento lê sempre o mesmo valor ($00 ou $FF)
  };

  constexpr uint16_t kSramKb = 8;        ///< SRAM dos jogos com save (o `checkCart` só conhece 8 KB)
  constexpr uint8_t kSizeCount = 5;

  /// Tamanhos do menu "Set Size" do OSCR (`setRomSize`), em KB, na ordem do menu.
  inline uint16_t sizeKb(uint8_t index)
  {
    static const uint16_t kTab[kSizeCount] = { 64, 512, 1024, 2048, 4096 };
    return index < kSizeCount ? kTab[index] : 0;
  }

  inline bool romKbValid(uint16_t kb)
  {
    for (uint8_t i = 0; i < kSizeCount; i++) if (sizeKb(i) == kb) return true;
    return false;
  }

  /// Bytes de ROM a ler: o KB do PC quando vale; 0 do PC = o que o `checkCart` achou (`detected`, 0 se o serial é desconhecido); outro valor = 0 (inválido).
  inline uint32_t romBytes(uint16_t kb, uint32_t detected)
  {
    if (kb == 0) return detected;
    return romKbValid(kb) ? uint32_t(kb) * 1024UL : 0;
  }

  /// KB de save que o PC pode pedir: 0 (o que o `checkCart` achou) ou 8.
  inline bool ramKbValid(uint16_t kb) { return kb == 0 || kb == kSramKb; }

  /// Bytes de save: 8 do PC = 8 KB; 0 do PC = o que o `checkCart` achou (`detected`); outro valor = 0.
  inline uint32_t saveBytes(uint16_t kb, uint32_t detected)
  {
    return kb == kSramKb ? uint32_t(kSramKb) * 1024UL : (kb == 0 ? detected : 0);
  }

  /// Janela de leitura em endereços de palavra (o que o `readROM` passa ao `readWord`): de 0 a metade do tamanho; nos de 4 MB (Hyper Fighting,
  /// endereçamento de cima para baixo) os últimos 2 M palavras abaixo de $1000000, como o VBOY.ino do OSCR legado.
  inline void readWindow(uint32_t cartBytes, uint32_t & start, uint32_t & end)
  {
    uint32_t words = cartBytes / 2;
    start = cartBytes == 0x400000UL ? 0x1000000UL - words : 0;
    end = cartBytes == 0x400000UL ? 0x1000000UL : words;
  }

  /// `sample` são `n` bytes lidos a partir de 0. Slot vazio = amostra com um valor só, $00 ou $FF (a mesma heurística dos outros sistemas da F-20).
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }
} }  // namespace oscr::vb
