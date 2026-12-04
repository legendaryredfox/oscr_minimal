// SPDX-License-Identifier: GPL-3.0-or-later
// Bandai Little Jammer Pro (F-20, D272): 3,3 V, adaptador de 48 pinos (1,25 mm, o formato do WonderSwan e do Little Jammer, com outra ligação) no slot SNES;
// pinagem no cabeçalho de src/cores/LittleJammerPro.cpp do OSCR. O cartucho tem duas flashes SPI (U1 e U2, MX25L4005/1605/3205/6405); o `readROM` do OSCR
// identifica as duas pelo RDID (0x9F, serial e depois paralelo) e lê U1 e então U2 no mesmo arquivo. Aqui só as regras em volta: código do `deviceID` do
// núcleo -> bytes que o `readROM` lê de cada chip e o que o DETECT responde. Código puro: testado no PC em pc-tests/test_ljpro.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace ljpro
{
  enum : uint8_t
  {
    kOk = 0,           ///< o U1 respondeu com um ID da tabela do núcleo
    kNoCart = 1,       ///< nenhum dos dois chips respondeu: slot vazio (ou chip fora da tabela nos dois)
    kOddChips = 4,     ///< só o U2 respondeu: o `readROM` lê 2 MB do U1 assim mesmo (o ramo paralelo do núcleo) e depois o U2
  };

  /// Bytes que o `readROM` lê de um chip pelo código do `deviceID` (1 = MX25L4005 em modo serial, 512 KB; 2, 4 e 8 = MB em modo paralelo).
  /// Código 0 (chip sem ID da tabela): o U1 cai no ramo paralelo e lê 2 MB; o U2 não é lido.
  inline uint32_t chipBytes(uint8_t code, bool u1)
  {
    switch (code)
    {
      case 1: return 0x80000UL;
      case 2: return 0x200000UL;
      case 4: return 0x400000UL;
      case 8: return 0x800000UL;
      default: return u1 ? 0x200000UL : 0;   // 0 (o núcleo só devolve 0, 1, 2, 4 ou 8)
    }
  }

  /// Tamanho do arquivo do `readROM`: U1 e depois U2.
  inline uint32_t fileBytes(uint8_t f1, uint8_t f2) { return chipBytes(f1, true) + chipBytes(f2, false); }

  /// Status do DETECT pelos dois códigos.
  inline uint8_t classify(uint8_t f1, uint8_t f2)
  {
    if (f1) return kOk;
    return f2 ? kOddChips : kNoCart;
  }
} }  // namespace oscr::ljpro
