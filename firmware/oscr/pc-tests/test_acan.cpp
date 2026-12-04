// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/AcanCore.h (Super A'can, F-20, D276): partes do save, tamanho da ROM e a sondagem.
#include <stdio.h>
#include "../include/dumper/AcanCore.h"

using namespace oscr::acan;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(saveBytes(0) == 32768 && saveBytes(1) == 256 && saveBytes(2) == 0);
  CHECK(romKbValid(0) && romKbValid(512) && romKbValid(8192) && !romKbValid(256) && !romKbValid(8704));
  CHECK(romFor(0, 0x200000UL) == 0x200000UL && romFor(1024, 0) == 0x100000UL && romFor(300, 0x200000UL) == 0);
  CHECK(writeSizeOk(0x80000UL) && writeSizeOk(0x800000UL) && !writeSizeOk(0) && !writeSizeOk(0x40000UL) && !writeSizeOk(0x880000UL));
  uint16_t ff[8], data[8];
  for (int i = 0; i < 8; i++) { ff[i] = 0xFFFF; data[i] = uint16_t(i * 0x1111); }
  CHECK(classify(0x100000UL, ff, 8) == kOk && classify(0, ff, 8) == kNoCart && classify(0, data, 8) == kOddHeader);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
