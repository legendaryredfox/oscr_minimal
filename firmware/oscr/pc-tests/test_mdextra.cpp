// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/MdExtra.h (RAM de backup do Sega CD, F-16). O tamanho vem do OSCR: byte baixo 4 = 2^4 * 8 KB = 128 KB; 6 = 512 KB.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/MdExtra.h"

using namespace OSCR::Dumper::MdExtra;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(bramSizeValid(0x20000UL) && bramSizeValid(0x80000UL));
  CHECK(!bramSizeValid(0) && !bramSizeValid(0x10000UL) && !bramSizeValid(0x40000UL));
  CHECK((1UL << 4) * 0x2000UL == 0x20000UL && (1UL << 6) * 0x2000UL == 0x80000UL);   // a conta do getCartInfo
  CHECK(kSaveBram == 5);
  CHECK(strlen(kBramName) < 32);                                                      // cabe no nome do DETECT
  // Marca "SEGA" (H-11)
  { const uint16_t w[3] = { 0x5345, 0x4741, 0x204D }; CHECK(hasSegaMark(w)); }        // "SEGA M" em $100
  { const uint16_t w[3] = { 0x2053, 0x4547, 0x4120 }; CHECK(hasSegaMark(w)); }        // " SEGA " ($101)
  { const uint16_t w[3] = { 0x2020, 0x5345, 0x4741 }; CHECK(!hasSegaMark(w)); }       // "SEGA" em $102: o TMSS não aceita
  { const uint16_t w[3] = { 0xFFFF, 0xFFFF, 0xFFFF }; CHECK(!hasSegaMark(w)); }       // flash apagada
  { const uint16_t w[3] = { 0x7365, 0x6761, 0x2020 }; CHECK(!hasSegaMark(w)); }       // minúsculas
  { const uint16_t w[3] = { 0x4449, 0x4444, 0x5953 }; CHECK(!hasSegaMark(w)); }       // dados de um SNES (DKC2) no barramento
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
