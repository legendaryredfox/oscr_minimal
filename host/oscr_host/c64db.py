# SPDX-License-Identifier: GPL-3.0-or-later
"""Commodore 64 (D258): a base de jogos do projeto (`database/oscr/json/c64.json`, do oscr-databases) no lugar do "Select Cart" do OSCR.

No OSCR o menu do C64 escolhe o jogo na base do cartão SD e copia dela o mapper e o índice do tamanho (`setCart`). Aqui o firmware não tem
SD: o PC procura o jogo pelo nome e preenche `--mapper` e `--prg` (KB). Os registros sem CRC32 ("0") também entram: a busca é pelo nome.
O tamanho segue as regras de firmware/oscr/include/dumper/C64Core.h (D257): o índice 2 (12 KB) no mapper 0 vira 16 KB, o que o `readROM`
lê com esse índice. Espelho de gui/shared/.../C64Games.kt e de C64.kt."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import database as DB

SIZES_KB = (4, 8, 12, 16, 20, 32, 64, 128, 256, 512)    # tabela `romSizes` do núcleo Commodore64.cpp (o campo `size` da base é o índice)
SOURCE = "c64.json"


@dataclass(frozen=True)
class Game:
    name: str
    crc32: Optional[int]          # None quando a base traz "0"
    mapper: int
    size_index: int

    @property
    def kb(self) -> int:
        return rom_kb(self.mapper, self.size_index)

    @property
    def rounded(self) -> bool:
        """True quando a base diz um tamanho que o `readROM` não lê como pedido (12 KB no mapper 0): o arquivo sai maior e o CRC32 não bate."""
        return self.kb != SIZES_KB[self.size_index]


def rom_kb(mapper: int, size_index: int) -> int:
    kb = SIZES_KB[size_index]
    return 16 if mapper == 0 and kb == 12 else kb


_cache: dict[str, list[Game]] = {}


def load_games(path: Optional[Path] = None) -> list[Game]:
    """Registros de `database/oscr/json/c64.json` na ordem da base. Registro sem mapper ou com índice fora da tabela fica de fora."""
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
            if 0 <= m <= 21 and 0 <= s < len(SIZES_KB):
                out.append(Game(str(r.get("name", "")), c or None, m, s))
    except (OSError, ValueError, AttributeError):
        out = []
    _cache[key] = out
    return out


def search(query: str, limit: int = 20, path: Optional[Path] = None) -> list[Game]:
    """Jogos cujo nome contém todas as palavras de `query` (sem diferenciar maiúsculas), como a busca da base geral."""
    words = query.lower().split()
    out = [g for g in load_games(path) if words and all(w in g.name.lower() for w in words)]
    return out[:limit]


def by_crc(crc: int, path: Optional[Path] = None) -> Optional[Game]:
    return next((g for g in load_games(path) if g.crc32 == crc), None)


def pick(query: str, path: Optional[Path] = None) -> tuple[Optional[Game], list[Game]]:
    """O jogo para preencher mapper e tamanho: o de nome igual, senão o único que combina. Devolve (jogo, []) ou (None, candidatos):
    lista vazia = nenhum; mais de um = combinações de mapper e tamanho diferentes (um por combinação, na ordem da base)."""
    found = search(query, 10_000, path)
    exact = [g for g in found if g.name.lower() == query.strip().lower()]
    found = exact or found
    uniq: dict[tuple[int, int], Game] = {}
    for g in found:
        uniq.setdefault((g.mapper, g.kb), g)
    if len(uniq) == 1:
        return next(iter(uniq.values())), []
    return None, list(uniq.values())
