# SPDX-License-Identifier: GPL-3.0-or-later
"""Variante do cartucho repro de Game Boy para o rom-write (D318), sondada pelo firmware sem apagar nada. Igual a GbVariant.kt e GbProbe.h."""
from __future__ import annotations

from typing import Optional

REQUEST = 0x8000                # campo mapper do DETECT que pede a sondagem
NAME = "GBFLASH"                # nome fixo da resposta; outro nome = firmware sem a sondagem
MBC_UNKNOWN = 254               # flash 29F pelo WR, mas vazia: o MBC não dá para medir
CHIP = {1: "gb-diy-mbc3", 2: "gb-diy-mbc5", 3: "gb-hdr-mbc30", 6: "gb-orange-fm", 7: "gb-39sf-mbc5", 8: "gb-cfi"}


class OldFirmware(Exception):
    """O firmware não conhece a sondagem."""


def file_chip(rom: bytes) -> Optional[str]:
    """Variante 29F pelo tipo de cartucho do cabeçalho da ROM ($147): MBC3 ou MBC5; None nos outros."""
    t = rom[0x147] if len(rom) > 0x147 else 0
    return "gb-diy-mbc3" if 0x0F <= t <= 0x13 else "gb-diy-mbc5" if 0x19 <= t <= 0x1E else None


def probe(client, rom: bytes) -> tuple[Optional[str], bool]:
    """(chip ou None, True se o MBC veio do arquivo porque a flash está vazia)."""
    r = client.detect(6, REQUEST)
    if r["name"] != NAME:
        raise OldFirmware()
    if r["status"] == 0 and r["save_type"] == MBC_UNKNOWN:
        return file_chip(rom), True
    return (CHIP.get(r["save_type"]) if r["status"] == 0 else None), False
