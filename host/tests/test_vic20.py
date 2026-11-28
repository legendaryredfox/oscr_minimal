# SPDX-License-Identifier: GPL-3.0-or-later
"""Commodore VIC-20 (F-20, D256): sistema 35 no protocolo, na CLI e fora da lista de planejados.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_vic20.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]


def test_id_e_extensao():
    assert P.SYSTEMS["vic20"] == (35, ".bin")
    assert P.SYSTEM_BY_ID[35] == "vic20"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "vic20" not in {k for k, _ in PLANNED}
    assert "vic20" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["vic20"] == ["mapper", "prg", "chr"]


def test_cli_aceita_mapa_e_blocos():
    a = build_parser().parse_args(["dump", "-s", "vic20", "--mapper", "5", "--prg", "8", "--chr", "8"])
    assert a.system == "vic20" and a.mapper == 5 and a.prg == 8 and a.chr == 8


def test_id_igual_ao_do_firmware():
    h = (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text()
    assert re.search(r"SYS_VIC20 = 35\b", h)


def test_tabelas_iguais_as_do_nucleo():
    """As tabelas de Vic20Core.h são a `VIC20MAP` e a `VIC20SIZE` do núcleo VIC20.cpp do OSCR, na mesma ordem (o índice vai para o núcleo)."""
    core = (ROOT / "firmware/oscr/src/cores/VIC20.cpp").read_text()
    h = (ROOT / "firmware/oscr/include/dumper/Vic20Core.h").read_text()
    for nome, tab in (("VIC20MAP[] = {", "{ 0x20, 0x24, 0x2A, 0x46, 0x60, 0x6A, 0x70, 0xA0, 0xB0 }"),
                      ("VIC20SIZE[] = {", "{ 0x20, 0x40, 0x80, 0x44, 0x48, 0x84, 0x88 }")):
        bloco = core[core.index(nome):]
        nucleo = re.findall(r"^\s*(0x[0-9A-F]{2}),?\s*//", bloco[:bloco.index("};")], re.M)   # o valor de cada linha, não os endereços dos comentários
        assert "{ " + ", ".join(nucleo) + " }" == tab
        assert tab in h
