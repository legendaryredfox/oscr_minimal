// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/TiCore.h (TI-99/4A, F-20, D273): partes (CROM e GROM 3 a 7), tamanhos como o `readCROM` e o `readGROM` do OSCR os leem, sondagem.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/TiCore.h"

using namespace oscr::ti99;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(isCrom(0) && isCrom(2) && !isCrom(3));
  CHECK(isGrom(3) && isGrom(7) && !isGrom(2) && !isGrom(8));
  CHECK(cromIndex(0, 4) == 1 && cromIndex(0, 8) == 2 && cromIndex(0, 12) == 3 && cromIndex(0, 16) == 4);
  CHECK(cromIndex(0, 0) == kBadIndex && cromIndex(0, 6) == kBadIndex && cromIndex(0, 32) == kBadIndex);
  CHECK(cromIndex(1, 0) == 4 && cromIndex(1, 16) == 4 && cromIndex(2, 16) == 4 && cromIndex(1, 8) == kBadIndex);
  CHECK(cromIndex(3, 16) == kBadIndex);
  CHECK(partBytes(0, 4) == 4096 && partBytes(0, 12) == 12288 && partBytes(1, 0) == 16384 && partBytes(2, 16) == 16384);   // MBX: 3K + 1K (RAM) + 3 x 4K
  CHECK(partBytes(3, 0) == 6144 && partBytes(7, 99) == 6144);
  CHECK(partBytes(0, 6) == 0 && partBytes(8, 0) == 0);
  uint8_t ff[8], zero[8], hdr[8], data[8];
  memset(ff, 0xFF, 8); memset(zero, 0, 8); memset(hdr, 0x11, 8); hdr[0] = 0xAA;
  for (uint8_t i = 0; i < 8; i++) data[i] = uint8_t(i * 7 + 1);
  CHECK(classify(ff, ff, 8) == kNoCart && classify(zero, ff, 8) == kNoCart);
  CHECK(classify(hdr, ff, 8) == kOk && classify(ff, hdr, 8) == kOk);          // CROM só ou GROM só (cartucho só de GROM: os pinos de cima não existem)
  CHECK(classify(data, ff, 8) == kOddHeader);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
