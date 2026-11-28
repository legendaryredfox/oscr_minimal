# SPDX-License-Identifier: GPL-3.0-or-later
"""MSX (F-20, D230): sistema 31 no protocolo, na CLI e fora da lista de planejados.
As regras puras do firmware (faixa de cada mapper, tamanhos de ROM e de SRAM) estão em firmware/oscr/pc-tests/test_msx.cpp."""
from __future__ import annotations

import pathlib
import re

import pytest

from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]


def test_id_e_extensao():
    assert P.SYSTEMS["msx"] == (31, ".rom")
    assert P.SYSTEM_BY_ID[31] == "msx"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_cabe_na_mascara_de_64_bits():
    assert max(v[0] for k, v in P.SYSTEMS.items() if k != "mock") <= 63   # máscara `systems()` de 64 bits desde a D232


def test_saiu_dos_planejados():
    assert "msx" not in {k for k, _ in PLANNED}
    assert "msx" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["msx"] == ["mapper", "prg", "ram"]


def test_cli_aceita_mapper_rom_e_save():
    a = build_parser().parse_args(["dump", "-s", "msx", "--mapper", "2", "--prg", "256"])
    assert a.system == "msx" and a.mapper == 2 and a.prg == 256
    b = build_parser().parse_args(["save-read", "-s", "msx", "--mapper", "1", "--ram", "8"])
    assert b.system == "msx" and b.mapper == 1 and b.ram == 8


def test_id_igual_ao_do_firmware():
    h = (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text()
    assert re.search(r"SYS_MSX = 31\b", h)


def test_tabela_igual_a_do_oscr_legado():
    """A faixa de cada mapper em MsxCore.h é a `msxmapsize[]` do OSCR legado (o firmware novo a lê do cartão SD)."""
    src = ROOT / "vendor/oscr/legacy/Cart_Reader/MSX.ino"
    if not src.exists():
        pytest.skip("vendor/oscr fora do git: clone o upstream para conferir")
    ino = src.read_text(errors="replace")
    bloco = ino[ino.index("msxmapsize[] = {"):]
    bloco = bloco[:bloco.index("};")]
    legado = [tuple(int(x) for x in m.groups()) for m in re.finditer(r"^\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),", bloco, re.M)]
    h = (ROOT / "firmware/oscr/include/dumper/MsxCore.h").read_text()
    fork = [(int(m.group(5)), int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))
            for m in re.finditer(r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\},\s*//\s*(\d+)", h)]
    assert len(legado) == 15 and fork == legado


# Busca do jogo pela base do projeto (D260)
import json as _json  # noqa: E402
import pathlib as _pathlib  # noqa: E402

from oscr_host import msxdb as MSXDB  # noqa: E402
from oscr_host.cli import common as _common  # noqa: E402
from oscr_host.cli.errors import CliError as _CliError  # noqa: E402

_ROOT = _pathlib.Path(__file__).parents[2]
# Faixas de MsxCore.h (`range`), em KB: ROM aceita e SRAM aceita (D230)
_ROM = {0: (8, 16, 32, 64), 1: (64, 128, 256, 512), 2: (64, 128, 256, 512, 1024), 3: (64,), 4: (128,), 5: (1024,), 6: (64,), 7: (256, 512, 1024),
        8: (64, 128, 256, 512, 1024), 9: (128, 256, 512, 1024), 10: (64,), 11: (64,), 12: (384,), 13: (128,), 14: (16, 32)}
_RAM = {1: (2, 8), 2: (2, 8), 4: (8,), 5: (16,), 7: (8, 32), 11: (8,)}


def test_base_msx_carrega_tudo():
    recs = _json.loads((_ROOT / "database/oscr/json/msx.json").read_text())["records"]
    assert len(MSXDB.load_games()) == len(recs) == 726


def test_tamanhos_pelas_regras_do_firmware():
    by = {g.name: g for g in MSXDB.load_games()}
    assert (by["R-Type"].rom_kb, by["Hal Note"].rom_kb, by["Hal Note"].ram_kb) == (384, 1024, 16)
    assert by["PAC"].rom_kb == 0 and by["PAC"].ram_kb == 8                    # PAC: só SRAM
    for g in MSXDB.load_games():                                              # o que a base pede, o firmware aceita
        assert g.rom_kb == 0 and g.mapper == 11 or g.rom_kb in _ROM[g.mapper], g
        assert g.ram_kb == 0 or g.ram_kb in _RAM.get(g.mapper, ()), g


def test_busca_e_escolha_msx():
    assert [g.name for g in MSXDB.search("hal note")] == ["Hal Note"]
    assert MSXDB.search("  ") == []
    g, c = MSXDB.pick("HAL NOTE")
    assert g.mapper == 5 and c == []
    g, c = MSXDB.pick("zzzz-nao-existe")
    assert g is None and c == []
    g, c = MSXDB.pick("a")
    assert g is None and len(c) > 1 and len({(x.mapper, x.rom_kb, x.ram_kb) for x in c}) == len(c)


def test_cli_msx_game():
    assert _common.msx_game("Hal Note").ram_kb == 16
    for q, kind in (("zzzz-nao-existe", "game_not_found"), ("a", "game_ambiguous")):
        try:
            _common.msx_game(q)
        except _CliError as e:
            assert e.kind == kind
        else:
            raise AssertionError(q)
