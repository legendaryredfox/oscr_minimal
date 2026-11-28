# SPDX-License-Identifier: GPL-3.0-or-later
"""Nintendo Virtual Boy (F-20, D264): sistema 38 no protocolo, na CLI e fora da lista de planejados; a correção da janela do `readROM`.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_vb.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/VirtualBoy.cpp"


def test_id_e_extensao():
    assert P.SYSTEMS["vb"] == (38, ".vb")
    assert P.SYSTEM_BY_ID[38] == "vb"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "vb" not in {k for k, _ in PLANNED}
    assert "vb" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["vb"] == ["prg", "ram"]
    a = build_parser().parse_args(["dump", "-s", "vb"])
    assert a.system == "vb" and not a.prg                     # sem --prg: o serial do cabeçalho diz o tamanho
    a = build_parser().parse_args(["save-read", "-s", "vb", "--ram", "8"])
    assert a.ram == 8


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_VB = 38\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())


def test_janela_do_readrom_em_32_bits():
    """O upstream declarava as pontas da janela como `uint8_t` e o laço não dava nenhuma volta (D264)."""
    core = CORE.read_text()
    corpo = core[core.index("void readROM()"):core.index("void writeSRAM()")]
    assert "uint32_t const startAddress = (cartSize == 0x400000) ? 0x1000000 - romSize : 0;" in corpo
    assert "uint32_t const endAddress = (cartSize == 0x400000) ? 0x1000000 : romSize;" in corpo
    assert "uint8_t const startAddress" not in corpo and "uint8_t const endAddress" not in corpo
    i = core.index("OSCR::Databases::Basic::matchCRC();")
    assert "# if !OSCR_DUMPER" in core[i - 200:i]


def test_tamanhos_iguais_aos_do_menu():
    """Os tamanhos de VbCore.h são os do `setRomSize` do núcleo, na mesma ordem."""
    core = CORE.read_text()
    corpo = core[core.index("void setRomSize()"):]
    menu = [int(x, 16) // 1024 for x in re.findall(r"cartSize = (0x[0-9A-Fa-f]+);", corpo)]
    assert menu == [64, 512, 1024, 2048, 4096]
    assert "{ 64, 512, 1024, 2048, 4096 }" in (ROOT / "firmware/oscr/include/dumper/VbCore.h").read_text()


def test_seriais_do_checkcart():
    """O `checkCart` conhece 25 seriais; os de save são 8 KB. A base vb.json do projeto tem os jogos para conferir o CRC32."""
    core = CORE.read_text()
    corpo = core[core.index("bool checkCart()"):core.index("void printDetails()")]
    assert len(re.findall(r"case 0x[0-9A-F]{4}:", corpo)) == 25
    assert set(re.findall(r"sramSize = (0x[0-9A-F]+);", corpo)) == {"0x2000"}
    recs = json.loads((ROOT / "database/oscr/json/vb.json").read_text())["records"]
    assert len(recs) > 0
