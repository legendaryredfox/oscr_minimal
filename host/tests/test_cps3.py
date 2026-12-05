# SPDX-License-Identifier: GPL-3.0-or-later
"""Capcom CPS3 (F-20, D280): sistema 48 no protocolo e na CLI, a lista de planejados vazia, os chips do rom-write (a parte no campo `chip`), a imagem
e as mudanças no núcleo CPS3.cpp (comparação do tipo de flash que não compilava, barramento de dados do legado, esperas com limite, sem a conferência
que relê o arquivo). As regras puras do firmware estão em firmware/oscr/pc-tests/test_cps3.cpp."""
from __future__ import annotations

import pathlib
import re

import pytest

from oscr_host import protocol as P
from oscr_host import romimage as RI
from oscr_host.cli import cmd_info
from oscr_host.cli.cmd_rom import begin_timeout_for
from oscr_host.cli.parser import build_parser
from oscr_host.planned import PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/CPS3.cpp"
CPSH = ROOT / "firmware/oscr/include/dumper/Cps3Core.h"


def test_id_e_extensao():
    assert P.SYSTEMS["cps3"] == (48, ".bin") and P.SYSTEM_BY_ID[48] == "cps3"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))
    assert re.search(r"SYS_CPS3 = 48\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^cps3 = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_planejados_vazio_e_opcoes():
    assert PLANNED == ()
    assert cmd_info.SYSTEM_OPTIONS["cps3"] == ["mapper"]
    a = build_parser().parse_args(["dump", "-s", "cps3", "--mapper", "1"])
    assert a.system == "cps3" and a.mapper == 1


def test_chips_iguais_ao_firmware():
    h = CPSH.read_text()
    assert "kCart = 0, kSimm128 = 1, kSimm64 = 2" in h
    assert [RI.CHIPS[c] for c in RI.CPS3_CHIPS] == [0, 1, 2] and [RI.CHIP_MAPPER[c] for c in RI.CPS3_CHIPS] == [0, 1, 2]
    assert all(RI.backup_code(c) == RI.CHIPS[c] for c in RI.CPS3_CHIPS) and set(RI.CPS3_CHIPS) <= set(RI.BACKUP_CHIPS)
    assert begin_timeout_for("cps3", "cps3-simm128") == 600.0
    assert "size % 512UL == 0" in h and RI.CPS3_MAX_BYTES == 16 * 1024 * 1024


def test_imagem():
    assert RI.split_cps3(bytes(0x80000)).prg_kb == 512 and RI.split_cps3(bytes(512)).prg_kb == 0
    for bad in (b"", bytes(1000), bytes(16 * 1024 * 1024 + 512)):
        with pytest.raises(ValueError):
            RI.split_cps3(bad)


def test_conferencia_compara_o_prefixo():
    """A leitura de volta traz o chip inteiro (1 MB) e o arquivo pode ser menor (512 KB)."""
    body = bytes(range(256)) * 2048

    class Res:
        def __init__(self, d): self.data = d

    class Client:
        def __init__(self): self.calls = []
        def dump_rom(self, system, *a):
            self.calls.append((system, a[2:]))         # (kind, progress, mapper, prg_kb, chr_kb)
            return Res(body + b"\xff" * len(body))

    c = Client()
    v = RI.verify_written(c, 48, "cps3-bios", RI.split_cps3(body))
    assert v.ok and c.calls[0][0] == 48 and c.calls[0][1][0] == 0


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    assert "flashromType == 0" not in core and "switch (flashromType)" not in core   # o upstream comparava a enum class com int
    assert core.count("OSCR::Cores::Flash::dataOut();") >= 6 and core.count("OSCR::Cores::Flash::dataIn();") >= 6
    erase = core[core.index("void eraseFlash2x8"):core.index("int busyCheck2x8")]
    assert "t >= 2400" in erase and "fatalError" in erase
    busy = core[core.index("int busyCheck2x8"):]
    assert "tries > 100000UL" in busy
    w = core[core.index("void writeCartridge"):core.index("void verifyCartridge")]
    assert w.index("# if !OSCR_DUMPER") < w.index("verifyCartridge(cartCD)")
    rd = core[core.index("void readCartridge"):core.index("void writeCartridge")]
    assert rd.index("# if !OSCR_DUMPER") < rd.index("matchCRC")
    sid = core[core.index("void id_SIMM4x8"):core.index("void resetSIMM4x8")]
    assert sid.index("flashid == 0x04AD") < sid.index("matchMapper")              # sem o banco do cartão SD: a regra do legado
