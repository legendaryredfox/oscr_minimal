# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando rom-header: mostra e edita o cabeçalho de um arquivo de ROM (F-22, D325). Não abre o dispositivo."""
from __future__ import annotations

import zlib
from pathlib import Path

from .. import romheader as RH
from .errors import CliError, EXIT_ERROR, EXIT_USAGE
from .messages import tr
from .output import emit

_BAD_FILE = ("no_header", "checksum_size", "nes_size")         # o problema está no arquivo, não no pedido


def _error(e: RH.HeaderError) -> CliError:
    bad = e.code in _BAD_FILE
    return CliError("bad_header" if bad else "usage", tr("romhdr." + e.code, **e.params), EXIT_ERROR if bad else EXIT_USAGE, reason=e.code)


def _changes(items: list[str]) -> dict[str, str]:
    out = {}
    for item in items:
        key, eq, value = item.partition("=")
        if not eq or not key.strip():
            raise CliError("usage", tr("romhdr.syntax", arg=item), EXIT_USAGE, reason="syntax")
        out[key.strip().lower()] = value
    return out


def cmd_romheader(args) -> int:
    src = Path(args.input)
    data = src.read_bytes()
    changes = _changes(args.field or [])
    try:
        system, before = RH.read(data, args.system)
        edit = bool(changes) or args.output is not None         # só -o: refaz os checksums
        result = RH.write(data, changes, system) if edit else data
        fields = RH.read(result, system)[1]
        sums = RH.checksums(result, system)
    except RH.HeaderError as e:
        raise _error(e) from e
    obj = {"input": str(src), "system": system, "fields": {f.key: f.value for f in fields},
           "checksums": [{"name": c.key, "stored": f"{c.stored:0{c.digits}X}", "computed": None if c.computed is None else f"{c.computed:0{c.digits}X}", "ok": c.ok} for c in sums]}
    lines = [f"{src}  [{system}]"] + [f"  {f.key:<15} {f.value}  ({tr('romhdr.f.' + f.key)})" for f in fields]
    for c in sums:
        name = tr("romhdr.sum." + c.key)
        stored, computed = f"{c.stored:0{c.digits}X}", "?" if c.computed is None else f"{c.computed:0{c.digits}X}"
        lines.append("  " + (tr("romhdr.sum_ok", name=name, value=stored) if c.ok else tr("romhdr.sum_bad", name=name, stored=stored, computed=computed)))
    if edit:
        out = Path(args.output) if args.output else src.with_name(f"{src.stem}_header{src.suffix}")
        if out.exists() and out.samefile(src):
            raise CliError("usage", tr("romhdr.same_file"), EXIT_USAGE, reason="same_file")
        old = {f.key: f.value for f in before}
        changed = [f.key for f in fields if old.get(f.key) != f.value]
        out.write_bytes(result)
        crc = f"{zlib.crc32(result):08X}"
        obj.update(output=str(out), bytes=len(result), crc32=crc, changed=changed)
        lines += [tr("romhdr.done", out=out, n=len(result), crc=crc), tr("romhdr.crc_note")]
    emit(args, obj, lines)
    return 0
