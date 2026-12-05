// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/LeapCore.h (Leapster, F-20, D278): partes do save, tamanho da ROM, sondagem e título.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/LeapCore.h"

using namespace oscr::leap;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(saveBytes(0) == 2048 && saveBytes(1) == 0x80000UL && saveBytes(2) == 0);
  CHECK(sizeIndex(4096) == 0 && sizeIndex(8192) == 1 && sizeIndex(16384) == 2 && sizeIndex(0) == 0xFF && sizeIndex(2048) == 0xFF);
  CHECK(romBytes(0) == 0x400000UL && romBytes(1) == 0x800000UL && romBytes(2) == 0x1000000UL && romBytes(3) == 0);
  uint16_t ff[8], data[8];
  for (int i = 0; i < 8; i++) { ff[i] = 0xFFFF; data[i] = uint16_t(i * 0x1111); }
  CHECK(classify(0x4C45, 0xFFFF, ff, 8) == kOk && classify(0x0000, 0x4C45, ff, 8) == kOk);
  CHECK(classify(0xFFFF, 0xFFFF, ff, 8) == kNoCart && classify(0x0000, 0x1111, data, 8) == kOddHeader);
  CHECK(classify(0x454C, 0xFFFF, ff, 8) == kNoCart);           // bytes trocados não contam: o núcleo compara 'L' no byte alto
  char t[20];
  const char raw[] = {'M', 'r', '.', ' ', 'P', 'e', 'n', 'c', 'i', 'l', ' ', ' ', 0, 'x'};
  title(raw, sizeof raw, t, sizeof t);
  CHECK(strcmp(t, "Mr. Pencil") == 0);
  const char longt[] = "Thomas and Friends Calling All Engines";
  title(longt, sizeof longt - 1, t, sizeof t);
  CHECK(strcmp(t, "Thomas and Friends") == 0);                 // corta em 19 caracteres e tira o espaço do fim
  const char junk[] = {'\xFF', 'A'};
  title(junk, sizeof junk, t, sizeof t);
  CHECK(t[0] == 0);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
