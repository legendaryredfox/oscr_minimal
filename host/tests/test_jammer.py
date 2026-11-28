# SPDX-License-Identifier: GPL-3.0-or-later
"""Bandai Little Jammer (F-20, D263): sistema 37 no protocolo, na CLI e fora da lista de planejados.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_lj.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]


def test_id_e_extensao():
    assert P.SYSTEMS["jammer"] == (37, ".bin")
    assert P.SYSTEM_BY_ID[37] == "jammer"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids)) and max(i for i in ids if i != 255) <= 63


def test_saiu_dos_planejados():
    assert "jammer" not in {k for k, _ in PLANNED}
    assert "jammer" not in NEEDS_3V3
    assert "jammerpro" in {k for k, _ in PLANNED}


def test_opcao_de_tamanho():
    assert cmd_info.SYSTEM_OPTIONS["jammer"] == ["prg"]


def test_cli_aceita_sistema_e_tamanho():
    a = build_parser().parse_args(["dump", "-s", "jammer", "--prg", "2048"])
    assert a.system == "jammer" and a.prg == 2048


def test_id_igual_ao_do_firmware():
    h = (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text()
    assert re.search(r"SYS_LJ = 37\b", h)


def test_tamanhos_iguais_aos_do_nucleo():
    """A tabela `LJ` do núcleo LittleJammer.cpp é {1, 2, 4} MB; LjCore.h usa o índice dela (1024 << i KB)."""
    core = (ROOT / "firmware/oscr/src/cores/LittleJammer.cpp").read_text()
    bloco = core[core.index("LJ[] = {"):]
    assert [int(x) for x in re.findall(r"\d+", bloco[:bloco.index("};")])] == [1, 2, 4]
    assert "1024U << index" in (ROOT / "firmware/oscr/include/dumper/LjCore.h").read_text()


def test_base_cabe_nas_regras():
    """Todo registro de lj.json tem um índice de tamanho que o núcleo lê (0 = 1 MB, 1 = 2 MB, 2 = 4 MB)."""
    recs = json.loads((ROOT / "database/oscr/json/lj.json").read_text())["records"]
    assert len(recs) == 36 and all(r["size"] in (0, 1, 2) for r in recs)


def test_matchcrc_fora_do_fork():
    core = (ROOT / "firmware/oscr/src/cores/LittleJammer.cpp").read_text()
    i = core.index("OSCR::Databases::Standard::matchCRC();")
    assert "# if !OSCR_DUMPER" in core[i - 200:i]
