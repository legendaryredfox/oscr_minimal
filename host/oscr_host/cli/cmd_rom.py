# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando rom-write (gravação de ROM em cartucho de flash)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

from .. import gbvariant as GV
from .. import protocol as P
from .. import romimage as RI
from .. import sneswiring as SW
from . import common
from .common import system_id
from .messages import tr
from .errors import CliError, EXIT_ERROR, EXIT_REFUSED, EXIT_USAGE
from .md_chip import board_limit_bytes, md_chip_line, md_flash_chip
from .output import emit, progress


SNES_ACC_BEGIN_TIMEOUT = 300.0   # SFM: apagar as duas flashes (até 120 s) e conferir 4 MB em branco antes do primeiro ACK
FLASH_BEGIN_TIMEOUT = 600.0      # Mega Drive e GBA (D245): apagar um repro de 4 a 32 MB (setor a setor, ~0,5 a 1 s cada) e conferir em branco o tamanho da ROM leva minutos
CPS3_BEGIN_TIMEOUT = 600.0       # CPS3 (D280): apagar um SIMM de 128 Mbit são 4 bancos, cada um até 240 s no firmware (tempo típico ~30 s por banco)
N64_BEGIN_TIMEOUT = 600.0        # apagar e conferir em branco até 64 MB leva minutos (o apagamento vem antes do primeiro ACK)


def _layout_name(img) -> str:
    if img.layout == RI.SNES_GENERIC:
        return "flash de 8 bits de tipo informado"
    return next((k for k, v in RI.SNES_LAYOUTS.items() if v == img.layout), "?")


def _auto_snes_chip(args, rom: bytes) -> str:
    """Sem --chip no SNES (D317): mede a fiação do cartucho; com a flash vazia, usa o mapeamento do arquivo. Só lê."""
    c, t, _ = common.connect(args)
    try:
        cart = SW.probe(c, progress("detect", args.progress))
    finally:
        t.close()
    wanted = SW.file_wiring(rom)
    found = wanted if cart == SW.BLANK else cart
    if found not in SW.CHIP:
        raise CliError("no_wiring", tr("rom.snes_auto_failed"), EXIT_ERROR)
    chip = SW.CHIP[found]
    if not args.json:
        print(tr("rom.snes_auto_file" if cart == SW.BLANK else "rom.snes_auto_cart", chip=RI.CHIP_LABEL[chip]), file=sys.stderr)
    if wanted and wanted != found:
        print(tr("rom.snes_mismatch", file=wanted, cart=found), file=sys.stderr)
    return chip


def _auto_gb_chip(args, rom: bytes) -> str:
    """Sem --chip no Game Boy (D318): o firmware sonda a flash (só identificação); com ela vazia, o MBC vem do arquivo."""
    c, t, _ = common.connect(args)
    chips = ", ".join(RI.GB_CHIPS)
    try:
        chip, from_file = GV.probe(c, rom)
    except GV.OldFirmware:
        raise CliError("unsupported_firmware", tr("rom.gb_auto_old_fw", chips=chips), EXIT_ERROR, tr("fw.unsupported.hint")) from None
    finally:
        t.close()
    if chip is None:
        raise CliError("no_wiring", tr("rom.gb_auto_failed", chips=chips), EXIT_ERROR)
    if not args.json:
        print(tr("rom.gb_auto_file" if from_file else "rom.gb_auto_cart", chip=RI.CHIP_LABEL[chip]), file=sys.stderr)
    return chip


def begin_timeout_for(system: str, chip: str) -> float:
    """Segundos de espera pelo primeiro ACK do WRITE_ROM: o firmware apaga (e confere em branco) antes dele."""
    if system == "n64":
        return N64_BEGIN_TIMEOUT
    if system == "cps3":
        return CPS3_BEGIN_TIMEOUT
    if system in ("md", "gba", "supercan", "pce", "ws"):
        return FLASH_BEGIN_TIMEOUT
    if chip in RI.SNES_ACCESSORY_CHIPS:
        return SNES_ACC_BEGIN_TIMEOUT
    return 90.0


def cmd_rom_write(args) -> int:
    """Grava uma ROM em cartucho de flash (WRITE_ROM). Apaga o chip: sempre confirma."""
    if args.system not in ("nes", "famicom", "snes", "md", "gba", "gb", "n64", "supercan", "cps3", "pce", "ws", "mock"):
        raise CliError("usage", tr("rom.usage.system"), EXIT_USAGE)
    filled_from = None
    fill_kb = getattr(args, "fill_kb", None)
    try:
        data = Path(args.input).read_bytes()
        chip = args.chip
        snes_chip = chip in RI.SNES_CHIPS
        snes_acc = chip in RI.SNES_ACCESSORY_CHIPS
        if snes_acc and args.system in ("snes", "mock"):     # F-11 (D190): Memory Pack do BS-X, flash e mapeamento do SFM
            img = RI.split_snes_accessory(data, chip)
        elif args.system == "snes" or (args.system == "mock" and snes_chip):       # no simulador (mock) o chip decide
            if chip is None and args.flash_type:                 # flash de 8 bits (P0/P1): só o usuário sabe qual
                raise CliError("usage", tr("rom.usage.snes_chip"), EXIT_USAGE)
            if chip is not None and not snes_chip:
                raise CliError("usage", tr("rom.usage.not_snes", chip=chip), EXIT_USAGE)
            if chip in RI.SNES_GENERIC_CHIPS:
                if not args.flash_type or not args.flash_mb:
                    raise CliError("usage", tr("rom.usage.generic_needs", chip=chip), EXIT_USAGE)
                img = RI.split_snes_generic(data, args.flash_mb, args.flash_type, args.sector_kb, args.buffer)
            else:
                img = RI.split_snes(data, args.capacity, args.layout)
                if chip is None:
                    chip = _auto_snes_chip(args, img.rom)
        elif args.system == "md" or (args.system == "mock" and chip == "md-flash"):
            if chip not in (None, "md-flash"):
                raise CliError("usage", tr("rom.usage.not_md", chip=chip), EXIT_USAGE)
            chip = "md-flash"
            img = RI.split_md(data)
        elif args.system == "gba" or (args.system == "mock" and chip == "gba-flash"):
            if chip not in (None, "gba-flash"):
                raise CliError("usage", tr("rom.usage.not_gba", chip=chip), EXIT_USAGE)
            chip = "gba-flash"
            img = RI.split_gba(data, args.block369)
        elif args.system == "supercan" or (args.system == "mock" and chip == "acan-flash"):    # D277
            if chip not in (None, "acan-flash"):
                raise CliError("usage", tr("rom.usage.not_acan", chip=chip), EXIT_USAGE)
            chip = "acan-flash"
            img = RI.split_acan(data)
        elif args.system == "pce" or (args.system == "mock" and chip == "pce-flash"):          # D305
            if chip not in (None, "pce-flash"):
                raise CliError("usage", tr("rom.usage.not_pce", chip=chip), EXIT_USAGE)
            chip = "pce-flash"
            img = RI.split_pce(data)
        elif args.system == "ws" or (args.system == "mock" and chip == "ww-os"):              # D306: só o sistema do WonderWitch
            if chip not in (None, "ww-os"):
                raise CliError("usage", tr("rom.usage.not_ws", chip=chip), EXIT_USAGE)
            chip = "ww-os"
            img = RI.split_ww(data)
        elif args.system == "cps3" or (args.system == "mock" and chip in RI.CPS3_CHIPS):     # D280: a parte é obrigatória
            if chip not in RI.CPS3_CHIPS:
                raise CliError("usage", tr("rom.usage.cps3_chip", chips=", ".join(RI.CPS3_CHIPS)), EXIT_USAGE)
            img = RI.split_cps3(data)
        elif args.system == "n64" or (args.system == "mock" and (chip == "n64-flash" or chip in RI.N64_ACCESSORY_CHIPS)):
            if chip not in (None, "n64-flash") + RI.N64_ACCESSORY_CHIPS:
                raise CliError("usage", tr("rom.usage.not_n64", chip=chip), EXIT_USAGE)
            chip = chip or "n64-flash"
            img = RI.split_gameshark(data) if chip == "gameshark" else RI.split_xplorer(data) if chip == "xplorer64" else RI.split_n64(data)
        elif args.system == "gb" or (args.system == "mock" and chip in RI.GB_CHIPS):
            if chip is None:
                RI.split_gb(data, "gb-diy-mbc5")                # tamanho inválido: recusa antes de falar com o cartucho
                chip = _auto_gb_chip(args, data)
            if chip not in RI.GB_CHIPS:
                raise CliError("usage", tr("rom.usage.gb_chip", chips=", ".join(RI.GB_CHIPS)), EXIT_USAGE)
            img = RI.split_gb(data, chip)
        elif snes_chip or snes_acc or chip in ("md-flash", "gba-flash", "n64-flash", "acan-flash", "pce-flash", "ww-os") or chip in RI.N64_ACCESSORY_CHIPS or chip in RI.GB_CHIPS or chip in RI.CPS3_CHIPS:
            raise CliError("usage", tr("rom.usage.chip_other_system", chip=chip), EXIT_USAGE)
        else:
            img = RI.split_image(data, chip or "nesmaker")
            if chip is None:
                chip = RI.infer_chip(img)
                if chip is None:
                    raise CliError("usage", tr("rom.usage.infer"), EXIT_USAGE)
                img = RI.split_image(data, chip)
        if fill_kb:
            filled_from = img.prg_kb
            img = RI.mirror_prg(img, chip, fill_kb)
    except ValueError as e:
        raise CliError("bad_rom", str(e), EXIT_USAGE) from e
    if chip == "nesmaker" and not fill_kb and img.prg_kb < 512 and not args.json:
        print(tr("rom.nes_small", kb=img.prg_kb), file=sys.stderr)
    if img.mapper is not None and img.mapper != RI.CHIP_MAPPER[chip] and not args.json:
        print(tr("rom.mapper_warn", file=img.mapper, chip=chip, chipmapper=RI.CHIP_MAPPER[chip]), file=sys.stderr)
    if img.flash_kb:
        what = tr("rom.what_flash", label=RI.CHIP_LABEL[chip], prg=img.prg_kb, flash=img.flash_kb, layout=_layout_name(img), n=len(img.body))
    elif chip in ("md-flash", "gba-flash", "n64-flash", "acan-flash", "pce-flash", "ww-os") or chip in RI.N64_ACCESSORY_CHIPS or chip in RI.GB_CHIPS or chip in RI.SNES_ACCESSORY_CHIPS or chip in RI.CPS3_CHIPS:
        what = tr("rom.what_block" if img.block else "rom.what_plain", label=RI.CHIP_LABEL[chip], n=len(img.body), block=img.block)
    else:
        what = tr("rom.what_prgchr", label=RI.CHIP_LABEL[chip], prg=img.prg_kb, chr=img.chr_kb, n=len(img.body))
        if filled_from:
            what += " (" + tr("rom.mirrored", kb=filled_from, fill=img.prg_kb) + ")"
    if not args.yes:
        if not sys.stdin.isatty():
            raise CliError("refused", tr("refused.rom"), EXIT_REFUSED,
                           tr("refused.repeat"))
        ans = input(tr("rom.ask", what=what))
        if ans.strip().lower() not in ("s", "sim", "y", "yes", "да", "д", "是", "是的"):
            print(tr("cancelled"))
            return 1
    c, t, info = common.connect(args)
    try:
        if not info.get("write_rom"):
            raise CliError("unsupported_firmware", tr("fw.unsupported_write_rom"), EXIT_ERROR, tr("fw.unsupported.hint"))
        backup_path = None
        if chip in RI.BACKUP_CHIPS and not args.no_backup:      # a flash do Gameshark, do Xplorer 64 e dos acessórios do Game Boy não tem outra cópia: lê tudo antes de apagar (se falhar, nada foi apagado)
            cur = c.dump_rom(system_id(args.system), 0, progress("backup", args.progress), *RI.backup_params(chip))
            bdir = Path(args.backup_dir).expanduser()
            bdir.mkdir(parents=True, exist_ok=True)
            backup_path = bdir / f"{chip}_{time.strftime('%Y%m%d-%H%M%S')}.bin"
            backup_path.write_bytes(cur.data)
            if not args.json:
                print(tr("rom.backup", label=RI.CHIP_LABEL[chip], path=backup_path, crc=f"{cur.crc32:08X}"))
        md_chip = md_flash_chip(c, info) if args.system == "md" else None          # mostra o chip que vai ser gravado antes de apagar
        if args.system == "md" and not args.json:
            print(md_chip_line(md_chip))
        limit = board_limit_bytes(md_chip)
        if limit is not None and len(img.body) > limit and not getattr(args, "ignore_cart_limit", False):
            raise CliError("refused", tr("rom.md_reach" if md_chip.get("reach") else "rom.md_limit", size=len(img.body) // (1 << 20) if len(img.body) % (1 << 20) == 0 else f"{len(img.body) / (1 << 20):.2f}",
                                         chip=md_chip["chip"], codes=md_chip.get("codes", ""), limit=limit >> 20), EXIT_REFUSED, tr("rom.md_limit_hint"))
        crc = c.write_rom(system_id(args.system), img.body, RI.chip_code(chip, img), img.flash_kb or img.prg_kb, img.wire_chr or img.chr_kb, args.block or P.DEFAULT_BLOCK,
                          progress("write-rom", args.progress), args.begin_timeout if args.begin_timeout is not None else begin_timeout_for(args.system, chip))
    finally:
        t.close()
    out = {"chip": chip, "prg_kb": img.prg_kb, "chr_kb": img.chr_kb, "bytes": len(img.body), "crc32": f"{crc:08X}"}
    if filled_from:
        out["mirrored_from_kb"] = filled_from
    if img.flash_kb:
        out["flash_kb"] = img.flash_kb
        out["layout"] = _layout_name(img)
    if md_chip is not None:
        out["flash_chip"] = md_chip
    if backup_path is not None:
        out["backup"] = str(backup_path)
    lines = [tr("rom.written", what=what, crc=f"{crc:08X}")]
    gba_skip = chip == "gba-flash" and (img.block != 0 or len(img.body) > RI.GBA_VERIFY_MAX_BYTES)   # 369-in-1 em bloco N ou ROM > 64 MB: a leitura comum não alcança
    gb_skip = chip == "gb-cam-second"           # o 2º jogo do GB Camera fica em outra metade do flash; a leitura comum vê o 1º
    gba_skip = gba_skip or gb_skip
    if args.no_verify or args.system == "mock" or gba_skip:      # o simulador não guarda a ROM gravada para ler de volta
        out["verify"] = "skipped"
        lines.append(tr("verify.skipped") + ((" " + tr("rom.skip_gbcam" if gb_skip else "rom.skip_gba")) if gba_skip else ""))
    else:
        c2, t2, _ = common.connect(args)
        try:
            v = RI.verify_written(c2, system_id(args.system), chip, img, progress("verify", args.progress))
        finally:
            t2.close()
        out["verify"] = v.to_dict()
        if not v.ok:
            raise CliError("verify_failed", tr("rom.verify_failed", first=v.first_diff, read=f"{v.read_crc32:08X}", exp=f"{v.expected_crc32:08X}"),
                           EXIT_ERROR, tr("rom.verify_failed.hint"),
                           written=out, first_diff=v.first_diff)
        lines.append(tr("verify.ok", n=v.read_bytes, crc=f"{v.read_crc32:08X}"))
    emit(args, out, lines)
    return 0


