// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/Cps3Core.h (Capcom CPS3, F-20, D280): partes, tabela de chips do cartucho, contagem dos chips dos SIMMs e tamanho gravável.
#include <stdio.h>
#include "../include/dumper/Cps3Core.h"

using namespace oscr::cps3;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(validPart(0) && validPart(1) && validPart(2) && !validPart(3) && !validPart(0x100));
  CHECK(cartBytes(0x0423) == 0x80000UL && cartBytes(0x0422) == 0x80000UL && cartBytes(0x01AB) == 0x80000UL);
  CHECK(cartBytes(0x0458) == 0x100000UL && cartBytes(0x0158) == 0x100000UL);
  CHECK(cartBytes(0x0000) == 0 && cartBytes(0xFFFF) == 0 && cartBytes(0x04AD) == 0);

  uint32_t b; bool w;
  uint16_t all[8], one[8], bad[8], none[8], top[8];
  for (int i = 0; i < 8; i++) { all[i] = kSimmId; one[i] = i >= 6 ? kSimmId : 0xFFFF; bad[i] = i == 3 ? 0x1234 : kSimmId; none[i] = 0xFFFF; top[i] = kSimmId; }
  CHECK(simm128(all, b, w) == kOk && b == 0x1000000UL && w);              // 128 Mbit: os 8 chips
  CHECK(simm128(one, b, w) == kOk && b == 0x400000UL && w);               // 32 Mbit: só o banco 3
  CHECK(simm128(bad, b, w) == kBadSimm && b == 0xE00000UL && !w);         // um chip diferente: lê 7 x 2 MB, não grava
  CHECK(simm128(none, b, w) == kNoChip && b == 0 && !w);
  top[6] = 0x1111;
  CHECK(simm128(top, b, w) == kNoChip);                                   // o banco 3 com os dois chips diferentes: o OSCR não acha o ID
  CHECK(simm64(all, b, w) == kOk && b == 0x800000UL && w);
  bad[5] = 0x0000;
  CHECK(simm64(bad, b, w) == kBadSimm && b == 0x800000UL && !w);
  CHECK(simm64(none, b, w) == kNoChip && b == 0);

  CHECK(writeSizeOk(0x80000UL, 0x80000UL) && writeSizeOk(512, 0x80000UL));
  CHECK(!writeSizeOk(0, 0x80000UL) && !writeSizeOk(0x80001UL, 0x100000UL) && !writeSizeOk(0x80200UL, 0x80000UL) && !writeSizeOk(1000, 0x80000UL));
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
