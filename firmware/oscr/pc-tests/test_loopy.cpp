// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/LoopyCore.h (Casio Loopy, F-20, D274): tamanhos da ROM e da SRAM pelo cabeçalho, como o `refreshCart` do OSCR, e a sondagem.
#include <stdio.h>
#include "../include/dumper/LoopyCore.h"

using namespace oscr::loopy;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  // 2 MB, soma a partir de $0E000480, SRAM de 8 KB em $02000000 a $02001FFF
  uint16_t h[12] = {0x0E00, 0x0480, 0x0E1F, 0xFFFE, 0x1234, 0x5678, 0, 0, 0x0200, 0x0000, 0x0200, 0x1FFF};
  CHECK(romBytes(h) == 0x200000UL && sramBytes(h) == 0x2000UL && classify(h) == kOk);
  uint16_t big[12] = {0x0E00, 0x0480, 0x0E3F, 0xFFFE, 0, 0, 0, 0, 0x0200, 0x0000, 0x0200, 0x7FFF};
  CHECK(romBytes(big) == 0x400000UL && sramBytes(big) == 0x8000UL);
  uint16_t over[12] = {0x0E00, 0x0480, 0x0E40, 0x0000, 0, 0, 0, 0, 0x0201, 0x0000, 0x0200, 0x1FFF};
  CHECK(romBytes(over) == 0 && sramBytes(over) == 0 && classify(over) == kOddHeader);   // passa de 4 MB; SRAM com fim antes do começo
  uint16_t odd[12] = {0x0E00, 0x0480, 0x0E00, 0x0FFE, 0, 0, 0, 0, 0x0200, 0x0000, 0x0200, 0x00FE};
  CHECK(romBytes(odd) == 0x1000UL && sramBytes(odd) == 0);                               // SRAM de 255 bytes: fora dos blocos de 512
  uint16_t ff[12], zero[12];
  for (int i = 0; i < 12; i++) { ff[i] = 0xFFFF; zero[i] = 0; }
  CHECK(classify(ff) == kNoCart && classify(zero) == kNoCart);
  CHECK(romKbValid(0) && romKbValid(512) && romKbValid(4096) && !romKbValid(256) && !romKbValid(8192));
  CHECK(romFor(0, 0x200000UL) == 0x200000UL && romFor(1024, 0) == 0x100000UL && romFor(100, 0x200000UL) == 0);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
