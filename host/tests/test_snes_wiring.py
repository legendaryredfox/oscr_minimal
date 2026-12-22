# SPDX-License-Identifier: GPL-3.0-or-later
"""Detecção da fiação LoROM/HiROM do cartucho repro de SNES (D317). Mesmos casos de SnesWiringTest.kt."""
import random
import types

import pytest

from oscr_host import protocol as P
from oscr_host import romimage as RI
from oscr_host import sneswiring as SW
from oscr_host.cli import cmd_rom, main


def rom(header: str = "", kb: int = 256) -> bytes:
    d = bytearray(random.Random(7).randbytes(kb * 1024))
    pos = {"lorom": 0x7FC0, "hirom": 0xFFC0}.get(header)
    for p in (0x7FC0, 0xFFC0):
        d[p + 0x1C:p + 0x20] = bytes(4)
    if pos:
        d[pos + 0x15] = 0x20 if header == "lorom" else 0x21
        d[pos + 0x1C:pos + 0x20] = bytes([0xCB, 0xED, 0x34, 0x12])
    return bytes(d)


def as_hirom(d: bytes, wiring: str) -> bytes:
    """O que o firmware lê dos bancos $C0 e $C1 com o tipo HiROM."""
    return d[:0x20000] if wiring == "hirom" else d[:0x8000] * 2 + d[0x8000:0x10000] * 2


@pytest.mark.parametrize("wiring", ["lorom", "hirom"])
@pytest.mark.parametrize("header", ["lorom", "hirom", ""])
def test_mede_a_fiacao_sem_depender_do_cabecalho(wiring, header):
    if (wiring, header) == ("lorom", "hirom"):
        header = ""
    assert SW.classify(as_hirom(rom(header), wiring)) == wiring


def test_vazio_e_duvidoso():
    assert SW.classify(b"\xff" * 0x20000) == SW.BLANK and SW.classify(b"\xed" * 0x20000) == SW.UNCLEAR
    assert SW.classify(rom()[:0x10000]) == SW.UNCLEAR
    noisy = bytearray(as_hirom(rom(), "lorom"))
    noisy[5] ^= 1
    assert SW.classify(bytes(noisy)) == SW.UNCLEAR                      # mau contato
    d = rom("lorom")
    assert SW.classify((b"\xff" * 0x8000 + d[:0x8000]) * 2) == SW.UNCLEAR   # metade de baixo desligada
    assert SW.classify((rom()[0x18000:0x20000] + d[:0x8000]) * 2) == SW.UNCLEAR   # cabeçalho LoROM só em $FFC0


def test_mapeamento_do_arquivo():
    assert [SW.file_wiring(rom(h)) for h in ("lorom", "hirom", "")] == ["lorom", "hirom", None]


class FakeClient:
    def __init__(self, data):
        self.data, self.calls = data, []

    def dump_rom(self, *a):
        self.calls.append(a)
        return types.SimpleNamespace(data=self.data)


def auto(monkeypatch, cart: bytes, file: bytes):
    c = FakeClient(cart)
    monkeypatch.setattr(cmd_rom.common, "connect", lambda args: (c, types.SimpleNamespace(close=lambda: None), {}))
    chip = cmd_rom._auto_snes_chip(types.SimpleNamespace(progress="none", json=False), file)
    assert c.calls[0][0] == 1 and c.calls[0][3:] == (0, 128, P.SNES_TYPES["hirom"])
    return chip


def test_escolhe_o_chip(monkeypatch, capsys):
    assert auto(monkeypatch, as_hirom(rom(), "hirom"), rom("hirom")) == "snes-hirom"
    capsys.readouterr()
    assert auto(monkeypatch, as_hirom(rom(), "lorom"), rom("hirom")) == "snes-lorom"      # vale o cartucho, com aviso
    err = capsys.readouterr().err
    assert "lorom" in err and "hirom" in err
    assert auto(monkeypatch, b"\xff" * 0x20000, rom("hirom")) == "snes-hirom"             # vazio: o arquivo
    with pytest.raises(cmd_rom.CliError):
        auto(monkeypatch, b"\xff" * 0x20000, rom())
    with pytest.raises(cmd_rom.CliError):
        auto(monkeypatch, rom()[:10], rom("lorom"))


def test_flash_type_sem_chip_continua_erro(tmp_path, capsys):
    f = tmp_path / "jogo.sfc"
    f.write_bytes(rom())
    assert main(["--simulate", "--json", "rom-write", "-s", "snes", "-i", str(f), "--flash-type", "29f032", "--flash-mb", "4", "--yes"]) == 64


# ---- conferência depois de gravar (D324)

def _rom_kb(kb, header=None):
    d = bytearray(random.Random(3).randbytes(kb * 1024))
    for p in (0x7FC0, 0xFFC0):
        if len(d) >= p + 0x20:
            d[p + 0x1C:p + 0x20] = bytes(4)
    if header:
        p = 0x7FC0 if header == "lorom" else 0xFFC0
        d[p + 0x15] = 0x20 if header == "lorom" else 0x21
        d[p + 0x1C:p + 0x20] = b"\xcb\xed\x34\x12"
    return bytes(d)


@pytest.mark.parametrize("chip,kb,header,want", [
    ("snes-hirom", 512, None, (512, 2)), ("snes-lorom", 512, None, (512, 1)),                    # sem cabeçalho: o tipo é a fiação gravada
    ("snes-hirom", 512, "hirom", (512, 0)), ("snes-lorom", 512, "lorom", (512, 0)),              # com cabeçalho: segue o cabeçalho
    ("snes-lorom", 512, "hirom", (512, 0)),                                                      # fiação errada: a leitura pelo cabeçalho acusa
    ("snes-lorom", 32, None, (128, 1)), ("snes-lorom", 32, "lorom", (128, 0)), ("snes-lorom", 300, None, (384, 1)),   # múltiplo de 128 KB
    ("snes-hirom", 6144, None, (6144, 4)), ("snes-lorom", 6144, None, (6144, 1)),
    ("snes-exlorom-p1", 1024, None, (1024, 1)), ("snes-exhirom-p1", 1024, None, (1024, 2)),
])
def test_conferencia_impoe_tipo_e_tamanho(chip, kb, header, want):
    assert RI.snes_verify_params(chip, _rom_kb(kb, header)) == want


def test_conferencia_compara_so_o_que_foi_gravado():
    rom = _rom_kb(32)
    img = RI.split_snes(rom)
    calls = []

    class C:
        def __init__(self, data):
            self.data = data

        def dump_rom(self, *a):
            calls.append(a)
            return self

    assert RI.verify_written(C(rom + b"\xff" * (96 * 1024)), 1, "snes-lorom", img).ok
    assert calls == [(1, 0, None, 0, 128, 1)]
    bad = bytearray(rom)
    bad[77] ^= 1
    v = RI.verify_written(C(bytes(bad)), 1, "snes-lorom", img)
    assert not v.ok and v.first_diff == 77
    assert not RI.verify_written(C(rom[:-10]), 1, "snes-lorom", img).ok
