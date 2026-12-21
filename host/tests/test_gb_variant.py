# SPDX-License-Identifier: GPL-3.0-or-later
"""Detecção da variante do cartucho repro de Game Boy (D318). Mesmos casos de GbVariantTest.kt."""
import types

import pytest

from oscr_host import gbvariant as GV
from oscr_host import protocol as P
from oscr_host import romimage as RI
from oscr_host.cli import cmd_rom


def rom(cart_type: int = 0) -> bytes:
    d = bytearray(32768)
    d[0x147] = cart_type
    return bytes(d)


def client(name="GBFLASH", status=0, save_type=0):
    def detect(system, mapper):
        assert (system, mapper) == (6, 0x8000)
        return P.parse_detect_resp(bytes([6, status]) + bytes(8) + bytes([save_type, len(name)]) + name.encode())
    return types.SimpleNamespace(detect=detect)


def test_variantes():
    for code, chip in GV.CHIP.items():
        assert GV.probe(client(save_type=code), rom()) == (chip, False) and RI.CHIPS[chip] == code
    assert GV.probe(client(status=1), rom(0x19)) == (None, False)
    assert GV.probe(client(save_type=254), rom(0x13)) == ("gb-diy-mbc3", True)
    assert GV.probe(client(save_type=254), rom(0x1B)) == ("gb-diy-mbc5", True)
    assert GV.probe(client(save_type=254), rom(0x01)) == (None, True)
    with pytest.raises(GV.OldFirmware):
        GV.probe(client(name="TETRIS"), rom())


def test_cli_recusa_sem_apagar(monkeypatch):
    args = types.SimpleNamespace(json=True)
    for c, kind in ((client(status=1), "no_wiring"), (client(name="TETRIS"), "unsupported_firmware")):
        monkeypatch.setattr(cmd_rom.common, "connect", lambda a, c=c: (c, types.SimpleNamespace(close=lambda: None), {}))
        with pytest.raises(cmd_rom.CliError) as e:
            cmd_rom._auto_gb_chip(args, rom())
        assert e.value.kind == kind
