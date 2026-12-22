# SPDX-License-Identifier: GPL-3.0-or-later
"""Definição dos argumentos (argparse)."""
from __future__ import annotations

import argparse
import json
import sys

from .. import protocol as P
from .. import romheader as RH
from .. import romimage as RI
from .. import saveconv as SC
from .. import __version__
from . import messages
from .cmd_db import cmd_identify, cmd_search
from .cmd_gbcamera import cmd_gbcamera
from .cmd_gbrtc import cmd_gbrtc
from .cmd_saveconv import cmd_saveconv
from .cmd_romheader import cmd_romheader
from .cmd_romfiles import cmd_db_add, cmd_db_remove, cmd_rom_cover, cmd_rom_rename
from .cmd_detect import cmd_detect
from .cmd_dump import cmd_dump
from .cmd_board import cmd_board, cmd_boards
from .cmd_firmware import DEFAULT_ENV, cmd_firmware_flash
from .cmd_flash import cmd_flash_blank, cmd_flash_erase, cmd_flash_id, cmd_flash_read, cmd_flash_write
from .cmd_info import cmd_errors, cmd_info, cmd_ports, cmd_systems
from .cmd_selftest import cmd_selftest
from .cmd_clock import cmd_clock
from .cmd_voltage import cmd_voltage
from .cmd_rom import cmd_rom_write
from .cmd_save import cmd_save_read, cmd_save_write
from .cmd_ramtest import cmd_ram_test
from .cmd_gbmem import cmd_gbmem_erase
from .errors import EXIT_USAGE
from .messages import tr


def _int_auto(text: str) -> int:
    """Inteiro decimal ou hexadecimal com prefixo 0x (os ids de mapper do Atari 2600 são conhecidos em hexadecimal)."""
    try:
        return int(text, 16) if text.lower().startswith("0x") else int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid int value: {text!r}")


def H(slug: str, **kw) -> str:
    """Texto de ajuda no idioma atual (catálogo `help.<slug>`, D133)."""
    return tr("help." + slug, **kw)


def _lang_arg(v: str) -> str:
    n = messages.normalize(v)
    if n is None:
        raise argparse.ArgumentTypeError(tr("args.unknown_lang_cli", tag=v, langs=", ".join(messages.LANGS)))
    return n


class _Parser(argparse.ArgumentParser):
    """Erro de uso vira saída 64 (e JSON com --json), não o 2 do argparse, que é 'nenhum cartucho'."""

    json_mode = False

    def error(self, message):
        if _Parser.json_mode:
            print(json.dumps({"ok": False, "error": {"kind": "usage", "message": message}}, ensure_ascii=False))
        else:
            self.print_usage(sys.stderr)
            print(f"{self.prog}: {tr('err.prefix')}: {message}", file=sys.stderr)
        sys.exit(EXIT_USAGE)


def _add_common(p: argparse.ArgumentParser, top: bool) -> None:
    """Opções globais. Valem antes e depois do subcomando (nos subcomandos o padrão é SUPPRESS para não sobrescrever)."""
    d = (lambda v: v) if top else (lambda v: argparse.SUPPRESS)
    p.add_argument("-p", "--port", default=d(None), help=H("port"))
    p.add_argument("-b", "--baud", type=int, default=d(None), help=H("baud"))
    p.add_argument("--db", action="append", default=d(None), metavar="PATH",
                   help=H("db"))
    p.add_argument("--no-builtin-db", action="store_true", default=d(False),
                   help=H("no_builtin_db"))
    p.add_argument("--simulate", action="store_true", default=d(False), help=H("simulate"))
    p.add_argument("--json", action="store_true", default=d(False),
                   help=H("json"))
    p.add_argument("--color", choices=("auto", "always", "never"), default=d("auto"),
                   help=H("color"))
    p.add_argument("--voltage", choices=("auto", "3v3", "5v"), default=d("auto"), help=H("voltage"))
    p.add_argument("--allow-5v", action="store_true", default=d(False), help=H("allow_5v"))
    p.add_argument("--board", default=d(None), metavar="PLACA", help=H("board"))
    p.add_argument("--auto-flash", action="store_true", default=d(False), help=H("auto_flash"))
    p.add_argument("--firmware-dir", default=d(None), metavar="PASTA", help=H("firmware_dir"))
    p.add_argument("--lang", default=d(None), type=_lang_arg, metavar="LANG",
                   help=H("lang"))
    p.add_argument("--sound", action="store_true", default=d(False), help=H("sound"))
    p.add_argument("--progress", choices=("auto", "none", "jsonl"), default=d("auto"),
                   help=H("progress"))


def _epilog() -> str:
    return (H("epilog") + """
  dumper --json detect -s snes
  dumper dump -s snes -o jogo --json --progress jsonl
  dumper save-write -s snes -i jogo.sav --yes --json
  dumper voltage 3v3          """ + H("epilog_volt") + """
  dumper --simulate --json systems
""" + H("epilog_guide"))


def build_parser() -> argparse.ArgumentParser:
    ap = _Parser(prog="dumper", description=H("description"), epilog=_epilog(),
                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=H("version", v=__version__, p=P.PROTO_VERSION))
    _add_common(ap, True)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_, system=True, out=False, inp=False, auto=False):
        sp = sub.add_parser(name, help=help_, description=help_, epilog=_epilog(), formatter_class=argparse.RawDescriptionHelpFormatter)
        sp.set_defaults(fn=fn)
        _add_common(sp, False)
        if system:
            sp.add_argument("-s", "--system", default="mock", choices=sorted(P.SYSTEMS) + (["auto"] if auto else []), help=H("system_auto" if auto else "system"))
        if out:
            sp.add_argument("-o", "--output", help=H("output"))
        if inp:
            sp.add_argument("-i", "--input", required=True, help=H("input"))
        if out or inp:
            sp.add_argument("--block", type=int, default=0, help=H("block"))
        return sp

    add("ports", cmd_ports, H("cmd_ports"), system=False)
    add("systems", cmd_systems, H("cmd_systems"), system=False)
    add("errors", cmd_errors, H("cmd_errors"), system=False)
    add("info", cmd_info, H("cmd_info"), system=False)
    vlp = add("voltage", cmd_voltage, H("cmd_voltage"), system=False)
    vlp.add_argument("action", choices=("status", "3v3", "5v"), help=H("volt_action"))
    add("selftest", cmd_selftest, H("cmd_selftest"), system=False)
    ckp = add("clock-cal", cmd_clock, H("cmd_clock"), system=False)
    ckp.add_argument("--factor", type=int, help=H("clock_factor"))
    ckp.add_argument("--measured", type=float, help=H("clock_measured"))
    ckp.add_argument("--target", type=float, default=4_000_000.0, help=H("clock_target"))
    ckp.add_argument("--test", choices=("on", "off"), help=H("clock_test"))
    add("boards", cmd_boards, H("cmd_boards"), system=False)
    add("board", cmd_board, H("cmd_board"), system=False)
    fw = add("firmware-flash", cmd_firmware_flash, H("cmd_firmware_flash"), system=False)
    fw.add_argument("--hex", help=H("fw_hex"))
    fw.add_argument("--env", default=DEFAULT_ENV, help=H("fw_env", envs=H("fw_env_list")))
    fw.add_argument("--avrdude", help=H("fw_avrdude"))
    fw.add_argument("--yes", action="store_true", help=H("yes_write"))
    fw.add_argument("--no-verify", action="store_true", help=H("fw_no_verify"))
    fw.add_argument("--wait", type=float, default=12.0, help=H("fw_wait"))
    fw.add_argument("--dry-run", action="store_true", help=H("fw_dry_run"))
    dtp = add("detect", cmd_detect, H("cmd_detect"), auto=True)
    dtp.add_argument("--flash-id", action="store_true", help=H("detect_flash_id"))
    dtp.add_argument("--mapper", type=_int_auto, default=0, help=H("detect_mapper"))
    dtp.add_argument("--type", choices=tuple(P.SNES_TYPES), help=H("snes_type"))
    dtp.add_argument("--accessory", choices=tuple(P.SNES_ACCESSORIES), help=H("snes_accessory"))
    rp = add("gb-rtc", cmd_gbrtc, H("cmd_gbrtc"), system=False, out=True)
    rp.add_argument("--now", action="store_true", help=H("gbrtc_now"))
    rp.add_argument("--set", metavar="HH:MM[:SS]", help=H("gbrtc_set"))
    rp.add_argument("--day", type=int, metavar="N", help=H("gbrtc_day"))
    rp.add_argument("--halt", action="store_true", help=H("gbrtc_halt"))
    rp.add_argument("--run", action="store_true", help=H("gbrtc_run"))
    rp.add_argument("--clear-carry", action="store_true", help=H("gbrtc_carry"))
    rp.add_argument("-i", "--input", metavar="FOOTER", help=H("gbrtc_input"))
    gp = add("gbcamera", cmd_gbcamera, H("cmd_gbcamera"), system=False, out=True, inp=True)
    gp.add_argument("--palette", choices=("gray", "green", "gbc"), default="gray", help=H("gbcamera_palette"))
    gp.add_argument("--scale", type=int, default=1, help=H("gbcamera_scale"))
    gp.add_argument("--all", action="store_true", help=H("gbcamera_all"))
    cp = add("save-convert", cmd_saveconv, H("cmd_saveconv"), system=False, out=True, inp=True)
    cp.add_argument("--op", required=True, choices=SC.OPS, help=H("saveconv_op"))
    cp.add_argument("--fill", default="0xFF", metavar="BYTE", help=H("saveconv_fill"))
    hp = add("rom-header", cmd_romheader, H("cmd_romheader"), system=False, out=True, inp=True)
    hp.add_argument("-s", "--system", choices=RH.SYSTEMS, help=H("romheader_system"))
    hp.add_argument("--field", action="append", metavar="KEY=VALUE", help=H("romheader_field"))
    rn = add("rom-rename", cmd_rom_rename, H("cmd_romrename"), system=False, inp=True)
    rn.add_argument("--name", help=H("romfile_name"))
    rn.add_argument("--dry-run", action="store_true", help=H("romrename_dry"))
    cv = add("rom-cover", cmd_rom_cover, H("cmd_romcover"), system=False, inp=True)
    cv.add_argument("--image", metavar="FILE", help=H("romcover_image"))
    cv.add_argument("--download", action="store_true", help=H("romcover_download"))
    cv.add_argument("--name", help=H("romfile_name"))
    cv.add_argument("--yes", action="store_true", help=H("romcover_yes"))
    da = add("db-add", cmd_db_add, H("cmd_dbadd"), system=False, inp=True)
    da.add_argument("--name", required=True, help=H("dbadd_name"))
    add("db-remove", cmd_db_remove, H("cmd_dbremove"), system=False, inp=True)
    ip = add("identify", cmd_identify, H("cmd_identify"))
    ip.add_argument("files", nargs="+", help=H("identify_files"))
    sp_ = add("search", cmd_search, H("cmd_search"), system=False)
    sp_.add_argument("query", help=H("search_query"))
    sp_.add_argument("--limit", type=int, default=20, help=H("search_limit"))
    dp = add("dump", cmd_dump, H("cmd_dump"), out=True, auto=True)
    dp.add_argument("--mapper", type=_int_auto, default=0, help=H("dump_mapper"))
    dp.add_argument("--prg", type=int, default=0, help=H("dump_prg"))
    dp.add_argument("--chr", type=int, default=0, help=H("dump_chr"))
    dp.add_argument("--type", choices=tuple(P.SNES_TYPES), help=H("snes_type"))
    dp.add_argument("--accessory", choices=tuple(P.SNES_ACCESSORIES), help=H("snes_accessory"))
    dp.add_argument("--raw", action="store_true", help=H("dump_raw"))
    dp.add_argument("--block369", type=int, default=None, help=H("rom_block369"))
    dp.add_argument("--twice", action="store_true", help=H("dump_twice"))
    dp.add_argument("--split", action="store_true", help=H("dump_split"))
    dp.add_argument("--game", help=H("dump_game"))
    for sp in (add("save-read", cmd_save_read, H("cmd_save_read"), out=True, auto=True), add("save-write", cmd_save_write, H("cmd_save_write"), inp=True)):
        sp.add_argument("--mapper", type=_int_auto, default=0, help=H("save_mapper"))
        sp.add_argument("--ram", type=int, default=0, help=H("save_ram"))
        sp.add_argument("--game", help=H("save_game"))
        sp.add_argument("--type", choices=tuple(P.SNES_TYPES), help=H("snes_type"))
        sp.add_argument("--accessory", choices=tuple(P.SNES_ACCESSORIES), help=H("snes_accessory"))
        if sp.prog.endswith("save-write"):
            sp.add_argument("--yes", action="store_true", help=H("yes_write"))
            sp.add_argument("--no-backup", action="store_true", help=H("save_no_backup"))
            sp.add_argument("--no-verify", action="store_true", help=H("save_no_verify"))
            sp.add_argument("--backup-dir", default="~/oscr_backups", help=H("save_backup_dir"))
    rt = add("ram-test", cmd_ram_test, H("cmd_ram_test"))
    rt.set_defaults(system="snes")
    rt.add_argument("--yes", action="store_true", help=H("yes_write"))
    rt.add_argument("--backup-dir", default="~/oscr_backups", help=H("save_backup_dir"))
    rt.add_argument("--block", type=int, default=0, help=H("block"))
    rt.add_argument("--begin-timeout", type=float, default=90.0, help=H("begin_timeout_erase"))
    ge = add("gbmem-erase", cmd_gbmem_erase, H("cmd_gbmem_erase"), system=False)
    ge.set_defaults(system="gbmem")
    ge.add_argument("--yes", action="store_true", help=H("yes_write"))
    ge.add_argument("--no-backup", action="store_true", help=H("gbmem_no_backup"))
    ge.add_argument("--backup-dir", default="~/oscr_backups", help=H("save_backup_dir"))
    ge.add_argument("--block", type=int, default=0, help=H("block"))
    ge.add_argument("--begin-timeout", type=float, default=150.0, help=H("begin_timeout_erase"))
    rp = add("rom-write", cmd_rom_write, H("cmd_rom_write"), inp=True)
    rp.set_defaults(system="nes")
    rp.add_argument("--chip", choices=sorted(RI.CHIPS), help=H("rom_chip"))
    rp.add_argument("--capacity", type=int, choices=RI.SNES_CAPACITIES_KB, help=H("rom_capacity"))
    rp.add_argument("--layout", choices=list(RI.SNES_LAYOUTS), default="1x",
                    help=H("rom_layout"))
    rp.add_argument("--block369", type=int, default=0, help=H("rom_block369"))
    rp.add_argument("--fill-kb", type=int, choices=RI.NES_FILL_KB, help=H("rom_fill"))
    rp.add_argument("--flash-type", choices=list(RI.FLASH_TYPES), help=H("rom_flash_type"))
    rp.add_argument("--flash-mb", type=int, help=H("rom_flash_mb"))
    rp.add_argument("--sector-kb", type=int, help=H("rom_sector_kb"))
    rp.add_argument("--buffer", type=int, help=H("rom_buffer"))
    rp.add_argument("--yes", action="store_true", help=H("yes_write"))
    rp.add_argument("--no-verify", action="store_true", help=H("rom_no_verify"))
    rp.add_argument("--ignore-cart-limit", action="store_true", help=H("rom_ignore_limit"))
    rp.add_argument("--no-backup", action="store_true", help=H("save_no_backup"))
    rp.add_argument("--backup-dir", default="~/oscr_backups", help=H("save_backup_dir"))
    rp.add_argument("--begin-timeout", type=float, default=None, help=H("begin_timeout_rom"))
    # programador de flash genérico (sistema 7)
    def flash_cmd(name, fn, help_, out=False, inp=False, write=False):
        sp = add(name, fn, help_, system=False, out=out, inp=inp)
        sp.add_argument("-s", "--system", default="flash", choices=["flash", "mock"], help=H("fp_system"))
        sp.add_argument("--bus", required=True, choices=list(RI.FLASHPROG_BUS), help=H("fp_bus"))
        sp.add_argument("--flash-kb", type=int, help=H("fp_flash_kb"))
        sp.add_argument("--flash-type", choices=list(RI.FLASH_TYPES), help=H("fp_flash_type"))
        sp.add_argument("--sector-kb", type=int, help=H("fp_sector_kb"))
        sp.add_argument("--buffer", type=int, help=H("fp_buffer"))
        if write or fn is cmd_flash_erase:
            sp.add_argument("--yes", action="store_true", help=H("fp_yes"))
            sp.add_argument("--begin-timeout", type=float, default=90.0, help=H("begin_timeout_erase"))
        if write:
            sp.add_argument("--no-verify", action="store_true", help=H("fp_no_verify"))
        return sp

    flash_cmd("flash-id", cmd_flash_id, H("cmd_flash_id"))
    flash_cmd("flash-read", cmd_flash_read, H("cmd_flash_read"), out=True)
    flash_cmd("flash-blank", cmd_flash_blank, H("cmd_flash_blank"))
    flash_cmd("flash-erase", cmd_flash_erase, H("cmd_flash_erase"))
    flash_cmd("flash-write", cmd_flash_write, H("cmd_flash_write"), inp=True, write=True)
    return ap

