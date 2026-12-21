// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/GbProbe.h (variante da flash do repro de Game Boy, D318).
#include <stdio.h>
#include <string.h>
#include "../include/dumper/GbProbe.h"

using namespace OSCR::Dumper::GbProbe;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(answered(0xFFFF, 0x01AD) && answered(0xC350, 0xBFB7));
  CHECK(!answered(0xC350, 0xC350) && !answered(0xC350, 0xFFFF) && !answered(0xC350, 0x0000));     // ROM de máscara; barramento vazio
  uint8_t a[256], b[256], ff[256];
  for (int i = 0; i < 256; i++) { a[i] = uint8_t(i * 7); b[i] = uint8_t(i * 5 + 1); }
  memset(ff, 0xFF, sizeof ff);
  CHECK(mbcOf(a, a, 256) == kMbc5);
  CHECK(mbcOf(a, b, 256) == kMbc3);
  CHECK(mbcOf(a, ff, 256) == kMbc3);
  CHECK(mbcOf(ff, ff, 256) == kMbcUnknown && mbcOf(ff, a, 256) == kMbcUnknown);
  CHECK(variant(false, false, kMbc3) == 1 && variant(false, false, kMbc5) == 2 && variant(false, false, kMbcUnknown) == 254);
  CHECK(variant(true, false, kMbc5) == 3 && variant(false, true, kMbc5) == 6 && variant(true, true, kMbc3) == 7);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
