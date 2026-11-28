# SPDX-License-Identifier: GPL-3.0-or-later
"""Mattel Intellivision (D265): a base de jogos do projeto (`database/oscr/json/int.json`, do oscr-databases) no lugar do "Select Cart" do OSCR.

O cartucho não diz mapper nem tamanho: o PC procura o jogo pelo nome e preenche `--mapper` e `--prg` (KB). A base traz o tamanho em KB; o
firmware pede um dos tamanhos que o `readROM` do núcleo lê com o mapper (firmware/oscr/include/dumper/IntvCore.h): o menor que cobre o da base
(ou o maior, se nenhum cobre). Quando muda, o CRC32 do arquivo não bate com o da base (`rounded`). Espelho de gui/shared/.../Intv.kt."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import database as DB

# KB que o `readROM` lê com cada mapper (casos 0 a 9), como IntvCore.h
MAPPER_KB = {0: (8, 12, 16, 24, 32), 1: (16, 24, 32, 48), 2: (16, 24, 32, 48), 3: (48,), 4: (16,), 5: (24, 32), 6: (16,), 7: (16,), 8: (16,), 9: (32,)}
SOURCE = "int.json"


def read_kb(mapper: int, base_kb: int) -> int:
    rom = MAPPER_KB.get(mapper)
    if not rom:
        return 0
    return next((k for k in rom if k >= base_kb), rom[-1])


@dataclass(frozen=True)
class Game:
    name: str
    crc32: Optional[int]
    mapper: int
    base_kb: int

    @property
    def kb(self) -> int:
        return read_kb(self.mapper, self.base_kb)

    @property
    def rounded(self) -> bool:
        return self.kb != self.base_kb


_cache: dict[str, list[Game]] = {}


def load_games(path: Optional[Path] = None) -> list[Game]:
    p = Path(path) if path else DB.BUILTIN_DIR / "json" / SOURCE
    key = str(p)
    if key in _cache:
        return _cache[key]
    out: list[Game] = []
    try:
        for r in json.loads(p.read_text(encoding="utf-8")).get("records", []):
            try:
                m, s = int(r["mapper"]), int(r["size"])
                c = int(str(r.get("crc32", "0")), 16)
            except (KeyError, TypeError, ValueError):
                continue
            if m in MAPPER_KB and s > 0:
                out.append(Game(str(r.get("name", "")), c or None, m, s))
    except (OSError, ValueError, AttributeError):
        out = []
    _cache[key] = out
    return out


def search(query: str, limit: int = 20, path: Optional[Path] = None) -> list[Game]:
    words = query.lower().split()
    out = [g for g in load_games(path) if words and all(w in g.name.lower() for w in words)]
    return out[:limit]


def by_crc(crc: int, path: Optional[Path] = None) -> Optional[Game]:
    return next((g for g in load_games(path) if g.crc32 == crc), None)


def pick(query: str, path: Optional[Path] = None) -> tuple[Optional[Game], list[Game]]:
    """(jogo, []) ou (None, candidatos): vazio = nenhum; mais de um = combinações de mapper e tamanho diferentes."""
    found = search(query, 10_000, path)
    exact = [g for g in found if g.name.lower() == query.strip().lower()]
    found = exact or found
    uniq: dict[tuple[int, int], Game] = {}
    for g in found:
        uniq.setdefault((g.mapper, g.kb), g)
    if len(uniq) == 1:
        return next(iter(uniq.values())), []
    return None, list(uniq.values())
