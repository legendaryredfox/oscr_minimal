// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/PcwCore.h (Pocket Challenge W, F-20, D269): tamanhos do núcleo, save e classificação do slot.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/PcwCore.h"

using namespace oscr::pcw;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(romBytesValid(0x100000UL) && romBytesValid(0x200000UL) && romBytesValid(0x400000UL));
  CHECK(!romBytesValid(0) && !romBytesValid(0x80000UL) && !romBytesValid(0x800000UL));
  CHECK(kSramBytes == 32768UL);

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0xFF, 32); b[3] = 0x12; CHECK(classify(b, 32) == kOk);
  memset(b, 0x5A, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);
  printf("%d verificacoes do Pocket Challenge W, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
