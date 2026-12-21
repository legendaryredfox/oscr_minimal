# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando detect."""
from __future__ import annotations

import sys

from .. import protocol as P
from . import common, ui
from .common import system_id
from .. import autodetect as AUTO
from .. import n64 as N64
from .. import gbsmart as GBS
from .messages import tr
from .errors import CliError, EXIT_NO_CART, EXIT_OK, EXIT_USAGE
from .md_chip import md_chip_line, md_flash_chip
from .output import emit


def cmd_detect(args) -> int:
    c, t, info = common.connect(args)
    if args.system == "auto":                              # P5 (D160): descobre o sistema só com leituras e segue como se tivesse sido pedido
        found = AUTO.autodetect(c, AUTO.candidates(info.get("systems"), args.board))
        if not found:
            t.close()
            raise CliError("no_cartridge", tr("auto.none"), EXIT_NO_CART)
        args.system = found[0]
        if not args.json:
            print(tr("auto.found", system=args.system), file=sys.stderr)
            if found[1]["status"] != 0:                   # candidato fraco (H-11)
                print(tr("auto.weak"), file=sys.stderr)
    if args.system == "gbsmart":                           # D249: lista os jogos do Game Menu (um DETECT por índice); o índice escolhido vai no --mapper do dump e do save
        try:
            games = GBS.list_games(lambda sid, n: c.detect(sid, n, 0, 0))
        finally:
            t.close()
        if games is None:
            emit(args, {"ok": False, "system": GBS.SID, "status": GBS.ST_NO_CART, "games": []}, [f"gbsmart: {tr('detect.status.1')}"])
            return EXIT_NO_CART
        lines = [tr("gbs.header", n=len(games))]
        lines += [tr("gbs.line", i=g["index"], title=g["title"] or tr("detect.unknown_title"), rom=g["rom_size"], save=g["save_size"])
                  + ("" if g["header_ok"] else tr("gbs.bad_header")) for g in games]
        lines.append(tr("gbs.hint"))
        emit(args, {"ok": True, "system": GBS.SID, "status": 0, "games": games}, lines)
        return EXIT_OK
    sega = args.system in ("sms", "gg", "sg1000")          # o adaptador (campo mapper) muda a fiação dos barramentos; os outros sistemas ignoram as opções no DETECT
    r = c.detect(system_id(args.system), args.mapper if sega else 0, 0, common.snes_type_code(args))   # SNES: o tipo forçado vai no 3º campo (F-2)
    if args.system == "n64" and r["status"] == 0:
        r = N64.enrich_detect(r)                                # tamanho e save vêm da base pelo CRC1 do cabeçalho (D158)
    flash = None
    if getattr(args, "flash_id", False):
        if args.system != "md":
            t.close()
            raise CliError("usage", tr("detect.flash_id_md_only"), EXIT_USAGE)
        flash = md_flash_chip(c, info)
    status = {k: tr(f"detect.status.{k}") for k in range(6)}
    lines = [f"{P.SYSTEM_BY_ID.get(r['system'], r['system'])}: {status.get(r['status'], r['status'])}"]
    if r["status"] == 0 or (r["status"] == 4 and r["rom_size"]):  # status 4 com tamanho: o firmware leu o cabeçalho (MD sem "SEGA", H-11)
        lines.append(tr("detect.title_line", name=r["name"] or tr("detect.unknown_title"), rom=r["rom_size"], save=r["save_size"]))
    if r.get("n64"):
        n = r["n64"]
        lines.append(tr("n64.game_line", crc1=n["crc1"], gid=n["game_id"]) if n["found"] else tr("n64.unknown_game", crc1=n["crc1"], gid=n["game_id"]))
        if n["found"] and n.get("ambiguous"):
            lines.append(tr("n64.ambiguous", n=n["others"] + 1))
    if getattr(args, "flash_id", False):
        lines.append("  " + md_chip_line(flash))
    obj = {"ok": r["status"] == 0, **r, "status_text": status.get(r["status"], str(r["status"])),
           **({"flash_chip": flash} if getattr(args, "flash_id", False) else {})}
    if not args.json and ui.fancy():                       # terminal: o cartucho desenhado ao lado dos dados
        fields = []
        if r["status"] == 0 or (r["status"] == 4 and r["rom_size"]):
            fields = [(tr("detect.field_title"), r["name"] or tr("detect.unknown_title")), ("ROM", f"{r['rom_size']} bytes"), (tr("detect.field_save"), f"{r['save_size']} bytes")]
        if getattr(args, "flash_id", False):
            fields.append((tr("detect.field_chip"), md_chip_line(flash).split(": ", 1)[-1]))
        name = P.SYSTEM_BY_ID.get(r["system"], str(r["system"]))
        text = f"{name}: {status.get(r['status'], r['status']).split(' (')[0]}"
        art = {"snes": 1, "nes": 2, "famicom": 3, "md": 4, "gba": 5, "gb": 6}.get(name, 1)
        print("\n".join(ui.detect_card(art, text, r["status"] == 0, fields)))
    else:
        emit(args, obj, lines)
    t.close()
    return EXIT_OK if r["status"] == 0 else EXIT_NO_CART

