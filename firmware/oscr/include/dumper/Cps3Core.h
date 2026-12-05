// SPDX-License-Identifier: GPL-3.0-or-later
// Capcom CPS3 (F-20, D280): adaptador da comunidade (herzmx/CPS3-OSCR-Adapter) ligado ao slot Mega Drive, 5 V. Núcleo CPS3.cpp do OSCR, que usa
// as rotinas de Flash.cpp. Três partes, os itens do menu inicial do OSCR: a BIOS do cartucho (flash de 8 bits: Fujitsu MBM29F400TC/BC, AMD
// AM29F400, e as de 1 MB que o menu também aceita), o SIMM de 32/128 Mbit (2x8 bits em 4 bancos, chips MBM29F016A, ID 0x04AD) e o SIMM de 64 Mbit
// (4x8 bits). Os itens "32/128 MBytes SIMM" e "64 MBytes SIMM" do menu não identificam o chip nem acertam o tamanho (liam 0 bytes) e ficam de fora.
// O banco de chips do OSCR fica no cartão SD, que não existe aqui: o tamanho e o tipo vêm das tabelas abaixo, as do legado (FLASH.ino e
// FLASH_CPS3.ino). Código puro: testado no PC em pc-tests/test_cps3.cpp.
#pragma once
#include <stdint.h>

namespace oscr { namespace cps3
{
  enum : uint8_t { kCart = 0, kSimm128 = 1, kSimm64 = 2 };            ///< campo `mapper` (a parte)

  enum : uint8_t
  {
    kOk = 0,           ///< chip conhecido: ler, apagar e gravar
    kNoChip = 1,       ///< ID fora da tabela (sem cartucho, sem SIMM ou chip que o OSCR não grava)
    kBadSimm = 4,      ///< SIMM Fujitsu com chips que não respondem igual: o OSCR lê, mas não grava
  };

  constexpr uint16_t kSimmId = 0x04AD;                                ///< MBM29F016A, o único chip de SIMM que o menu grava

  inline bool validPart(uint16_t part) { return part <= kSimm64; }

  /// Bytes da flash do cartucho pelo ID (a lista do `flashromCPS_Cartridge` do OSCR, tamanhos do `id_Flash8` do legado); 0 = fora da lista.
  inline uint32_t cartBytes(uint16_t id)
  {
    if (id == 0x0458 || id == 0x0158) return 0x100000UL;               // MBM29F800BA, AM29F800BB
    if (id == 0x01AB || id == 0x0422 || id == 0x0423) return 0x80000UL; // AM29F400AB, MBM29F400BC, MBM29F400TC
    return 0;
  }

  /// SIMM de 32/128 Mbit pelos 8 IDs do `id_SIMM2x8` (dois chips por banco, bancos 0 a 3), como o OSCR conta: o banco 3 decide o ID; cada chip
  /// dos bancos 0 a 2 igual a ele soma um. `bytes` = 2 MB por chip igual; `writable` = só o banco 3 (32 Mbit) ou os 8 chips (128 Mbit).
  inline uint8_t simm128(const uint16_t ids[8], uint32_t & bytes, bool & writable)
  {
    bytes = 0; writable = false;
    if (ids[6] != ids[7] || ids[7] != kSimmId) return kNoChip;
    uint8_t ok = 2;
    for (uint8_t i = 0; i < 6; i++) if (ids[i] == ids[7]) ok++;
    bytes = 0x200000UL * ok;
    writable = ok == 2 || ok == 8;
    return writable ? kOk : kBadSimm;
  }

  /// SIMM de 64 Mbit pelos IDs dos dois lados (`flashids[4..7]` do `id_SIMM4x8`): o ID é o do último chip; 8 MB; gravável com os quatro iguais.
  inline uint8_t simm64(const uint16_t ids[8], uint32_t & bytes, bool & writable)
  {
    bytes = 0; writable = false;
    if (ids[7] != kSimmId) return kNoChip;
    uint8_t ok = 0;
    for (uint8_t i = 4; i < 8; i++) if (ids[i] == ids[7]) ok++;
    bytes = 0x800000UL;
    writable = ok == 4;
    return writable ? kOk : kBadSimm;
  }

  /// Tamanho de gravação aceito: múltiplo de 512 bytes (o "arquivo" é lido em blocos de 512) e até o tamanho do chip.
  inline bool writeSizeOk(uint32_t size, uint32_t chipBytes) { return size > 0 && size % 512UL == 0 && size <= chipBytes; }
}}
