// SPDX-License-Identifier: GPL-3.0-or-later
// Testa include/dumper/LjProCore.h (Little Jammer Pro, F-20, D272): bytes por chip como o `readROM` do OSCR os lê e status do DETECT.
#include <stdio.h>
#include "../include/dumper/LjProCore.h"

using namespace oscr::ljpro;
static int g_fail = 0, g_n = 0;
#define CHECK(c) do { g_n++; if (!(c)) { g_fail++; printf("FALHOU %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

int main() {
  CHECK(chipBytes(1, true) == 0x80000UL && chipBytes(1, false) == 0x80000UL);      // MX25L4005, modo serial
  CHECK(chipBytes(2, true) == 0x200000UL && chipBytes(4, false) == 0x400000UL && chipBytes(8, true) == 0x800000UL);
  CHECK(chipBytes(0, true) == 0x200000UL);                                          // U1 sem ID: o ramo paralelo lê 2 MB
  CHECK(chipBytes(0, false) == 0);                                                  // U2 sem ID: não é lido
  CHECK(fileBytes(2, 0) == 0x200000UL);                                             // PCB B1043-02A com um 25L1605 (os cartuchos de teste do OSCR)
  CHECK(fileBytes(1, 8) == 0x880000UL);                                             // PCB B1043-03B: 25L4005 + 25L6405
  CHECK(fileBytes(4, 4) == 0x800000UL);                                             // dois 25L3205
  CHECK(fileBytes(8, 8) == 0x1000000UL);                                            // o maior: 16 MB
  CHECK(classify(2, 0) == kOk && classify(1, 8) == kOk);
  CHECK(classify(0, 0) == kNoCart);
  CHECK(classify(0, 8) == kOddChips && fileBytes(0, 8) == 0xA00000UL);
  printf("%d verificações, %d falhas\n", g_n, g_fail);
  return g_fail ? 1 : 0;
}
