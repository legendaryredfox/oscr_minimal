// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/WsCore.h (WonderSwan, F-20, D268): tamanhos do cabeçalho, bytes do save e tamanho forçado.
#include <stdio.h>
#include "../include/dumper/WsCore.h"

using namespace oscr::ws;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(headerRomBytes(0x01) == 262144UL && headerRomBytes(0x02) == 524288UL && headerRomBytes(0x03) == 1048576UL);
  CHECK(headerRomBytes(0x04) == 2097152UL && headerRomBytes(0x06) == 4194304UL && headerRomBytes(0x08) == 8388608UL && headerRomBytes(0x09) == 16777216UL);
  CHECK(headerRomBytes(0x00) == 0 && headerRomBytes(0x05) == 0 && headerRomBytes(0x07) == 0 && headerRomBytes(0x0A) == 0);

  CHECK(saveBytes(kSaveSram, 64) == 8192UL && saveBytes(kSaveSram, 256) == 32768UL && saveBytes(kSaveSram, 4096) == 524288UL);
  CHECK(saveBytes(kSaveEeprom, 1) == 128UL && saveBytes(kSaveEeprom, 8) == 1024UL && saveBytes(kSaveEeprom, 16) == 2048UL);
  CHECK(saveBytes(kSaveNone, 64) == 0 && saveBytes(kSaveUnknown, 64) == 0);

  CHECK(romKbValid(0) && romKbValid(64) && romKbValid(256) && romKbValid(3072) && romKbValid(16384));
  CHECK(!romKbValid(32) && !romKbValid(100) && !romKbValid(16448) && !romKbValid(32768));
  CHECK(romBytes(0, 1048576UL) == 1048576UL && romBytes(512, 1048576UL) == 524288UL && romBytes(0, 0) == 0 && romBytes(100, 0) == 0);
  CHECK((16384UL * 1024UL) >> 16 == 256);       // o laço do núcleo começa no banco 256 - n: o maior tamanho começa no banco 0
  CHECK(witchSizeOk(128) && witchSizeOk(65520UL) && witchSizeOk(40962UL));
  CHECK(!witchSizeOk(0) && !witchSizeOk(126) && !witchSizeOk(129) && !witchSizeOk(65522UL) && !witchSizeOk(65536UL));
  printf("%d verificacoes do WonderSwan, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
