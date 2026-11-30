# SPDX-License-Identifier: GPL-3.0-or-later
"""Bandai WonderSwan (F-20, D268): sistema 41 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo WonderSwan.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_ws.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/WonderSwan.cpp"
HDR = ROOT / "firmware/oscr/include/cores/WonderSwan.h"
WSCORE = ROOT / "firmware/oscr/include/dumper/WsCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["ws"] == (41, ".ws")
    assert P.SYSTEM_BY_ID[41] == "ws"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "ws" not in {k for k, _ in PLANNED}
    assert "ws" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["ws"] == ["prg"]
    a = build_parser().parse_args(["dump", "-s", "ws"])
    assert a.system == "ws" and not a.prg                     # sem --prg: o cabeçalho diz o tamanho
    a = build_parser().parse_args(["dump", "-s", "ws", "--prg", "2048"])
    assert a.prg == 2048


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_WS = 41\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^wonderswan = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_clk_no_pe5():
    """O slot SNES do HW5 tem o PE5 (pino 33), não o PE3: o fork usa o OPTION_WS_ADAPTER_V2 do HW5 legado (D268)."""
    h = HDR.read_text()
    assert "#   if defined(OPTION_WS_ADAPTER_V2) || OSCR_DUMPER" in h
    assert "#     define WS_CLK_BIT 5" in h


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    corpo = core[core.index("void cartOn()"):core.index("void cartOff()")]
    assert "if (t >= 31) OSCR::UI::fatalError(FS(OSCR::Strings::Errors::TimedOut));" in corpo   # o laço do upstream não termina sem cartucho
    for alvo in ("OSCR::Databases::Basic::matchCRC();", "if (OSCR::Databases::Basic::matchMapper(OSCR::Storage::Shared::buffer[6]))"):
        i = core.index(alvo)
        assert "# if !OSCR_DUMPER" in core[i - 300:i], alvo
    for fn, prox in (("void writeSRAM()", "void readEEPROM()"), ("void writeEEPROM()", "bool canWriteWitchOS()")):
        corpo = core[core.index(fn):core.index(prox)]
        assert "# if OSCR_DUMPER" in corpo and "    cartOn();" in corpo and "    cartOff();" in corpo, fn   # o upstream gravava com os pinos soltos
    corpo = core[core.index("void writeEEPROM()"):core.index("bool canWriteWitchOS()")]
    assert "if (++tries > 300) OSCR::UI::fatalError(FS(OSCR::Strings::Errors::TimedOut));" in corpo
    assert corpo.index("return;") < corpo.index("OSCR::UI::printSync(FS(OSCR::Strings::Status::Verifying));")   # a conferência relê o arquivo: é do PC


def test_tamanhos_iguais_aos_do_nucleo():
    """A tabela de WsCore.h é o `switch (romSize)` do `getCartInfo` (casos comentados de fora)."""
    core = CORE.read_text()
    corpo = core[core.index("switch (romSize)"):core.index("switch (sramSize)")]
    nucleo = {int(b, 16): int(m) for b, m in re.findall(r"^\s*case (0x0[0-9]):\s*cartSize = 131072 \* (\d+);", corpo, re.M)}
    assert nucleo == {1: 2, 2: 4, 3: 8, 4: 16, 6: 32, 8: 64, 9: 128}
    h = WSCORE.read_text()
    meu = {int(b, 16): int(m) for b, m in re.findall(r"case (0x0[0-9]): return 131072UL \* (\d+);", h)}
    assert meu == nucleo


def test_saves_do_nucleo():
    """Os tamanhos de save (Kbit) do `switch (sramSize)`: SRAM 64 a 4096, EEPROM 1, 8 e 16; bytes = Kbit << 7."""
    core = CORE.read_text()
    corpo = core[core.index("switch (sramSize)"):core.index("if (saveType == 2)")]
    pares = re.findall(r"saveType = (\d);\s*sramSize = (\d+);", corpo)
    assert {(int(t), int(k)) for t, k in pares} == {(0, 0), (1, 64), (1, 256), (1, 1024), (1, 2048), (1, 4096), (2, 1), (2, 16), (2, 8)}
    assert "uint32_t bank_size = (sramSize << 7);" in core and "uint32_t eepromSize = (sramSize << 7);" in core


def test_base_de_jogos():
    recs = json.loads((ROOT / "database/oscr/json/ws.json").read_text())["records"]
    assert len(recs) > 400 and all(re.fullmatch(r"[0-9A-F]{8}", r["crc32"]) for r in recs)
