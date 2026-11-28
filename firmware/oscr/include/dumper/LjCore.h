// SPDX-License-Identifier: GPL-3.0-or-later
// Bandai Little Jammer (F-20, D263): 5 V, adaptador de 48 pinos (1,25 mm, o mesmo formato do WonderSwan, com outra ligação) no slot SNES;
// pinagem no cabeçalho de src/cores/LittleJammer.cpp do OSCR. As regras que o fork acrescenta em volta do núcleo: tamanho em KB -> índice da
// tabela `LJ` do núcleo {1, 2, 4} MB, tamanho do arquivo e classificação do que o slot devolveu. A leitura é o `readROM` do OSCR (endereçamento
// direto de A-1 a A20, sem troca de banco). Código puro: testado no PC em pc-tests/test_lj.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace lj
{
  enum : uint8_t
  {
    kOk = 0,           ///< o barramento devolve dados variados: há cartucho (a ROM do Little Jammer não tem assinatura que o núcleo confira)
    kNoCart = 1,       ///< slot vazio: o barramento lê sempre o mesmo valor ($00 ou $FF)
  };

  constexpr uint32_t kBase = 0;          ///< o `readROM` começa em 0; a sondagem lê daí
  constexpr uint8_t kSizeCount = 3;
  constexpr uint8_t kBadIndex = 0xFF;

  /// Tamanhos do menu "Set Size" do OSCR (tabela `LJ` do núcleo, em MB), em KB. A ordem é a da tabela: o índice vai para `romSize`.
  inline uint16_t sizeKb(uint8_t index)
  {
    return index < kSizeCount ? uint16_t(1024U << index) : 0;
  }

  /// KB informado pelo PC -> índice da tabela do núcleo (`kBadIndex` se o tamanho não existe). O campo `size` de lj.json é esse índice.
  inline uint8_t sizeIndex(uint16_t kb)
  {
    for (uint8_t i = 0; i < kSizeCount; i++) if (sizeKb(i) == kb) return i;
    return kBadIndex;
  }

  /// Bytes que o `readROM` do núcleo grava para o tamanho pedido (0 se o tamanho não existe).
  inline uint32_t fileBytes(uint16_t kb)
  {
    return sizeIndex(kb) == kBadIndex ? 0 : uint32_t(kb) * 1024UL;
  }

  /// `sample` são `n` bytes lidos a partir de 0. Slot vazio = amostra com um valor só, $00 ou $FF (a mesma heurística do TRS-80, Pyuuta e ColecoVision).
  inline uint8_t classify(uint8_t const * sample, uint8_t n)
  {
    if (n < 2) return kNoCart;
    for (uint8_t i = 1; i < n; i++) if (sample[i] != sample[0]) return kOk;
    return (sample[0] == 0xFF || sample[0] == 0x00) ? kNoCart : kOk;
  }
} }  // namespace oscr::lj
