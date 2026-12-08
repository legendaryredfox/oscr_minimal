# SPDX-License-Identifier: GPL-3.0-or-later
"""Texas Instruments TI-99/4A (F-20, D273): sistema 44 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo TI99.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_ti99.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/TI99.cpp"
TICORE = ROOT / "firmware/oscr/include/dumper/TiCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["ti99"] == (44, ".bin")
    assert P.SYSTEM_BY_ID[44] == "ti99"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "ti99" not in {k for k, _ in PLANNED} and "ti99" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["ti99"] == ["mapper", "prg"]
    a = build_parser().parse_args(["dump", "-s", "ti99", "--mapper", "3"])
    assert a.system == "ti99" and a.mapper == 3


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_TI99 = 44\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^ti99 = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    assert core.count("ti99CRDB->matchCRC();") == 2
    for m in re.finditer(r"ti99CRDB->matchCRC\(\);", core):
        assert "# if !OSCR_DUMPER" in core[m.start() - 200:m.start()]
    fork = core[core.index("# if OSCR_DUMPER   // fork oscr_minimal (D273, D290): o PH1"):]
    fork = fork[:fork.index("# else")]
    assert "#define GRC_TOGGLE PORTL ^= (1 << 7)" in fork and "#define GRC_LOW PORTL &= ~(1 << 7)" in fork
    corpo = core[core.index("void pulseGRC(int times)"):core.index("void checkGRC()")]
    assert "GRC_TOGGLE;" in corpo and "PORTH ^=" not in corpo
    assert "void probe(uint8_t * crom, uint8_t * grom, uint8_t n)" in core


def test_tamanhos_iguais_aos_do_nucleo():
    core = CORE.read_text()
    assert "uint8_t romSizes[] = {\n    0,\n    4,\n    8,\n    12,\n    16,\n  };" in core
    for a, b in (("0x6000", "0x7800"), ("0x8000", "0x9800"), ("0xA000", "0xB800"), ("0xC000", "0xD800"), ("0xE000", "0xF800")):
        assert f"readSegmentGROM({a}, {b}); // " in core                 # 6 KB por GROM
    h = TICORE.read_text()
    assert "kGromBytes = 0x1800" in h and "kGromFirst = 3, kGromLast = 7" in h
    assert "mapperDetail->id == 1) // MBX" in core and "mapperDetail->id == 2) // TI-CALC" in core
