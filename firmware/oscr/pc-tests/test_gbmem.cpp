// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/GbMemCore.h (NPower GB Memory Module, F-20, D250): mapper, tamanhos, classificação do DETECT e o nome.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/GbMemCore.h"

using namespace oscr::gbmem;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(validMapper(0) && validMapper(1) && !validMapper(2) && !validMapper(255));
  CHECK(kRomBytes == 1048576UL && bytesFor(kRom) == 1048576UL && bytesFor(kMap) == 128 && bytesFor(2) == 0);
  CHECK(classify(true, 0xC289) == kOk && classify(true, 0xFFFF) == kBadId && classify(true, 0x0000) == kBadId);
  CHECK(classify(false, 0xC289) == kNoCart && classify(false, 0) == kNoCart);
  char b[16];
  name(0xC289, b); CHECK(strcmp(b, "GBMEM C289") == 0);
  name(0x00AF, b); CHECK(strcmp(b, "GBMEM 00AF") == 0);
  name(0xFFFF, b); CHECK(strcmp(b, "GBMEM FFFF") == 0 && strlen(b) == 10);
  printf("%d verificacoes do GB Memory, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
