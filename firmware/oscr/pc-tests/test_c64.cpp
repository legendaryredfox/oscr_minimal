// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/C64Core.h (Commodore 64, F-20, D257): tabela do núcleo, mappers e tamanhos, arquivo, Ultimax e classificação.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/C64Core.h"

using namespace oscr::c64;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(romKb(0) == 4 && romKb(2) == 12 && romKb(4) == 20 && romKb(9) == 512 && romKb(10) == 0);

  // Normal / Ultimax
  CHECK(sizeIndex(0, 4) == 0 && sizeIndex(0, 8) == 1 && sizeIndex(0, 16) == 3);
  CHECK(sizeIndex(0, 12) == kBadIndex && sizeIndex(0, 0) == kBadIndex && sizeIndex(0, 32) == kBadIndex);
  // Ocean e Magic Desk
  CHECK(sizeIndex(5, 32) == 5 && sizeIndex(5, 64) == 6 && sizeIndex(5, 128) == 7 && sizeIndex(5, 256) == 8 && sizeIndex(5, 512) == 9);
  CHECK(sizeIndex(5, 16) == kBadIndex && sizeIndex(5, 0) == kBadIndex);
  CHECK(sizeIndex(19, 32) == 5 && sizeIndex(19, 128) == 7 && sizeIndex(19, 256) == kBadIndex && sizeIndex(19, 16) == kBadIndex);
  // tamanho fixo: o do mapper ou 0
  CHECK(sizeIndex(1, 32) == 5 && sizeIndex(1, 0) == 5 && sizeIndex(1, 16) == kBadIndex);
  CHECK(sizeIndex(6, 8) == 1 && sizeIndex(10, 0) == 1 && sizeIndex(12, 8) == 1);
  CHECK(sizeIndex(15, 512) == 9 && sizeIndex(18, 20) == 4 && sizeIndex(18, 16) == kBadIndex);
  CHECK(sizeIndex(22, 8) == kBadIndex && sizeIndex(0xFFFF, 8) == kBadIndex);
  for (uint8_t m = 0; m < kMapperCount; m++)
    if (m != kNormal && m != kOcean && m != kMagicDesk) CHECK(fixedKb(m) != 0 && indexOfKb(fixedKb(m)) != kBadIndex);
  CHECK(fixedKb(0) == 0 && fixedKb(5) == 0 && fixedKb(19) == 0 && fixedKb(22) == 0);

  // arquivo
  CHECK(fileBytes(0, 8, false) == 8192UL && fileBytes(0, 16, false) == 16384UL && fileBytes(0, 4, false) == 4096UL);
  CHECK(fileBytes(0, 4, true) == 8192UL && fileBytes(0, 8, true) == 8192UL && fileBytes(0, 16, true) == 16384UL);
  CHECK(fileBytes(5, 256, false) == 262144UL && fileBytes(15, 0, false) == 524288UL && fileBytes(18, 0, true) == 20480UL);
  CHECK(fileBytes(0, 12, false) == 0 && fileBytes(1, 16, false) == 0);

  CHECK(isUltimax(2) && !isUltimax(0) && !isUltimax(1) && !isUltimax(3) && isUltimax(0xFE));

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[9] = 0x12; CHECK(classify(b, 32) == kOk);
  memset(b, 0x55, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);

  memset(b, 0, 32); b[4] = 0xC3; b[5] = 0xC2; b[6] = 0xCD; b[7] = 0x38; b[8] = 0x30;
  CHECK(cbm80(b, 32) && !cbm80(b, 8));
  b[6] = 0x4D; CHECK(!cbm80(b, 32));    // "CBm80" não vale
  printf("%d verificacoes do C64, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
