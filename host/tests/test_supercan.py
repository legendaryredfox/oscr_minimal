# SPDX-License-Identifier: GPL-3.0-or-later
"""Funtech Super A'can (F-20, D276): sistema 46 no protocolo, na CLI e fora da lista de planejados; o núcleo SuperAcan.cpp sem mudança.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_acan.cpp."""
from __future__ import annotations

import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/SuperAcan.cpp"


def test_id_e_extensao():
    assert P.SYSTEMS["supercan"] == (46, ".bin")
    assert P.SYSTEM_BY_ID[46] == "supercan"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "supercan" not in {k for k, _ in PLANNED} and "supercan" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["supercan"] == ["mapper", "prg"]
    a = build_parser().parse_args(["save-read", "-s", "supercan", "--mapper", "1"])
    assert a.system == "supercan" and a.mapper == 1


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_ACAN = 46\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^superacan = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_nucleo_sem_mudanca_e_tamanhos():
    core = CORE.read_text()
    assert "OSCR_DUMPER" not in core                                  # nenhuma costura dentro do núcleo
    assert "for (uint32_t i = 0; i < 0x10000; i += 1024)" in core and "buffer[(j >> 1)] = readWord(0xEC0000 + i + j);" in core   # 64 x 512 = 32 KB
    assert "for (uint16_t i = 0; i < 256; i++)" in core                # UM6650: 256 bytes
    assert "if (crc32 == 0xA2BC9D7A)" in core and "while (addr < 0x800000);" in core
    h = (ROOT / "firmware/oscr/include/dumper/AcanCore.h").read_text()
    assert "kSramBytes = 0x8000UL" in h and "kUmBytes = 256" in h and "kb <= 8192" in h


def test_notificacao_definida_na_ui_serial():
    ascii_ui = (ROOT / "firmware/oscr/src/ui/interfaces/serial/ascii.cpp").read_text()
    assert "void _notificationFormat() {}" in ascii_ui and "void _notification(void)" in ascii_ui
