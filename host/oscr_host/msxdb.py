# SPDX-License-Identifier: GPL-3.0-or-later
"""MSX (D260): a base de jogos do projeto (`database/oscr/json/msx.json`, do oscr-databases) no lugar do "Select Cart" do OSCR.

No OSCR o menu do MSX escolhe o jogo na base do cartão SD e copia dela o mapper e os índices da ROM e da SRAM. Aqui o firmware não tem SD:
o PC procura o jogo pelo nome e preenche `--mapper`, `--prg` (KB de ROM) e `--ram` (KB de SRAM). A base não traz CRC32: a busca é só pelo nome.
Os tamanhos seguem firmware/oscr/include/dumper/MsxCore.h (D230): R-Type lê 384 KB (o índice 7 da base é 512); PAC sem ROM fica com 0 KB de ROM
(só o save); Koei com o índice 3 de SRAM (16 KB) vira 32, o que o núcleo lê. Espelho de gui/shared/.../MsxGames.kt e de Msx.kt."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import database as DB

ROM_KB = (0, 8, 16, 32, 64, 128, 256, 512, 1024)   # tabela `romSizes` do núcleo MSX.cpp (o campo `size` da base é o índice)
RAM_KB = (0, 2, 8, 16, 32)                         # tabela `ramSizes` (o campo `ram` da base é o índice)
R_TYPE, KOEI = 12, 7
SOURCE = "msx.json"


@dataclass(frozen=True)
class Game:
    name: str
    mapper: int
    size_index: int
    ram_index: int

    @property
    def rom_kb(self) -> int:
        return 384 if self.mapper == R_TYPE else ROM_KB[self.size_index]

    @property
    def ram_kb(self) -> int:
        kb = RAM_KB[self.ram_index]
        return 32 if self.mapper == KOEI and kb == 16 else kb


_cache: dict[str, list[Game]] = {}


def load_games(path: Optional[Path] = None) -> list[Game]:
    """Registros de `database/oscr/json/msx.json` na ordem da base. Registro sem mapper ou com índice fora das tabelas fica de fora."""
    p = Path(path) if path else DB.BUILTIN_DIR / "json" / SOURCE
    key = str(p)
    if key in _cache:
        return _cache[key]
    out: list[Game] = []
    try:
        for r in json.loads(p.read_text(encoding="utf-8")).get("records", []):
            try:
                m, s, ram = int(r["mapper"]), int(r["size"]), int(r.get("ram", 0))
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= m <= 14 and 0 <= s < len(ROM_KB) and 0 <= ram < len(RAM_KB):
                out.append(Game(str(r.get("name", "")), m, s, ram))
    except (OSError, ValueError, AttributeError):
        out = []
    _cache[key] = out
    return out


def search(query: str, limit: int = 20, path: Optional[Path] = None) -> list[Game]:
    """Jogos cujo nome contém todas as palavras de `query` (sem diferenciar maiúsculas)."""
    words = query.lower().split()
    out = [g for g in load_games(path) if words and all(w in g.name.lower() for w in words)]
    return out[:limit]


def pick(query: str, path: Optional[Path] = None) -> tuple[Optional[Game], list[Game]]:
    """O de nome igual, senão o único que combina: (jogo, []) ou (None, um candidato por combinação de mapper, ROM e SRAM)."""
    found = search(query, 10_000, path)
    exact = [g for g in found if g.name.lower() == query.strip().lower()]
    found = exact or found
    uniq: dict[tuple[int, int, int], Game] = {}
    for g in found:
        uniq.setdefault((g.mapper, g.rom_kb, g.ram_kb), g)
    if len(uniq) == 1:
        return next(iter(uniq.values())), []
    return None, list(uniq.values())
