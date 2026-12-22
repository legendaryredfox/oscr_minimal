# SPDX-License-Identifier: GPL-3.0-or-later
"""Comandos rom-rename, rom-cover, db-add e db-remove (F-22, D326): nome do arquivo, capa e base do usuário. Não abrem o dispositivo."""
from __future__ import annotations

import zlib
from pathlib import Path

from .. import romfiles as RF
from .. import userdb as UD
from .common import load_db
from .errors import CliError, EXIT_ERROR, EXIT_REFUSED, EXIT_USAGE
from .messages import tr
from .output import emit


def _error(e: RF.FileError) -> CliError:
    return CliError(e.code, tr("romfile." + e.code, **e.params), EXIT_USAGE if e.code == "bad_name" else EXIT_ERROR)


def _name(args, rom: Path, data: bytes) -> tuple[str, str]:
    """(nome do jogo, arquivo da base; "" se o nome veio de --name)."""
    if args.name is not None:
        return args.name, ""
    m = RF.find_game(load_db(args, required=True), data, rom.suffix)
    if m is None:
        raise CliError("game_not_found", tr("romfile.not_in_db", crc=f"{zlib.crc32(data):08X}"), EXIT_ERROR, tr("romfile.not_in_db.hint"))
    return m.entry.name, m.entry.source


def cmd_rom_rename(args) -> int:
    rom = Path(args.input)
    name, source = _name(args, rom, rom.read_bytes())
    try:
        plan = RF.plan_rename(rom, name)
    except RF.FileError as e:
        raise _error(e) from e
    if not args.dry_run:
        RF.rename(plan)
    out = plan.moves[0][1] if plan.moves else rom
    lines = [tr("romfile.would_rename" if args.dry_run else "romfile.renamed", old=a.name, new=b.name) for a, b in plan.moves] or [tr("romfile.same_name", name=rom.name)]
    if plan.shared:
        lines.append(tr("romfile.shared"))
    emit(args, {"input": str(rom), "output": str(out), "name": name, "source": source or None, "dry_run": args.dry_run, "shared_name": plan.shared,
                "renamed": [{"from": str(a), "to": str(b)} for a, b in plan.moves]}, lines)
    return 0


def cmd_rom_cover(args) -> int:
    rom = Path(args.input)
    data = rom.read_bytes()
    now = RF.covers(rom)
    if not args.download and args.image is None:
        emit(args, {"input": str(rom), "cover": str(now[0]) if now else None}, [tr("romfile.cover_is", path=now[0]) if now else tr("romfile.no_cover")])
        return 0
    if args.download and args.image is not None:
        raise CliError("usage", tr("romfile.cover_one"), EXIT_USAGE)
    if now and not args.yes:
        raise CliError("refused", tr("romfile.has_cover", path=now[0]), EXIT_REFUSED, tr("romfile.has_cover.hint"))
    url = name = None
    try:
        if args.image is not None:
            image = Path(args.image).read_bytes()
        else:
            name, source = _name(args, rom, data)
            repos = RF.cover_repos(data, rom.suffix, source)
            if not repos:
                raise CliError("cover_not_found", tr("romfile.cover_system"), EXIT_ERROR)
            try:
                found = RF.find_cover(repos, name, RF.http_get)
            except OSError as e:
                raise CliError("network", tr("romfile.network", error=e), EXIT_ERROR) from e
            if found is None:
                raise CliError("cover_not_found", tr("romfile.cover_not_found", name=name), EXIT_ERROR, tr("romfile.cover_not_found.hint"))
            url, image = found
        out = RF.save_cover(rom, image)
    except RF.FileError as e:
        raise _error(e) from e
    emit(args, {"input": str(rom), "cover": str(out), "bytes": len(image), "name": name, "url": url, "replaced": bool(now)},
         [tr("romfile.cover_saved", path=out)] + ([url] if url else []))
    return 0


def _user_db(action):
    try:
        return action()
    except ValueError as e:
        raise CliError("database", str(e), EXIT_ERROR) from e


def cmd_db_add(args) -> int:
    data = Path(args.input).read_bytes()
    name = args.name.strip()
    if not name or any(ord(c) < 0x20 or ord(c) == 0x7F for c in name):
        raise CliError("bad_name", tr("romfile.bad_name", name=args.name), EXIT_USAGE)
    p = UD.path()
    replaced = _user_db(lambda: UD.add(p, name, data))
    crc = f"{zlib.crc32(data):08X}"
    emit(args, {"database": str(p), "name": name, "crc32": crc, "size": len(data), "replaced": replaced}, [tr("userdb.added", name=name, crc=crc, path=p)])
    return 0


def cmd_db_remove(args) -> int:
    crc = zlib.crc32(Path(args.input).read_bytes())
    p = UD.path()
    name = _user_db(lambda: UD.remove(p, crc))
    if name is None:
        raise CliError("game_not_found", tr("userdb.not_there", crc=f"{crc:08X}", path=p), EXIT_ERROR)
    emit(args, {"database": str(p), "name": name, "crc32": f"{crc:08X}"}, [tr("userdb.removed", name=name, crc=f"{crc:08X}", path=p)])
    return 0
