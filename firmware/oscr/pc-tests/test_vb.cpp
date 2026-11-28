// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/VbCore.h (Nintendo Virtual Boy, F-20, D264): tamanhos do menu, bytes de ROM e de save, janela de leitura e classificação do slot.
#include <stdio.h>
#include <string.h>
#include "../include/dumper/VbCore.h"

using namespace oscr::vb;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(sizeKb(0) == 64 && sizeKb(1) == 512 && sizeKb(2) == 1024 && sizeKb(3) == 2048 && sizeKb(4) == 4096 && sizeKb(5) == 0);
  CHECK(romKbValid(64) && romKbValid(4096) && !romKbValid(0) && !romKbValid(128) && !romKbValid(8));
  CHECK(romBytes(0, 0x100000UL) == 0x100000UL && romBytes(0, 0) == 0);                 // sem --prg: o que o cabeçalho deu
  CHECK(romBytes(2048, 0x100000UL) == 0x200000UL && romBytes(64, 0) == 0x10000UL);     // o PC manda
  CHECK(romBytes(128, 0x100000UL) == 0 && romBytes(8, 0) == 0);                        // tamanho que o menu não tem
  CHECK(ramKbValid(0) && ramKbValid(8) && !ramKbValid(32) && !ramKbValid(2));
  CHECK(saveBytes(0, 0x2000UL) == 0x2000UL && saveBytes(0, 0) == 0 && saveBytes(8, 0) == 0x2000UL && saveBytes(32, 0x2000UL) == 0);

  uint32_t s = 1, e = 1;
  readWindow(0x10000UL, s, e);  CHECK(s == 0 && e == 0x8000UL);
  readWindow(0x200000UL, s, e); CHECK(s == 0 && e == 0x100000UL);
  readWindow(0x400000UL, s, e); CHECK(s == 0xE00000UL && e == 0x1000000UL && (e - s) * 2 == 0x400000UL);   // Hyper Fighting: 4 MB, nem mais nem menos
  for (uint8_t i = 0; i < kSizeCount; i++) { readWindow(uint32_t(sizeKb(i)) * 1024UL, s, e); CHECK((e - s) * 2 == uint32_t(sizeKb(i)) * 1024UL && (e - s) % 256 == 0); }

  uint8_t b[32];
  memset(b, 0xFF, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); CHECK(classify(b, 32) == kNoCart);
  memset(b, 0x00, 32); b[7] = 0x12; CHECK(classify(b, 32) == kOk);
  memset(b, 0x55, 32); CHECK(classify(b, 32) == kOk);
  CHECK(classify(b, 1) == kNoCart);
  printf("%d verificacoes do Virtual Boy, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
