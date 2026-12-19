# SPDX-License-Identifier: GPL-3.0-or-later
"""Funtech Super A'can (F-20, D276): sistema 46 no protocolo, na CLI e fora da lista de planejados. Gravação da flash dos repro (D277): só o
`flashCart` mudou no núcleo (esperas com limite e o apagamento antes do primeiro ACK).
As regras puras do firmware estão em firmware/oscr/pc-tests/test_acan.cpp."""
from __future__ import annotations

import json
import pathlib
import re

import pytest

from oscr_host import protocol as P
from oscr_host import romimage as RI
from oscr_host.cli import main
from oscr_host.cli.cmd_rom import FLASH_BEGIN_TIMEOUT, begin_timeout_for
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


def test_nucleo_so_o_flashcart_muda_e_tamanhos():
    core = CORE.read_text()
    flash = core[core.index("void flashCart()"):core.index("bool checkROM()")]
    liga = core[core.index("# if OSCR_DUMPER"):core.index("void cartOff()")]
    assert liga.startswith("# if OSCR_DUMPER\n  /**\n   * fork oscr_minimal (D311)") and "bool driveCartIn()" in liga
    assert core.count("OSCR_DUMPER") == flash.count("OSCR_DUMPER") + liga.count("OSCR_DUMPER")      # as costuras ficam só no `flashCart` e logo depois dele (D277) e no `cartOn` (D311)
    # D311: o /CARTIN do cartucho original está no GND; nada é escrito no barramento nem o PG5 fica em nível alto antes do teste do pino
    on = liga[liga.index("void cartOn()"):]
    fork = on[on.index("if (!driveCartIn())"):on.index("# else")]
    assert "DDRG" not in fork and "writeCommand" not in fork and "eepbit[0] = 0;" in fork
    assert on.index("driveCartIn()") < on.index("writeCommand(0, 0x9090);") < on.index("DDRG &= ~(1 << 5);")
    assert "while (readWord(i + j + k) != data);" in flash and "waitWord(i + j + k, data, kProgramMs)" in flash
    assert "for (uint32_t i = 0; i < 0x10000; i += 1024)" in core and "buffer[(j >> 1)] = readWord(0xEC0000 + i + j);" in core   # 64 x 512 = 32 KB
    assert "for (uint16_t i = 0; i < 256; i++)" in core                # UM6650: 256 bytes
    assert "if (crc32 == 0xA2BC9D7A)" in core and "while (addr < 0x800000);" in core
    h = (ROOT / "firmware/oscr/include/dumper/AcanCore.h").read_text()
    assert "kSramBytes = 0x8000UL" in h and "kUmBytes = 256" in h and "kb <= 8192" in h


def test_notificacao_definida_na_ui_serial():
    ascii_ui = (ROOT / "firmware/oscr/src/ui/interfaces/serial/ascii.cpp").read_text()
    assert "void _notificationFormat() {}" in ascii_ui and "void _notification(void)" in ascii_ui


def test_split_acan():
    img = RI.split_acan(bytes(512 * 1024))
    assert (img.prg_kb, img.chr_kb, len(img.body)) == (512, 0, 512 * 1024) and RI.chip_code("acan-flash", img) == 1
    for n in (0, 256 * 1024, 9 * 512 * 1024 * 2):
        with pytest.raises(RI.ImageError):
            RI.split_acan(bytes(n))


def test_rom_write_simulado(tmp_path, capsys):
    f = tmp_path / "jogo.bin"
    f.write_bytes(bytes(range(256)) * 2048)
    assert main(["--simulate", "--json", "rom-write", "-s", "mock", "-i", str(f), "--chip", "acan-flash", "--yes"]) == 0
    o = json.loads(capsys.readouterr().out)
    assert o["ok"] and o["chip"] == "acan-flash" and (o["prg_kb"], o["bytes"]) == (512, 524288)
    assert main(["--simulate", "--json", "rom-write", "-s", "supercan", "-i", str(f), "--chip", "md-flash", "--yes"]) == 64
    capsys.readouterr()
    assert begin_timeout_for("supercan", "acan-flash") == FLASH_BEGIN_TIMEOUT


def test_limites_iguais_ao_firmware():
    h = (ROOT / "firmware/oscr/include/dumper/AcanCore.h").read_text()
    assert "bytes % 0x80000UL == 0 && bytes <= 0x800000UL" in h and (RI.ACAN_STEP, RI.ACAN_MAX_BYTES) == (0x80000, 0x800000)
