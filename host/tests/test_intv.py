# SPDX-License-Identifier: GPL-3.0-or-later
"""Mattel Intellivision (F-20, D265): sistema 39 no protocolo, na CLI, fora da lista de planejados, e a busca do jogo na base do projeto.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_intv.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import intvdb as INTVDB
from oscr_host import protocol as P
from oscr_host.cli import cmd_info, common
from oscr_host.cli.errors import CliError
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/Intellivision.cpp"
HDR = ROOT / "firmware/oscr/include/dumper/IntvCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["intellivision"] == (39, ".int")
    assert P.SYSTEM_BY_ID[39] == "intellivision"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "intellivision" not in {k for k, _ in PLANNED}
    assert "intellivision" not in NEEDS_3V3


def test_opcoes_e_cli():
    assert cmd_info.SYSTEM_OPTIONS["intellivision"] == ["mapper", "prg"]
    a = build_parser().parse_args(["dump", "-s", "intellivision", "--mapper", "5", "--prg", "24"])
    assert a.system == "intellivision" and a.mapper == 5 and a.prg == 24


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_INTV = 39\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^intv = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_nucleo_igual_ao_do_fork():
    """A tabela `romSizes` do núcleo é a de IntvCore.h, o `readROM` tem os casos 0 a 9 e o `matchCRC` final fica fora do build do fork."""
    core = CORE.read_text()
    bloco = core[core.index("romSizes[] = {"):]
    assert re.findall(r"^\s*(\d+),\s*$", bloco[:bloco.index("};")], re.M) == ["8", "12", "16", "24", "32", "48"]
    assert "{ 8, 12, 16, 24, 32, 48 }" in HDR.read_text()
    corpo = core[core.index("void readROM()"):core.index("void ecsBank(")]
    assert sorted({int(n) for n in re.findall(r"case (\d+):", corpo)}) == list(range(10))
    assert "# if !OSCR_DUMPER" in corpo and corpo.index("# if !OSCR_DUMPER") < corpo.index("matchCRC")


def test_tamanhos_do_pc_iguais_aos_do_firmware():
    assert INTVDB.MAPPER_KB == {0: (8, 12, 16, 24, 32), 1: (16, 24, 32, 48), 2: (16, 24, 32, 48), 3: (48,), 4: (16,), 5: (24, 32),
                                6: (16,), 7: (16,), 8: (16,), 9: (32,)}
    assert INTVDB.read_kb(0, 48) == 32 and INTVDB.read_kb(9, 44) == 32 and INTVDB.read_kb(0, 2) == 8 and INTVDB.read_kb(10, 8) == 0


def test_base_carrega_e_arredonda():
    recs = json.loads((ROOT / "database/oscr/json/int.json").read_text())["records"]
    games = INTVDB.load_games()
    assert len(games) == len(recs) == 193
    fora = sorted(g.name for g in games if g.rounded)
    # 48 KB no mapper 0 (o núcleo lê até 32), os dois BIOS de 2 KB e o Triple Challenge (a base diz 44 KB; o núcleo lê 32, D265)
    assert len(fora) == 5 and any("Triple Challenge" in n for n in fora) and sum("[BIOS]" in n for n in fora) == 2
    t = INTVDB.by_crc(0xD1D352A0)
    assert t.name == "Tower of Doom (USA)" and (t.mapper, t.kb, t.rounded) == (3, 48, False)


def test_busca_e_escolha():
    g, c = INTVDB.pick("dig dug")
    assert g.name == "Dig Dug (USA)" and (g.mapper, g.kb) == (5, 32) and c == []
    g, c = INTVDB.pick("zzzz-nao-existe")
    assert g is None and c == []
    g, c = INTVDB.pick("pac-man")                   # dois Pac-Man, mesmo mapper e tamanho: um só
    assert g is not None and (g.mapper, g.kb) == (5, 24)
    assert common.intv_game("Centipede").mapper == 6
    for q, code in (("zzzz-nao-existe", "game_not_found"), ("a", "game_ambiguous")):
        try:
            common.intv_game(q)
        except CliError as e:
            assert e.kind == code
        else:
            raise AssertionError(q)
