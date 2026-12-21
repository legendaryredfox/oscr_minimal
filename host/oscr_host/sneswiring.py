# SPDX-License-Identifier: GPL-3.0-or-later
"""Fiação (LoROM ou HiROM) de um cartucho repro de SNES, medida pelo conteúdo (D317). Só lê, nunca grava.

Lê 128 KB com o tipo HiROM imposto (D164): os bancos $C0 e $C1 inteiros. Na fiação LoROM o A15 não chega à flash, então a metade de baixo
de cada banco repete a de cima; na HiROM as metades são trechos diferentes da ROM. Igual a SnesWiring.kt.
"""
from __future__ import annotations

from typing import Optional

from . import protocol as P

PROBE_KB = 128                  # 1 Mbit, o menor tamanho que o firmware aceita impor
HALF = 0x8000
MIN_DIFF = PROBE_KB * 1024 // 2 // 100      # abaixo de 1% de bytes diferentes pode ser mau contato: não decide

LOROM, HIROM, BLANK, UNCLEAR = "lorom", "hirom", "blank", "unclear"
CHIP = {LOROM: "snes-lorom", HIROM: "snes-hirom"}


def _header_map(data: bytes, pos: int) -> Optional[int]:
    """Byte de mapeamento do cabeçalho em `pos`, ou None se o checksum e o complemento não fecham."""
    if len(data) < pos + 0x20:
        return None
    comp = int.from_bytes(data[pos + 0x1C:pos + 0x1E], "little")
    chk = int.from_bytes(data[pos + 0x1E:pos + 0x20], "little")
    return data[pos + 0x15] if comp ^ chk == 0xFFFF else None


def file_wiring(rom: bytes) -> Optional[str]:
    """Mapeamento que o cabeçalho da ROM (sem cabeçalho de copiadora) declara; None se não dá para saber."""
    lo, hi = _header_map(rom, 0x7FC0), _header_map(rom, 0xFFC0)
    is_lo = lo is not None and lo & 1 == 0
    is_hi = hi is not None and hi & 1 == 1
    if is_lo == is_hi:
        return None
    return LOROM if is_lo else HIROM


def classify(data: bytes) -> str:
    """`data`: os 128 KB lidos como HiROM. BLANK = flash apagada (tudo $FF); UNCLEAR = leitura que não decide."""
    if len(data) != PROBE_KB * 1024:
        return UNCLEAR
    if data.count(data[0]) == len(data):
        return BLANK if data[0] == 0xFF else UNCLEAR            # outro valor constante é barramento solto (slot vazio, mau contato)
    diff = 0
    low = b""
    for bank in range(0, len(data), 2 * HALF):
        a, b = data[bank:bank + HALF], data[bank + HALF:bank + 2 * HALF]
        low += a
        diff += sum(x != y for x, y in zip(a, b))
    if diff == 0:
        return LOROM
    if diff < MIN_DIFF or low.count(low[0]) == len(low):       # metade de baixo sem dados: a placa pode não ligar a ROM ali
        return UNCLEAR
    hi = _header_map(data, 0xFFC0)
    if hi is not None and hi & 1 == 0:                         # cabeçalho LoROM em $FFC0 sem o espelho em $7FC0: contradição
        return UNCLEAR
    return HIROM


def probe(client, progress=None) -> str:
    return classify(client.dump_rom(1, 0, progress, 0, PROBE_KB, P.SNES_TYPES["hirom"]).data)
