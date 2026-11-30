# SPDX-License-Identifier: GPL-3.0-or-later
"""Benesse Pocket Challenge W (F-20, D269): sistema 42 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo PocketChallengeW.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_pcw.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/PocketChallengeW.cpp"
PCWCORE = ROOT / "firmware/oscr/include/dumper/PcwCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["pcw"] == (42, ".pcw")
    assert P.SYSTEM_BY_ID[42] == "pcw"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "pcw" not in {k for k, _ in PLANNED}
    assert "pcw" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["pcw"] == []
    a = build_parser().parse_args(["dump", "-s", "pcw"])
    assert a.system == "pcw"


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_PCW = 42\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^pcw = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    for fn, prox in (("void readSingleROM()", "// Known Multi-Pack Carts"), ("void readMultiROM()", "// SRAM FUNCTIONS")):
        corpo = core[core.index(fn):core.index(prox)]
        i = corpo.index("OSCR::Databases::Basic::matchCRC();")
        assert "# if !OSCR_DUMPER" in corpo[i - 300:i], fn
    corpo = core[core.index("void writeSRAM()"):]
    assert "# if OSCR_DUMPER" in corpo and "    cartOn();" in corpo          # o upstream gravava com os pinos soltos
    assert corpo.index("return;") < corpo.index("OSCR::Storage::Shared::sharedFile.rewind();")   # a conferência relê o arquivo: é do PC


def test_tamanhos_iguais_aos_do_nucleo():
    """Os tamanhos de PcwCore.h são os que o `detect_rom_size` e o `check_multi` põem em `romSize`; o save é o laço de 32 KB."""
    core = CORE.read_text()
    tam = set(re.findall(r"romSize = (0x[0-9A-F]+);", core))
    assert tam == {"0x100000", "0x200000", "0x400000"}
    h = PCWCORE.read_text()
    for t in tam:
        assert f"{t}UL" in h
    assert core.count("address < 0x8000; address += 512) // 32K") == 3
    assert "kSramBytes = 0x8000" in h


def test_base_de_jogos():
    recs = json.loads((ROOT / "database/oscr/json/pcw.json").read_text())["records"]
    assert len(recs) == 80 and all(re.fullmatch(r"[0-9A-F]{8}", r["crc32"]) for r in recs)
