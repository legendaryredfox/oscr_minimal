# SPDX-License-Identifier: GPL-3.0-or-later
"""LeapFrog Leapster (F-20, D278): sistema 47 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo Leapster.cpp
(SCL da EEPROM no PG5, esperas com limite, `matchCRC`) e o tempo de ACK do WRITE_SAVE da EEPROM.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_leap.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/Leapster.cpp"
LEAPH = ROOT / "firmware/oscr/include/dumper/LeapCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["leapster"] == (47, ".bin")
    assert P.SYSTEM_BY_ID[47] == "leapster"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "leapster" not in {k for k, _ in PLANNED} and "leapster" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["leapster"] == ["mapper", "prg"]
    a = build_parser().parse_args(["dump", "-s", "leapster", "--prg", "8192"])
    assert a.system == "leapster" and a.prg == 8192
    a = build_parser().parse_args(["save-read", "-s", "leapster", "--mapper", "1"])
    assert a.mapper == 1


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_LEAP = 47\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^leapster = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_scl_no_pg5():
    core = CORE.read_text()
    fork = core[core.index("# if OSCR_DUMPER   // fork oscr_minimal (D278): o PH1"):]
    fork = fork[:fork.index("# else")]
    assert "#define SCL_HIGH PORTG |= (1<<5)" in fork and "#define SCL_LOW PORTG &= ~(1<<5)" in fork
    on = core[core.index("void cartOn()"):core.index("void cartOff()")]
    assert "DDRG |= (1<<5);" in on and "PORTG |= (1<<5);" in on


def test_esperas_com_limite():
    core = CORE.read_text()
    st = core[core.index("void eepromStatus()"):core.index("void eepromReadMode()")]
    assert "t < 5000" in st and "fatalError" in st and "while (eepStatus == 1);" in st   # o laço original fica no ramo do upstream
    fl = core[core.index("void statusFLASH()"):core.index("void readFLASH()")]
    assert "t < 50000" in fl
    rd = core[core.index("void readFLASH()"):core.index("void writeFLASH()")]
    assert "tries < 64" in rd
    rom = core[core.index("void readROM()"):core.index("void setROMSize()")]
    assert rom.index("# if !OSCR_DUMPER") < rom.index("matchCRC")


def test_tamanhos_iguais_ao_nucleo():
    core = CORE.read_text()
    h = LEAPH.read_text()
    assert "uint8_t LEAPSTER[] = {4, 8, 16};" in core and "addressMax = 0x100000 << (leapsize + 1)" in core
    assert "for (uint16_t currByte = 0; currByte < 2048; currByte += 256)" in core and "kEepromBytes = 2048" in h
    assert "address < 0x80000; address += 512" in core and "kFlashBytes = 0x80000UL" in h
    assert "flashid == 0xBFD7" in core and "kFlashId = 0xBFD7" in h
    assert "writeEepromByte(currByte + i);\n        delay(50);" in core       # a razão do tempo de ACK maior abaixo


def test_tempo_do_write_save():
    assert P.save_write_timing(47, 0, 0) == (P.LEAP_EEPROM_BLOCK, P.LEAP_EEPROM_BLOCK_TIMEOUT)
    assert P.save_write_timing(47, 1, 0) == (P.DEFAULT_BLOCK, None)          # flash: rápida
    assert P.save_write_timing(46, 0, 0) == (P.DEFAULT_BLOCK, None)
    assert P.save_write_timing(47, 0, 128) == (128, P.LEAP_EEPROM_BLOCK_TIMEOUT)
    # 256 bytes a 50 ms cada (o `delay` do núcleo) cabem com folga na espera do bloco
    assert 256 * 0.05 < P.LEAP_EEPROM_BLOCK_TIMEOUT / 2
