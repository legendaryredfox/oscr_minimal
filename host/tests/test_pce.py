# SPDX-License-Identifier: GPL-3.0-or-later
"""PC Engine / TurboGrafx-16 (F-20, D267): sistema 40 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo PCEngine.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_pce.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/PCEngine.cpp"
PCE_H = ROOT / "firmware/oscr/include/dumper/PceCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["pce"] == (40, ".pce")
    assert P.SYSTEM_BY_ID[40] == "pce"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "pce" not in {k for k, _ in PLANNED}
    assert "pce" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["pce"] == ["mapper", "prg", "ram"]
    a = build_parser().parse_args(["dump", "-s", "pce", "--mapper", "1"])
    assert a.system == "pce" and a.mapper == 1 and not a.prg     # TurboChip, tamanho pelo núcleo
    a = build_parser().parse_args(["save-read", "-s", "pce", "--mapper", "3", "--ram", "2"])
    assert a.mapper == 3 and a.ram == 2                           # banco 4 do Tennokoe Bank


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_PCE = 40\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())


def test_tamanho_forcado_corrigido_e_sem_matchcrc():
    """O upstream invertia o teste (`romSize == 0`): sem tamanho forçado não detectava nem lia nada (D267)."""
    core = CORE.read_text()
    corpo = core[core.index("void readROM()"):core.index("#ifdef HAS_FLASH\n  void flash_mode()")]
    assert "bool forcedSize = (romSize != 0);" in corpo
    i = corpo.index("bool forcedSize = (romSize != 0);")
    assert "# if OSCR_DUMPER" in corpo[:i]
    j = corpo.index("OSCR::Databases::Standard::matchCRC();")
    assert "# if !OSCR_DUMPER" in corpo[j - 200:j]
    assert "void setMode(uint8_t m)" in core


def test_regras_iguais_as_do_nucleo():
    """Tamanho forçado, bancos e tamanhos detectados de PceCore.h batem com o núcleo."""
    core = CORE.read_text()
    h = PCE_H.read_text()
    assert re.search(r"#define FORCED_SIZE 1024\b", core) and "kForcedKb = 1024" in h
    assert "if (tennokoe_bank_index < 3)" in core and "kBankCount = 4" in h     # bancos 0 a 3
    assert "fileSize != 2 * 1024UL" in core and "kBankBytes = 2048UL" in h
    corpo = core[core.index("void detect_rom_size()"):core.index("void read_bank_ROM(")]
    det = sorted({int(x) for x in re.findall(r"romSize = (\d+);", corpo)})
    tab = sorted(int(x) for x in re.search(r"kTab\[\] = \{ ([\d, ]+) \}", h).group(1).split(","))
    assert det == tab == [16, 32, 128, 256, 384, 512, 768, 1024, 2560]
    # a ordem dos modos é a do enum do núcleo
    enum = core[core.index("enum class Mode"):core.index("};", core.index("enum class Mode"))]
    assert enum.index("HuCard,") < enum.index("TurboChip,") < enum.index("Flash,")
    assert "kModeHuCard = 0" in h and "kModeTurboChip = 1" in h


def test_base_pce_embutida():
    recs = json.loads((ROOT / "database/oscr/json/pce.json").read_text())["records"]
    assert len(recs) > 400
