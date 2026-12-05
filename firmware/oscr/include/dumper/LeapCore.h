// SPDX-License-Identifier: GPL-3.0-or-later
// LeapFrog Leapster (F-20, D278): 3,3 V (LDO no adaptador), conector de 60 pinos a 1,27 mm; pinagem no cabeçalho de src/cores/Leapster.cpp do OSCR.
// O núcleo não acha o tamanho da ROM (o "Set Size" do menu escolhe 4, 8 ou 16 MB); o `cartOn` procura o marcador "LEAP" em $0 ou na palavra $A2
// e lê o título pela tabela do cabeçalho. O save é a EEPROM I²C (24LC02 ou 24LC16; o `readEEP` lê sempre 2048 bytes) ou, só no "Mr. Pencil's
// Learn to Draw & Write", a flash 39VF040 de 512 KB (ID 0xBFD7). Aqui só as regras em volta. Código puro: testado no PC em pc-tests/test_leap.cpp.
#pragma once
#include <stdint.h>
#include <stddef.h>

namespace oscr { namespace leap
{
  enum : uint8_t
  {
    kOk = 0,           ///< marcador "LEAP" na palavra 0 ou na $A2 (o `checkStart` do núcleo)
    kNoCart = 1,       ///< sem marcador e a amostra lê um valor só: barramento solto
    kOddHeader = 4,    ///< sem marcador, mas com dados: a leitura segue com o tamanho do PC
  };

  constexpr uint16_t kMarker = 0x4C45;            ///< 'L' 'E': o núcleo só compara a primeira palavra de "LEAP"
  constexpr uint32_t kEepromBytes = 2048;         ///< `readEEP`/`writeEEP`: 8 blocos de 256 (a 24LC02 se repete a cada 256)
  constexpr uint32_t kFlashBytes = 0x80000UL;     ///< `readFLASH`/`writeFLASH`: 39VF040, 512 KB
  constexpr uint16_t kFlashId = 0xBFD7;           ///< o menu do OSCR só lê e grava a flash com este ID
  constexpr uint8_t kSaveEeprom = 0, kSaveFlash = 1;   ///< campo `mapper` do save

  /// Bytes do save pela parte pedida (0 = parte que não existe).
  inline uint32_t saveBytes(uint16_t part) { return part == kSaveEeprom ? kEepromBytes : part == kSaveFlash ? kFlashBytes : 0; }

  /// `--prg` (KB) -> índice da tabela `LEAPSTER[] = {4, 8, 16}` (MB) do núcleo; 0xFF = fora da tabela (o tamanho é obrigatório).
  inline uint8_t sizeIndex(uint16_t kb) { return kb == 4096 ? 0 : kb == 8192 ? 1 : kb == 16384 ? 2 : 0xFF; }
  /// Bytes que o `readROM` lê com o índice `i`: palavras até 0x100000 << (i + 1), duas por endereço.
  inline uint32_t romBytes(uint8_t i) { return i > 2 ? 0 : (0x100000UL << (i + 1)) * 2UL; }

  /// `w0` e `wA2` = palavras 0 e $A2 (como o `read_rom_word` as monta: PC no byte alto); `w` = amostra de palavras a partir de 0.
  inline uint8_t classify(uint16_t w0, uint16_t wA2, const uint16_t * w, uint8_t n)
  {
    if (w0 == kMarker || wA2 == kMarker) return kOk;
    for (uint8_t i = 1; i < n; i++) if (w[i] != w[0]) return kOddHeader;
    return kNoCart;
  }

  /// Título do cabeçalho (`ROMTitle` do núcleo, 50 bytes sem terminador garantido): ASCII imprimível até o primeiro byte fora dele, sem espaços
  /// no fim; vazio se a tabela não foi achada (o núcleo não preenche).
  inline void title(const char * src, size_t srcLen, char * out, size_t outLen)
  {
    size_t n = 0;
    if (outLen == 0) return;
    for (size_t i = 0; i < srcLen && n + 1 < outLen; i++)
    {
      char c = src[i];
      if (c < 0x20 || c > 0x7E) break;
      out[n++] = c;
    }
    while (n > 0 && out[n - 1] == ' ') n--;
    out[n] = 0;
  }
}}
