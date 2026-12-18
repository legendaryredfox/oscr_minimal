// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/PceCore.h (PC Engine / TurboGrafx-16, F-20, D267): modo, tamanho forçado, banco do Tennokoe Bank, tamanhos detectados e classificação.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/PceCore.h"

using namespace oscr::pce;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(modeValid(0) && modeValid(1) && !modeValid(2));
  CHECK(romKbValid(0) && romKbValid(1024) && !romKbValid(512) && !romKbValid(2560));
  CHECK(bankValid(0, 0) && bankValid(3, 2) && !bankValid(4, 0) && !bankValid(0, 8));
  CHECK(detectedKbValid(16) && detectedKbValid(384) && detectedKbValid(2560) && !detectedKbValid(0) && !detectedKbValid(64));
  CHECK(romBytes(0, 384) == 393216UL && romBytes(0, 2560) == 2621440UL && romBytes(1024, 16) == 1048576UL);
  CHECK(romBytes(0, 0) == 0 && romBytes(0, 100) == 0);
  CHECK(kBankBytes == 2048UL && kBankCount == 4);
  CHECK(writeSizeOk(8192) && writeSizeOk(393216UL) && writeSizeOk(1048576UL));
  CHECK(!writeSizeOk(0) && !writeSizeOk(512) && !writeSizeOk(262656UL) && !writeSizeOk(1056768UL));      // 262656 = 256 KB com o cabeçalho de 512 bytes

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[7] = 0x4E; CHECK(classify(b, 32) == kOk);
  memset(b, 0x5A, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);
  printf("%d verificacoes do PC Engine, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
