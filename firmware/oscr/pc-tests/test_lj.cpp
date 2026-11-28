// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/LjCore.h (Bandai Little Jammer, F-20, D263): tamanhos do núcleo, tamanho do arquivo e classificação do slot.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/LjCore.h"

using namespace oscr::lj;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(sizeKb(0) == 1024 && sizeKb(1) == 2048 && sizeKb(2) == 4096 && sizeKb(3) == 0);
  CHECK(sizeIndex(1024) == 0 && sizeIndex(2048) == 1 && sizeIndex(4096) == 2);
  CHECK(sizeIndex(0) == kBadIndex && sizeIndex(512) == kBadIndex && sizeIndex(3072) == kBadIndex && sizeIndex(8192) == kBadIndex);
  CHECK(fileBytes(1024) == 0x100000UL && fileBytes(2048) == 0x200000UL && fileBytes(4096) == 0x400000UL);
  CHECK(fileBytes(0) == 0 && fileBytes(1000) == 0);
  CHECK(kBase == 0);

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[7] = 0x12; CHECK(classify(b, 32) == kOk);
  memset(b, 0xFF, 32); b[31] = 0xFE; CHECK(classify(b, 32) == kOk);
  memset(b, 0x55, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart && classify(b, 0) == kNoCart);
  printf("%d verificacoes do Little Jammer, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
