// SPDX-License-Identifier: GPL-3.0-or-later
// NPower GB Memory Module (F-20, D250): o menu "GB Memory Module" do OSCR (`GameBoyMem::menu`) pela serial. O cartucho vai no slot GBA com o adaptador GB, como o GB.
// A costura de Dumper.cpp chama o `readFlashID`, o `readROM` e o `readMapping` do OSCR e, no `ERASE`, o apagamento com conferência do branco que já serve ao
// `rom-write --chip gb-memory` (GbFlash.cpp, D189: o `eraseFlash` e o `blankcheckFlash` do OSCR com esperas limitadas). Aqui ficam as regras puras.
// Código puro: testado no PC em pc-tests/test_gbmem.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace gbmem
{
  enum : uint8_t
  {
    kOk = 0,           ///< o módulo respondeu e o ID da flash é o Macronix C289
    kNoCart = 1,       ///< o registrador do módulo não respondeu (`cartOn` do OSCR desistiu): slot vazio ou outro cartucho
    kBadId = 4,        ///< o módulo respondeu, mas o ID da flash não é o esperado
  };

  enum : uint16_t { kRom = 0, kMap = 1 };        ///< `mapper`: 0 = ROM de 1 MB ("Read Flash"), 1 = mapeamento escondido ("Read mapping")
  constexpr uint16_t kFlashId = 0xC289;
  constexpr uint32_t kRomBytes = 32768UL + 62UL * 16384UL;   ///< o `readROM` do OSCR: banco 1 inteiro (32 KB) e os bancos 2 a 63 (1 MB)
  constexpr uint32_t kMapBytes = 128;

  inline bool validMapper(uint16_t m) { return m == kRom || m == kMap; }

  /// Bytes que o `DUMP_ROM` entrega para o `mapper` (0 se inválido).
  inline uint32_t bytesFor(uint16_t m) { return m == kRom ? kRomBytes : (m == kMap ? kMapBytes : 0); }

  /// `ran` = o núcleo voltou sem `fatalError` (o módulo respondeu); `id` = o que o `readFlashID` leu.
  inline uint8_t classify(bool ran, uint16_t id) { return !ran ? kNoCart : (id == kFlashId ? kOk : kBadId); }

  /// Nome do `DETECT`: "GBMEM " e o ID em hexa (4 dígitos maiúsculos). `out` precisa de 11 bytes.
  inline void name(uint16_t id, char * out)
  {
    const char * p = "GBMEM ";
    uint8_t i = 0;
    for (; p[i]; i++) out[i] = p[i];
    for (int8_t s = 12; s >= 0; s -= 4) { uint8_t n = (id >> s) & 0xF; out[i++] = char(n < 10 ? '0' + n : 'A' + n - 10); }
    out[i] = 0;
  }
} }  // namespace oscr::gbmem
