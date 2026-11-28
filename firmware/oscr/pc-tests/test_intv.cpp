// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/IntvCore.h (Mattel Intellivision, F-20, D265): tamanhos que o readROM do núcleo lê por mapper, pares válidos e classificação.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/IntvCore.h"

using namespace oscr::intv;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(sizeKb(0) == 8 && sizeKb(5) == 48 && sizeKb(6) == 0 && sizeIndex(24) == 3 && sizeIndex(44) == kBadIndex);
  // mapper 0 (Mattel): 8 a 32 KB; 48 não (o readROM para em 32)
  CHECK(pickIndex(0, 8) == 0 && pickIndex(0, 12) == 1 && pickIndex(0, 16) == 2 && pickIndex(0, 24) == 3 && pickIndex(0, 32) == 4);
  CHECK(pickIndex(0, 48) == kBadIndex && pickIndex(0, 2) == kBadIndex);
  // mappers 1 e 2: 16, 24, 32 e 48 (WSML Baseball 48 KB com a troca de banco do ECS no mapper 1)
  CHECK(pickIndex(1, 16) == 2 && pickIndex(1, 48) == 5 && pickIndex(1, 8) == kBadIndex && pickIndex(2, 32) == 4 && pickIndex(2, 12) == kBadIndex);
  CHECK(pickIndex(3, 48) == 5 && pickIndex(3, 32) == kBadIndex);                      // Tower of Doom
  CHECK(pickIndex(4, 16) == 2 && pickIndex(6, 16) == 2 && pickIndex(7, 16) == 2 && pickIndex(8, 16) == 2);
  CHECK(pickIndex(5, 24) == 3 && pickIndex(5, 32) == 4 && pickIndex(5, 16) == kBadIndex);
  CHECK(pickIndex(9, 32) == 4 && pickIndex(9, 44) == kBadIndex);                      // Triple Challenge: a base diz 44 KB, o readROM lê 32
  CHECK(pickIndex(10, 16) == kBadIndex && readKb(10, 0) == 0);
  CHECK(fileBytes(0, 32) == 32768UL && fileBytes(3, 48) == 49152UL && fileBytes(0, 48) == 0);
  CHECK(probeBase(0) == 0x5000 && probeBase(7) == 0x4800 && probeBase(6) == 0x6000 && probeBase(4) == 0x6000);

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[3] = 0x02; CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);
  printf("%d verificacoes do Intellivision, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
