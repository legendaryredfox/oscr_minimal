# SPDX-License-Identifier: GPL-3.0-or-later
"""Comandos flash-* (programador de flash genérico, sistema 7)."""
from __future__ import annotations

import sys
from pathlib import Path

from .. import flashdb
from .. import protocol as P
from .. import romimage as RI
from . import common
from .messages import tr
from .errors import CliError, EXIT_ERROR, EXIT_NO_CART, EXIT_OK, EXIT_REFUSED, EXIT_USAGE
from .output import emit, progress, save_result


# ---------------------------------------------------------------- programador de flash genérico (sistema 7; docs/referencia/funcoes-oscr.md)
def _fp_job(args, need_type: bool = False, detect: bool = False):
    try:
        return RI.flashprog_params(args.bus, args.flash_kb, args.flash_type, args.sector_kb, args.buffer, need_type, detect)
    except ValueError as e:
        raise CliError("usage", str(e), EXIT_USAGE) from e


def _fp_sid(args) -> int:
    return 255 if args.system == "mock" else 7              # o simulador só entende o sistema MOCK


def _fp_need(c, info: dict) -> None:
    if not info.get("flash_prog"):
        raise CliError("unsupported_firmware", tr("flash.no_prog"), EXIT_ERROR, tr("fw.unsupported.hint"))


def _fp_read(args, c, job) -> bytes:
    return c.dump_rom(_fp_sid(args), getattr(args, "block", 0), progress("flash-read", args.progress), job.chip, job.prg_kb, job.chr_word).data


def cmd_flash_id(args) -> int:
    """Lê o ID do chip. Sem --flash-type, no flash de 8 bits mostra o ID pelas quatro rotinas do OSCR (Intel 28F, AMD 29F032, AMD 29F1610, SST 39SF040).
    Com --bus md identifica o flash do cartucho de Mega Drive pela tabela do firmware (nome e capacidade)."""
    job = _fp_job(args, detect=True)
    c, t, info = common.connect(args)
    try:
        _fp_need(c, info)
        r = c.detect(_fp_sid(args), job.chip, job.prg_kb, job.chr_word)
    finally:
        t.close()
    if args.bus == "md":
        known = r["status"] == 0
        label = tr("fp.label.md")
        if known:
            emit(args, {"ok": True, "known": True, "ids": r["name"], "chip": r["name"].rsplit(" ", 1)[0], "size": r["rom_size"], "reach": r.get("save_size") or None, "status": 0},
                 [tr("fid.md_known", label=label, name=r["name"], kb=r["rom_size"] // 1024)])
            return EXIT_OK
        cfi = r["name"].startswith("CFI ")
        emit(args, {"ok": False, "known": False, "ids": r["name"], "chip": None, "size": r["rom_size"] if cfi else 0, "cfi": cfi, "status": r["status"]},
             [tr("fid.md_unknown", label=label, ids=r["name"]) + (tr("fid.md_cfi", kb=r["rom_size"] // 1024) if cfi else "") + tr("fid.nothing_written")])
        return EXIT_ERROR
    legend = tr("fid.legend") if "=" in r["name"] else ""
    ok = r["status"] == 0
    cands = flashdb.candidates(r["name"], args.bus) if ok and args.bus != "eprom" else []
    lines = [tr("fid.line", label=tr(f"fp.label.{args.bus}"), ids=r["name"], legend=legend) if ok else tr("fid.none", label=tr(f"fp.label.{args.bus}"))]
    if ok and args.bus != "eprom":
        for cd in cands:
            lines.append(tr("fid.cand", name=cd["name"], type=cd["type"], kb=cd["size"] // 1024, volt=cd["voltage"],
                            routine=tr("fid.cand_routine", r=cd["routine"]) if cd["routine"] else "", opts=flashdb.command_hint(cd, args.bus)))
            if args.flash_kb and args.flash_kb != cd["size"] // 1024:
                lines.append(tr("fid.cand_size", given=args.flash_kb, table=cd["size"] // 1024, name=cd["name"]))
        lines.append(tr("fid.cand_note") if cands else tr("fid.cand_none"))
    emit(args, {"ok": ok, "ids": r["name"], "size": r["rom_size"], "status": r["status"], "candidates": cands}, lines)
    return EXIT_OK if ok else EXIT_NO_CART


def cmd_flash_read(args) -> int:
    job = _fp_job(args)
    c, t, info = common.connect(args)
    try:
        _fp_need(c, info)
        data = _fp_read(args, c, job)
    finally:
        t.close()
    return save_result(args, type("R", (), {"data": data, "crc32": P.crc32(data)})(), ".bin", "flash.bin")


def cmd_flash_blank(args) -> int:
    """Confere se o chip está em branco (tudo 0xFF): lê o chip e olha no PC (o OSCR olhava no próprio aparelho)."""
    job = _fp_job(args)
    c, t, info = common.connect(args)
    try:
        _fp_need(c, info)
        data = _fp_read(args, c, job)
    finally:
        t.close()
    first = next((i for i, b in enumerate(data) if b != 0xFF), None)
    emit(args, {"ok": first is None, "blank": first is None, "bytes": len(data), "first_non_blank": first},
         [tr("flash.blank_yes") if first is None else tr("flash.blank_no", first=first)])
    return EXIT_OK if first is None else EXIT_ERROR


def cmd_flash_erase(args) -> int:
    """Apaga o chip inteiro. EPROM não se apaga. Sempre confirma."""
    if args.bus == "eprom":
        raise CliError("usage", tr("flash.eprom_no_erase"), EXIT_USAGE)
    job = _fp_job(args, need_type=args.bus in ("8", "plcc32"))
    if not args.yes:
        if not sys.stdin.isatty():
            raise CliError("refused", tr("refused.erase"), EXIT_REFUSED, tr("refused.repeat"))
        ans = input(tr("flash.erase_ask", chip=tr(f"fp.label.{args.bus}"), kb=job.prg_kb))
        if ans.strip().lower() not in ("s", "sim", "y", "yes", "да", "д", "是", "是的"):
            print(tr("cancelled"))
            return 1
    c, t, info = common.connect(args)
    try:
        _fp_need(c, info)
        c.erase(_fp_sid(args), job.chip, job.prg_kb, job.chr_word, args.begin_timeout)
    finally:
        t.close()
    emit(args, {"erased": True, "bus": args.bus, "flash_kb": job.prg_kb}, [tr("flash.erased")])
    return EXIT_OK


def cmd_flash_write(args) -> int:
    """Apaga e grava o arquivo no chip (flash de 8 e 16 bits) ou grava a EPROM (precisa estar em branco). Confere lendo de volta."""
    try:
        job = RI.split_flashprog(Path(args.input).read_bytes(), args.bus, args.flash_kb, args.flash_type, args.sector_kb, args.buffer)
    except ValueError as e:
        raise CliError("bad_rom", str(e), EXIT_USAGE) from e
    what = tr("flash.write_what", chip=tr(f"fp.label.{args.bus}"), n=len(job.rom), kb=job.prg_kb)
    if not args.yes:
        if not sys.stdin.isatty():
            raise CliError("refused", tr("refused.write"), EXIT_REFUSED, tr("refused.repeat"))
        ans = input(tr("flash.write_ask", what=what))
        if ans.strip().lower() not in ("s", "sim", "y", "yes", "да", "д", "是", "是的"):
            print(tr("cancelled"))
            return 1
    c, t, info = common.connect(args)
    try:
        _fp_need(c, info)
        crc = c.write_rom(_fp_sid(args), job.body, job.chip, job.prg_kb, job.chr_word, args.block or P.DEFAULT_BLOCK,
                          progress("flash-write", args.progress), args.begin_timeout)
    finally:
        t.close()
    out = {"bus": args.bus, "flash_kb": job.prg_kb, "bytes": len(job.body), "crc32": f"{crc:08X}"}
    lines = [tr("flash.written", what=what, crc=f"{crc:08X}")]
    if args.no_verify or args.system == "mock":
        out["verify"] = "skipped"
        lines.append(tr("verify.skipped"))
    else:
        c2, t2, _ = common.connect(args)
        try:
            back = _fp_read(args, c2, job)
        finally:
            t2.close()
        n = len(job.rom)
        diff = next((i for i in range(min(len(back), n)) if back[i] != job.rom[i]), None if len(back) >= n else len(back))
        out["verify"] = {"ok": diff is None, "read_bytes": len(back), "first_diff": diff}
        if diff is not None:
            raise CliError("verify_failed", tr("flash.verify_failed", first=diff), EXIT_ERROR,
                           tr("flash.verify_failed.hint"), written=out, first_diff=diff)
        lines.append(tr("verify.ok_chip", n=len(back)))
    emit(args, out, lines)
    return EXIT_OK

