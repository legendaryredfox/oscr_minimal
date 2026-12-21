# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando dump (ROM), com a leitura raw do NES."""
from __future__ import annotations

import sys
import zlib

from .. import database as DB
from .. import autodetect as AUTO
from .. import c64db as C64DB
from .. import msxdb as MSXDB
from .. import intvdb as INTVDB
from .. import gba369 as G369
from .. import gba_db as GBADB
from .. import gbmem as GBM
from .. import n64 as N64
from .. import protocol as P
from ..client import TimeoutError_
from ..verify import detect_suspect, gba_save_hint, verify_rom
from . import common
from .common import game_options, load_db, system_id
from .messages import tr
from .errors import CliError, EXIT_ERROR, EXIT_NO_CART as P_EXIT_NO_CART, EXIT_USAGE
from .output import diff_summary, emit, out_path, progress, safe_name, save_result


def cmd_dump(args) -> int:
    auto = args.system == "auto"
    if auto and args.game:
        raise CliError("usage", tr("auto.needs_system"), EXIT_USAGE)
    sid = 0 if auto else system_id(args.system)
    c64 = bool(args.game) and sid == P.SYSTEMS["c64"][0]
    msx = bool(args.game) and sid == P.SYSTEMS["msx"][0]
    intv = bool(args.game) and sid == P.SYSTEMS["intellivision"][0]
    db = load_db(args, required=bool(args.game) and not (c64 or msx or intv))    # C64, MSX e Intellivision usam a base do projeto, sempre embutida (D258, D260, D265)
    if intv:
        g = common.intv_game(args.game)
        args.mapper = args.mapper or g.mapper
        args.prg = args.prg or g.kb
        if not args.json:
            print(tr("c64.game_base", name=g.name, mapper=g.mapper, kb=g.kb, source=INTVDB.SOURCE), file=sys.stderr)
            if g.rounded:
                print(tr("c64.game_rounded", base=g.base_kb, kb=g.kb), file=sys.stderr)
    elif msx:
        g = common.msx_game(args.game)
        if not g.rom_kb:
            raise CliError("usage", tr("msx.game_no_rom", name=g.name), EXIT_USAGE)
        args.mapper = args.mapper or g.mapper
        args.prg = args.prg or g.rom_kb
        if not args.json:
            print(tr("msx.game_base", name=g.name, mapper=g.mapper, rom=g.rom_kb, ram=g.ram_kb, source=MSXDB.SOURCE), file=sys.stderr)
    elif c64:
        g = common.c64_game(args.game)
        args.mapper = args.mapper or g.mapper
        args.prg = args.prg or g.kb
        if not args.json:
            print(tr("c64.game_base", name=g.name, mapper=g.mapper, kb=g.kb, source=C64DB.SOURCE), file=sys.stderr)
            if g.rounded:
                print(tr("c64.game_rounded", base=C64DB.SIZES_KB[g.size_index], kb=g.kb), file=sys.stderr)
    elif args.game:
        if sid not in DB.NES_SYSTEMS:
            raise CliError("usage", tr("dump.game_only_nes"), EXIT_USAGE)
        g = game_options(db, args.game)
        o = g.nes_options()
        args.mapper = args.mapper or o["mapper"]
        args.prg = args.prg or o["prg"]
        args.chr = args.chr or o["chr"]
        if not args.json:
            print(tr("dump.game_base", name=g.name, mapper=o["mapper"], prg=o["prg"], chr=o["chr"], source=g.source), file=sys.stderr)
    c, t, info = common.connect(args)
    if auto:                                              # P5 (D160): descobre o sistema só com leituras
        found = AUTO.autodetect(c, AUTO.candidates(info.get("systems"), args.board))
        if not found:
            t.close()
            raise CliError("no_cartridge", tr("auto.none"), P_EXIT_NO_CART)
        args.system, sid = found[0], P.SYSTEMS[found[0]][0]
        if not args.json:
            print(tr("auto.found", system=args.system), file=sys.stderr)
            if found[1]["status"] != 0:                   # candidato fraco (H-11)
                print(tr("auto.weak"), file=sys.stderr)
    title = ""
    pre_status = None                                     # H-8: status do DETECT antes da leitura, só quando pede aviso
    acc = getattr(args, "accessory", None)
    if acc:
        common.snes_type_code(args)                       # valida (só no SNES, ROM só do Sufami Turbo) antes de falar com o cartucho
    if args.system == "n64":                              # o tamanho vem da base (CRC1 do cabeçalho) ou de --prg (em MB); D158
        try:
            args.prg, title = _n64_size(c, args)
        except CliError:
            t.close()
            raise
    else:                                                 # sem -o: nome do arquivo pelo título do cartucho; H-8: o status avisa se o cartucho não parece do sistema pedido
        try:
            r = c.detect(sid, args.mapper if sid in (33, 34) else 0, 0, common.snes_type_code(args))   # GB Smart: o título do jogo pedido
        except (P.DeviceError, P.ProtocolError, TimeoutError_):
            r = {}
        if not args.output:
            title = r.get("name", "")
        if not (acc or sid == 6 and args.mapper) and detect_suspect(r.get("status", 0)):   # Sufami Turbo e acessórios do GB não têm o cabeçalho do sistema
            pre_status = r["status"]
    if getattr(args, "split", False) and not (sid == GBM.SID and args.mapper == GBM.MAPPER_ROM):
        t.close()
        raise CliError("usage", tr("gbmem.split_only"), EXIT_USAGE)
    if getattr(args, "raw", False) and sid not in DB.NES_SYSTEMS:
        t.close()
        raise CliError("usage", tr("dump.raw_only_nes"), EXIT_USAGE)
    if getattr(args, "block369", None) is not None:                         # GBA 369-in-1: "Read 256MB" e "Read Offset" do OSCR (F-18, D174); --prg é o tamanho em MB
        bad = "gba369.only_gba" if sid != 5 else G369.error(args.block369, args.prg)
        if bad:
            t.close()
            raise CliError("usage", tr(bad), EXIT_USAGE)
        args.mapper = G369.code(args.block369)
    try:
        chr_kb = common.snes_type_code(args) or (0 if args.system == "snes" else args.chr)       # SNES: o 3º campo é o tipo forçado (F-2), nunca CHR
        common.set_size_hint(c, args, sid, "rom", args.mapper, args.prg, chr_kb)
        res = c.dump_rom(sid, args.block, progress("rom", args.progress), args.mapper, args.prg, chr_kb)
        res2 = c.dump_rom(sid, args.block, progress("rom 2", args.progress), args.mapper, args.prg, chr_kb) if getattr(args, "twice", False) else None
    finally:
        t.close()
    ext = P.snes_acc_ext(acc) if acc else P.SYSTEMS[args.system][1]      # acessórios do SNES: extensão de cada um (Sufami Turbo: a do OSCR)
    gb_acc = sid == 6 and bool(args.mapper)                # F-17 (D186): acessório do Game Boy (Pelican, Mega Memory...), sem cabeçalho de jogo
    gbs_game = sid == 33 and args.mapper != 0xFF          # D249: um jogo do GB Smart é uma ROM de GB comum (a flash inteira não)
    if (sid == 6 and not gb_acc or gbs_game) and len(res.data) > 0x143 and res.data[0x143] & 0x80:
        ext = ".gbc"                                      # cabeçalho com a flag de Game Boy Color
    if res2 is not None and res2.data != res.data:
        _twice_mismatch(args, res, res2, ext, safe_name(title, f"rom_{args.system}"))
    chk = verify_rom(6 if gbs_game else sid, res.data) if not (acc or gb_acc) else verify_rom(0, b"")      # o cabeçalho do Sufami Turbo não é o do SNES
    notes = []
    extra: dict = {"checksum": chk.status}
    if pre_status is not None:                            # H-8: o arquivo sai igual (pirata sem cabeçalho padrão também cai aqui), mas avisado
        extra["detect_status"] = pre_status
        notes.append(tr("dump.not_detected", system=args.system, status=tr(f"detect.status.{pre_status}").split(" (")[0]))
    if res2 is not None:
        extra["twice"] = True
        notes.append(tr("dump.twice_ok", crc=f"{res.crc32:08X}"))
    if chk.status != "na":
        notes.append((tr("dump.warning") if chk.status == "mismatch" else "") + str(chk))
    if db is not None:
        m = db.identify(sid, res.data)
        extra["game"] = m.to_dict() if m else None
        if m:
            title = m.entry.name
            notes.append(tr("dump.game_more" if m.others else "dump.game", name=m.entry.name, source=m.entry.source, how=m.how, others=m.others))
        else:
            notes.append(tr("dump.game_missing", n=len(db)))
    if sid == 5 and getattr(args, "block369", None) is None:                # o 369-in-1 tem vários jogos: sem tipo de save pela base nem pela ROM
        known = GBADB.lookup(res.data)                    # P2 (D160): o SHA-1 do cabeçalho acha o save na base do FlashGBX; a cadeia da biblioteca de save fica de reserva
        if known:
            extra["gba_save_type"] = known.save_type
            extra["gba_save_db"] = known.to_dict()
            notes.append(tr("gba.save_db", name=known.name, label=GBADB.SAVE_LABEL.get(known.save_type, "?"), code=known.save_type, size=known.save_size))
        hint = None if known else gba_save_hint(res.data)
        if known:
            pass
        elif hint:
            code, label, tag = hint
            extra["gba_save_type"] = code
            more = tr("gba.save_hint.eeprom_more") if code == 2 else ""
            notes.append(tr("gba.save_hint", tag=tag, label=tr("gba.label.eeprom") if code == 2 else label, code=code, more=more))
        else:
            notes.append(tr("gba.save_none"))
    if sid == GBM.SID:                                    # D250: lista de jogos, branco e mapeamento, no PC (formato do FlashGBX)
        ext = ".map" if args.mapper == GBM.MAPPER_MAP else ".gb"
        _gbmem_notes(args, res.data, ext, safe_name(title, f"rom_{args.system}"), extra, notes)
    if getattr(args, "raw", False):
        return _save_nes_raw(args, res, safe_name(title, f"rom_{args.system}"), extra, notes)
    return save_result(args, res, ext, safe_name(title, f"rom_{args.system}"), extra, notes)


def _n64_size(c, args) -> tuple[int, str]:
    """Tamanho da ROM do N64 em MB e o título: --prg vale sempre; senão o CRC1 do cabeçalho na base do projeto."""
    r = N64.enrich_detect(c.detect(11))
    info = r.get("n64") or {}
    title = r.get("name", "") if info.get("found") else ""
    mb = args.prg
    if not mb:
        mb = info.get("rom_mb", 0) if info.get("found") else 0
        if not mb:
            raise CliError("usage", tr("n64.need_size", crc1=info.get("crc1") or "?", sizes=", ".join(str(x) for x in N64.COMMON_MB)), EXIT_USAGE)
        if info.get("ambiguous") and not args.json:
            print(tr("n64.ambiguous", n=info["others"] + 1), file=sys.stderr)
    if not N64.size_valid(mb):
        raise CliError("usage", tr("n64.size_range", lo=N64.MIN_MB, hi=N64.MAX_MB), EXIT_USAGE)
    return mb, title


def _save_nes_raw(args, res, default: str, extra: dict, notes: list[str]) -> int:
    """NES/Famicom com --raw: grava PRG e CHR em arquivos separados (.prg e .chr), sem o cabeçalho iNES — a leitura "raw" do OSCR.
    O firmware já devolve o iNES; o PC só corta (o cabeçalho sintético tem 16 bytes, sem trainer)."""
    d = res.data
    if len(d) < 16 or d[:4] != b"NES\x1a":
        raise CliError("usage", tr("dump.raw_no_header"), EXIT_ERROR)
    prg_n, chr_n = d[4] * 16384, d[5] * 8192
    if len(d) < 16 + prg_n + chr_n:
        raise CliError("protocol", tr("dump.raw_header_big"), EXIT_ERROR)
    prg, chr_ = d[16:16 + prg_n], d[16 + prg_n:16 + prg_n + chr_n]
    base = out_path(args, ".prg", default)
    base = base.with_suffix("")
    files = {"prg": base.with_suffix(".prg")}
    files["prg"].write_bytes(prg)
    lines = [f"{files['prg']}  PRG {len(prg)} bytes  CRC32 {zlib.crc32(prg):08X}"]
    obj = {"files": {"prg": str(files["prg"])}, "prg_bytes": len(prg), "prg_crc32": f"{zlib.crc32(prg):08X}", "crc32": f"{res.crc32:08X}"}
    if chr_:
        files["chr"] = base.with_suffix(".chr")
        files["chr"].write_bytes(chr_)
        obj["files"]["chr"] = str(files["chr"])
        obj["chr_bytes"], obj["chr_crc32"] = len(chr_), f"{zlib.crc32(chr_):08X}"
        lines.append(f"{files['chr']}  CHR {len(chr_)} bytes  CRC32 {zlib.crc32(chr_):08X}")
    else:
        lines.append(tr("dump.no_chr"))
    lines.append(tr("dump.ines_full", crc=f"{res.crc32:08X}"))
    obj.update(extra)
    emit(args, obj, lines + notes)
    return 0



def _twice_mismatch(args, res, res2, ext: str, default: str) -> None:
    """--twice: as duas leituras diferem. Grava as duas (NOME.leitura1 e NOME.leitura2) para comparar e sai com erro."""
    diff, first = diff_summary(res.data, res2.data)
    base = out_path(args, ext, default)
    f1, f2 = base.with_suffix(f".leitura1{base.suffix}"), base.with_suffix(f".leitura2{base.suffix}")
    f1.write_bytes(res.data)
    f2.write_bytes(res2.data)
    raise CliError("mismatch", tr("dump.mismatch", diff=diff, first=f"{first:#x}", crc1=f"{res.crc32:08X}", crc2=f"{res2.crc32:08X}"), EXIT_ERROR,
                   hint=tr("dump.mismatch.hint"),
                   files=[str(f1), str(f2)], diff_bytes=diff, first_diff=first)


def _gbmem_notes(args, data: bytes, ext: str, default: str, extra: dict, notes: list) -> None:
    """GB Memory Module (D250): o que o OSCR não fazia, a partir da leitura: a ROM em branco, os jogos do menu (e, com --split, um arquivo por jogo)
    ou o conteúdo do mapeamento escondido."""
    if args.mapper == GBM.MAPPER_MAP:
        m = GBM.parse_map(data)
        extra["gbmem_map"] = m
        if m and m.get("blank"):
            notes.append(tr("gbmem.map_blank"))
        elif m:
            notes.append(tr("gbmem.map_line", n=m["num_games"], title=m["title"], stamp=m["timestamp"], kiosk=m["kiosk_id"], writes=m["write_count"]))
        return
    blank = GBM.is_blank(data)
    extra["blank"] = blank
    if blank:
        notes.append(tr("gbmem.blank"))
        extra["games"] = []
        return
    games = GBM.parse_menu(data)
    extra["menu"] = GBM.menu_kind(data)
    extra["games"] = [g.to_dict() for g in games]
    if extra["menu"] is None and games:
        notes.append(tr("gbmem.single", title=games[0].title, size=games[0].size))
    else:
        notes.append(tr("gbmem.games", menu=extra["menu"], n=len(games)))
    base = out_path(args, ext, default)
    files = []
    for g in games:
        if extra["menu"] is not None:
            notes.append(tr("gbmem.game_line", i=g.index, title=g.title, size=g.size, off=g.offset, crc=g.crc32, cut="" if g.complete else tr("gbmem.cut")))
        if getattr(args, "split", False) and g.complete:
            p = base.with_name(f"{base.stem}_{g.index}_{safe_name(g.title, 'jogo')}{'.gbc' if g.cgb else '.gb'}")
            p.write_bytes(GBM.extract(data, g))
            files.append(str(p))
            notes.append(tr("gbmem.split_file", path=p))
    if files:
        extra["split_files"] = files
