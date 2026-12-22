# SPDX-License-Identifier: GPL-3.0-or-later
"""Base de dados do usuário (F-22, D326): os jogos que ele mesmo acrescenta, como uma ROM editada, que o No-Intro não tem.

Um arquivo só, no formato Logiqx (.dat), que database.py e os outros programas já leem. As duas CLIs e a GUI usam o mesmo arquivo, e ele é
carregado antes da base do projeto: o nome que o usuário deu vence. Espelho de gui/shared/.../UserDb.kt (os mesmos bytes)."""
from __future__ import annotations

import os
import sys
import zlib
from pathlib import Path
from typing import Optional

from . import database as DB

FILE_NAME = "my-games.dat"


def path() -> Path:
    """OSCR_USER_DB, ou a pasta de dados do usuário no sistema."""
    given = os.environ.get("OSCR_USER_DB")
    if given:
        return Path(given).expanduser()
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / "oscr_minimal" / FILE_NAME


def entries(p: Path) -> list[DB.Entry]:
    """Levanta ValueError se o arquivo existe e não é XML válido: assim ele nunca é regravado por cima."""
    return DB.parse_file(p) if p.exists() else []


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render(items: list[DB.Entry]) -> str:
    rows = "".join(f'\t<game name="{_esc(e.name)}"><rom name="{_esc(e.name)}" size="{e.size}" crc="{e.crc:08X}"/></game>\n' for e in items)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<datafile>\n\t<header><name>oscr_minimal</name></header>\n{rows}</datafile>\n'


def _save(p: Path, items: list[DB.Entry]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(render(items).encode("utf-8"))
    os.replace(tmp, p)                                          # troca de uma vez: uma queda no meio não estraga a base


def add(p: Path, name: str, data: bytes) -> bool:
    """Acrescenta a ROM, ou troca o nome da que tem o mesmo CRC32. True se trocou."""
    items, crc = entries(p), zlib.crc32(data)
    kept = [e for e in items if e.crc != crc]
    _save(p, kept + [DB.Entry(name=name, crc=crc, size=len(data))])
    return len(kept) != len(items)


def remove(p: Path, crc: int) -> Optional[str]:
    """Tira a ROM da base do usuário. Devolve o nome que ela tinha, ou None se não estava."""
    items = entries(p)
    gone = [e for e in items if e.crc == crc]
    if gone:
        _save(p, [e for e in items if e.crc != crc])
    return gone[0].name if gone else None
