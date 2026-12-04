# SPDX-License-Identifier: GPL-3.0-or-later
"""Casio Loopy (F-20, D274): sistema 45 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo CasioLoopy.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_loopy.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/CasioLoopy.cpp"


def test_id_e_extensao():
    assert P.SYSTEMS["loopy"] == (45, ".bin")
    assert P.SYSTEM_BY_ID[45] == "loopy"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "loopy" not in {k for k, _ in PLANNED} and "loopy" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["loopy"] == ["prg"]
    a = build_parser().parse_args(["dump", "-s", "loopy", "--prg", "2048"])
    assert a.system == "loopy" and a.prg == 2048


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_LOOPY = 45\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^loopy = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_d5_d7_no_pl5_e_pl4():
    core = CORE.read_text()
    fork = core[core.index("# if OSCR_DUMPER   // fork oscr_minimal (D274): o PG1"):]
    fork = fork[:fork.index("# else")]
    assert "#   define LOOPY_D5_PIN 44" in fork and "#   define LOOPY_D7_PIN 45" in fork
    assert "bitRead(PINL, 5)" in fork and "bitRead(PINL, 4)" in fork
    assert core.count("LOOPY_D5_IN << 5") == 2 and core.count("LOOPY_D7_IN << 7") == 2
    corpo = core[core.index("uint16_t getWord()"):core.index("void dataIn()")]
    assert "PING, 1" not in corpo and "PING, 0" not in corpo and "(40," not in corpo and "(41," not in corpo


def test_conferencia_do_write_sram_fora_do_fluxo():
    core = CORE.read_text()
    corpo = core[core.index("void writeSRAM()"):core.index("void formatSRAM()")]
    g = corpo.index("# if !OSCR_DUMPER")
    assert corpo.index("writeErrors = 0;") > g and corpo.index("# endif /* !OSCR_DUMPER */") > corpo.index("printErrorVerifyBytes")
    assert corpo.index("sharedFile.read()") < g                        # a gravação continua fora da guarda


def test_identify_copia_o_refresh_cart():
    core = CORE.read_text()
    ref = core[core.index("void refreshCart()"):core.index("crc32sum = loopyChecksum;")]
    ide = core[core.index("void identify(uint16_t * hdr)"):]
    ide = ide[:ide.index("cartOff();")]
    for linha in ("cartSize = loopyChecksumEnd + 2;", "sramSize = loopySramEnd - loopySramStart + 1;",
                  "loopyChecksumStart = (((uint32_t)readWord(0x0) << 16) | (uint32_t)readWord(0x2)) - LOOPY_MAP_ROM_ZERO;"):
        assert linha in ref and linha in ide
