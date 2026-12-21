// SPDX-License-Identifier: GPL-3.0-or-later
// Qual variante do WRITE_ROM do Game Boy serve ao cartucho repro (D318): decisão pura sobre o que a sondagem leu, testada em pc-tests/test_gbprobe.cpp.
// A sondagem (GbFlash::probe) só manda comandos de identificação e de reset; nunca apaga nem grava.
#pragma once
#include <stdint.h>

namespace OSCR::Dumper::GbProbe
{
  constexpr uint16_t kRequest = 0x8000;      ///< campo `mapper` do DETECT do Game Boy que pede a sondagem da flash
  /// Resultado (vai em `save_type` do DETECT_RESP): o número da variante de GbFlash.h, ou um destes dois.
  enum : uint8_t { kNone = 0, kMbc3 = 1, kMbc5 = 2, kMbc30Audio = 3, kNoMbc39 = 6, kMbc5Audio39 = 7, kCfi = 8, kMbcUnknown = 254 };

  /// O chip respondeu ao comando de ID: os dois bytes mudaram em relação à leitura normal e não são o barramento vazio.
  inline bool answered(uint16_t normal, uint16_t id) { return id != normal && id != 0x0000 && id != 0xFFFF; }

  /// MBC pelo banco 0 em $4000: o MBC5 mostra o banco 0 de novo; o MBC3 troca 0 por 1. Com a flash vazia não dá para saber.
  inline uint8_t mbcOf(uint8_t const * low, uint8_t const * high, uint16_t n)
  {
    bool same = true, uniform = true;
    for (uint16_t i = 0; i < n; i++)
    {
      if (low[i] != high[i]) same = false;
      if (low[i] != low[0]) uniform = false;
    }
    if (uniform) return kMbcUnknown;
    return same ? kMbc5 : kMbc3;
  }

  /// Variante pelo pino de WE (`audio`) e pelo conjunto de comandos (`set39`: 5555h/2AAAh) que o chip respondeu. `mbc`: o de `mbcOf`.
  inline uint8_t variant(bool audio, bool set39, uint8_t mbc)
  {
    if (audio) return set39 ? kMbc5Audio39 : kMbc30Audio;
    return set39 ? uint8_t(kNoMbc39) : mbc;
  }
}
