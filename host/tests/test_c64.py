# SPDX-License-Identifier: GPL-3.0-or-later
"""Commodore 64 (F-20, D257): sistema 36 no protocolo, na CLI e fora da lista de planejados.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_c64.cpp."""
from __future__ import annotations

import json
import pathlib
import re

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/Commodore64.cpp"
HDR = ROOT / "firmware/oscr/include/dumper/C64Core.h"


def test_id_e_extensao():
    assert P.SYSTEMS["c64"] == (36, ".bin")
    assert P.SYSTEM_BY_ID[36] == "c64"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "c64" not in {k for k, _ in PLANNED}
    assert "c64" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["c64"] == ["mapper", "prg"]


def test_cli_aceita_mapper_e_tamanho():
    a = build_parser().parse_args(["dump", "-s", "c64", "--mapper", "5", "--prg", "128"])
    assert a.system == "c64" and a.mapper == 5 and a.prg == 128


def test_id_igual_ao_do_firmware():
    h = (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text()
    assert re.search(r"SYS_C64 = 36\b", h)


def test_tabela_de_tamanhos_igual_a_do_nucleo():
    """`romKb` de C64Core.h é a `romSizes` do núcleo Commodore64.cpp do OSCR, na mesma ordem (o índice vai para o núcleo)."""
    core = CORE.read_text()
    bloco = core[core.index("romSizes[] = {"):]
    nucleo = re.findall(r"^\s*(\d+),\s*$", bloco[:bloco.index("};")], re.M)
    assert "{ " + ", ".join(nucleo) + " }" == "{ 4, 8, 12, 16, 20, 32, 64, 128, 256, 512 }"
    assert "{ 4, 8, 12, 16, 20, 32, 64, 128, 256, 512 }" in HDR.read_text()


def test_mappers_iguais_aos_do_readrom():
    """O `switch (mapper)` do `readROM` do núcleo tem os casos 0 a 21, e C64Core.h tem uma linha por mapper."""
    core = CORE.read_text()
    corpo = core[core.index("void readROM()"):core.index("void setMapper()")]
    casos = sorted({int(n) for n in re.findall(r"case (\d+):", corpo)})
    assert casos == list(range(22))
    linhas = re.findall(r"^\s*\d+,\s*// +(\d+) ", HDR.read_text(), re.M)
    assert [int(n) for n in linhas] == list(range(22))


def test_base_cabe_nas_regras():
    """Cada registro da base do OSCR (mapper, índice do tamanho) cabe nas regras do fork, menos os tamanhos que o `readROM` não lê como pedido."""
    recs = json.loads((ROOT / "database/oscr/json/c64.json").read_text())["records"]
    kb = [4, 8, 12, 16, 20, 32, 64, 128, 256, 512]
    fixo = {1: 32, 2: 16, 3: 64, 4: 16, 6: 8, 7: 128, 8: 64, 9: 32, 10: 8, 11: 16, 12: 8, 13: 16, 14: 64, 15: 512, 16: 16, 17: 128, 18: 20, 20: 64, 21: 64}
    fora = []
    for r in recs:
        m, k = r["mapper"], kb[r["size"]]
        ok = (k in (4, 8, 16)) if m == 0 else (32 <= k <= 512) if m == 5 else (k in (32, 64, 128)) if m == 19 else k == fixo[m]
        if not ok:
            fora.append(r["name"])
    assert fora == ["C64-FORTH"]          # 12 KB: o núcleo lê 16 KB com esse índice (D257)


# Busca do jogo pela base do projeto (D258)
from oscr_host import c64db as C64DB  # noqa: E402
from oscr_host.cli import common  # noqa: E402
from oscr_host.cli.errors import CliError  # noqa: E402


def test_base_carrega_todos_os_registros():
    recs = json.loads((ROOT / "database/oscr/json/c64.json").read_text())["records"]
    games = C64DB.load_games()
    assert len(games) == len(recs) == 292
    assert sum(g.crc32 is None for g in games) == sum(r["crc32"] == "0" for r in recs)    # sem CRC32 também entra (busca pelo nome)


def test_tamanho_pelas_regras_do_firmware():
    assert C64DB.SIZES_KB == (4, 8, 12, 16, 20, 32, 64, 128, 256, 512)
    f = [g for g in C64DB.load_games() if g.name == "C64-FORTH"][0]
    assert f.kb == 16 and f.rounded                                   # índice 2 no mapper 0: o núcleo lê 16 KB
    w = [g for g in C64DB.load_games() if g.name == "Wonder Boy"][0]
    assert (w.mapper, w.kb, w.rounded) == (5, 64, False)


def test_busca_e_escolha():
    assert [g.name for g in C64DB.search("wonder boy")] == ["Wonder Boy"]
    assert C64DB.search("") == [] and C64DB.search("zzzz-nao-existe") == []
    g, c = C64DB.pick("wonder BOY")
    assert g.name == "Wonder Boy" and c == []
    g, c = C64DB.pick("zzzz-nao-existe")
    assert g is None and c == []
    g, c = C64DB.pick("a")
    assert g is None and len(c) > 1 and len({(x.mapper, x.kb) for x in c}) == len(c)
    assert C64DB.by_crc(0x83F069BB).name == "Wonder Boy" and C64DB.by_crc(0) is None


def test_cli_c64_game():
    assert common.c64_game("Wonder Boy").mapper == 5
    for q, code in (("zzzz-nao-existe", "game_not_found"), ("a", "game_ambiguous")):
        try:
            common.c64_game(q)
        except CliError as e:
            assert e.kind == code
        else:
            raise AssertionError(q)
