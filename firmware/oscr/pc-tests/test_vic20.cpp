// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/Vic20Core.h (Commodore VIC-20, F-20, D256): tabelas do núcleo, combinações de mapa e tamanho, arquivo, bloco da sondagem e classificação.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/Vic20Core.h"

using namespace oscr::vic20;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(mapCode(0) == 0x20 && mapCode(5) == 0x6A && mapCode(7) == 0xA0 && mapCode(8) == 0xB0 && mapCode(9) == 0);
  CHECK(sizeCode(0) == 0x20 && sizeCode(2) == 0x80 && sizeCode(6) == 0x88 && sizeCode(7) == 0);

  // um bloco só
  CHECK(sizeIndex(7, 8, 0) == 2 && sizeIndex(7, 4, 0) == 1 && sizeIndex(7, 2, 0) == 0);      // $A000: 2, 4 ou 8 KB
  CHECK(sizeIndex(8, 2, 0) == 0 && sizeIndex(8, 4, 0) == 1 && sizeIndex(8, 8, 0) == kBadIndex);   // $B000: 2 ou 4
  CHECK(sizeIndex(0, 4, 0) == 1 && sizeIndex(0, 8, 0) == 2 && sizeIndex(0, 2, 0) == kBadIndex);   // $2000: 4 ou 8
  CHECK(sizeIndex(6, 4, 0) == 1 && sizeIndex(6, 8, 0) == kBadIndex);                              // $7000: só 4
  CHECK(sizeIndex(7, 8, 4) == kBadIndex);                                                        // mapa de um bloco não aceita o segundo
  // dois blocos
  CHECK(sizeIndex(5, 8, 8) == 6 && sizeIndex(5, 4, 4) == 3 && sizeIndex(5, 4, 8) == 4 && sizeIndex(5, 8, 4) == 5);   // $6000/$A000 (16 KB padrão)
  CHECK(sizeIndex(3, 8, 8) == 6 && sizeIndex(1, 4, 4) == 3);
  CHECK(sizeIndex(5, 8, 0) == kBadIndex && sizeIndex(5, 8, 2) == kBadIndex && sizeIndex(2, 2, 4) == kBadIndex);
  CHECK(sizeIndex(9, 8, 0) == kBadIndex && sizeIndex(0xFFFF, 8, 8) == kBadIndex);

  CHECK(fileBytes(7, 8, 0) == 8192UL && fileBytes(5, 8, 8) == 16384UL && fileBytes(8, 2, 0) == 2048UL && fileBytes(5, 4, 8) == 12288UL);
  CHECK(fileBytes(8, 8, 0) == 0);

  CHECK(blockBit(0x2) == 3 && blockBit(0x4) == 4 && blockBit(0x6) == 5 && blockBit(0x7) == 5 && blockBit(0xA) == 6 && blockBit(0xB) == 6 && blockBit(0x0) == 0xFF);
  CHECK(probeBase(0) == 0x2000 && probeBase(3) == 0x4000 && probeBase(5) == 0x6000 && probeBase(6) == 0x7000 && probeBase(7) == 0xA000 && probeBase(8) == 0xB000 && probeBase(9) == 0);

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[9] = 0x12; CHECK(classify(b, 32) == kOk);
  memset(b, 0x55, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);

  memset(b, 0, 32); b[4] = 0x41; b[5] = 0x30; b[6] = 0xC3; b[7] = 0xC2; b[8] = 0xCD;
  CHECK(autostart(b, 32) && !autostart(b, 8));
  b[8] = 0x4D; CHECK(!autostart(b, 32));    // "A0CBm" em ASCII não vale
  printf("%d verificacoes do VIC-20, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
