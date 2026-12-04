# SPDX-License-Identifier: GPL-3.0-or-later
"""Bandai Little Jammer Pro (F-20, D272): sistema 43 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo LittleJammerPro.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_ljpro.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/LittleJammerPro.cpp"
LPCORE = ROOT / "firmware/oscr/include/dumper/LjProCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["jammerpro"] == (43, ".bin")
    assert P.SYSTEM_BY_ID[43] == "jammerpro"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "jammerpro" not in {k for k, _ in PLANNED}
    assert "jammerpro" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["jammerpro"] == []
    assert build_parser().parse_args(["dump", "-s", "jammerpro"]).system == "jammerpro"


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_LJPRO = 43\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^littlejammerpro = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    corpo = core[core.index("void readID_U2()"):core.index("// READ ROM")]
    assert "flash2size = deviceID(id1, id2);" in corpo                   # o upstream guardava o ID do U2 em flash1size
    i = corpo.index("flash2size = deviceID(id1, id2);")
    assert "# if OSCR_DUMPER" in corpo[i - 300:i]
    corpo = core[core.index("void readROM()"):]
    i = corpo.index("OSCR::Databases::Standard::matchCRC();")
    assert "# if !OSCR_DUMPER" in corpo[i - 200:i]
    ident = corpo[corpo.index("void identify()"):]
    assert "# if OSCR_DUMPER" in corpo[:corpo.index("void identify()")]
    for linha in ("readSerialID_U1();", "readID_U1();", "readSerialID_U2();", "readID_U2();", "sendSerial_U1(0x55);", "sendSerial_U2(0x55);"):
        assert linha in ident, linha                                    # a mesma sequência de identificação do readROM


def test_tamanhos_iguais_aos_do_nucleo():
    """Os códigos do `deviceID` do núcleo e os bytes que o `readROM` lê de cada um estão em LjProCore.h."""
    core = CORE.read_text()
    codes = re.findall(r'case 0x(1[3-7]):\s*OSCR::UI::printLine\(F\("(MX25L\d+)"\)\);\s*return (\d);', core)
    assert codes == [("13", "MX25L4005", "1"), ("15", "MX25L1605", "2"), ("16", "MX25L3205", "4"), ("17", "MX25L6405", "8")]
    assert "readSerialData_U1(0x00000, 0x80000); // 512KB" in core and "readData_U1(0x400000, 0x800000); // +4MB = 8MB" in core
    h = LPCORE.read_text()
    for v in ("0x80000UL", "0x200000UL", "0x400000UL", "0x800000UL"):
        assert v in h
