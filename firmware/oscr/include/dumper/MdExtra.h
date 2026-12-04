// SPDX-License-Identifier: GPL-3.0-or-later
// Mega Drive: RAM de backup do Sega CD e mapeador Realtec (F-16, D179). A detecção é do OSCR (`getCartInfo` põe `bramSize` e `realtec`);
// aqui só o que o protocolo mostra ao PC. Os mesmos valores estão em docs/referencia/protocolo.md e nos simuladores.
#pragma once
#include <stdint.h>

namespace OSCR::Dumper::MdExtra
{
  /// `save_type` do DETECT do Mega Drive para o cartucho de RAM de backup do Sega CD (1 a 3 = SRAM, 4 = EEPROM serial; o OSCR não usa o 5).
  constexpr uint8_t kSaveBram = 5;
  /// Nome que o DETECT devolve para esse cartucho (o OSCR não tem cabeçalho de jogo nele).
  constexpr char kBramName[] = "Sega CD RAM";
  /// A RAM de backup de 128 KB (cartucho oficial) ou 512 KB (Ultra CD); o OSCR deduz o tamanho do byte baixo do primeiro word.
  inline bool bramSizeValid(uint32_t bytes) { return bytes == 0x20000UL || bytes == 0x80000UL; }

  /**
   * Marca "SEGA" do cabeçalho (H-11): `w` = as três palavras lidas em $100, $102 e $104 (byte alto = endereço par, como o `readWord` do OSCR).
   * Vale "SEGA" em $100 (o padrão, "SEGA MEGA DRIVE" ou "SEGA GENESIS") ou em $101 (" SEGA ...", que o TMSS do console também aceita).
   * Sem a marca o DETECT responde status 4 em vez de 0: cartucho pirata de Mega Drive sem cabeçalho padrão, ou outro cartucho no barramento
   * compartilhado (um SNES no slot dele dava "Mega Drive detectado"). O `DUMP_ROM` não olha a marca.
   */
  inline bool hasSegaMark(const uint16_t w[3])
  {
    uint8_t b[6];
    for (uint8_t i = 0; i < 3; i++) { b[2 * i] = uint8_t(w[i] >> 8); b[2 * i + 1] = uint8_t(w[i]); }
    for (uint8_t o = 0; o < 2; o++)
      if (b[o] == 'S' && b[o + 1] == 'E' && b[o + 2] == 'G' && b[o + 3] == 'A') return true;
    return false;
  }
}
