# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando gbmem-erase: o "Erase Flash" do menu GB Memory Module do OSCR (F-20, D250)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

from .. import gbmem as GBM
from . import common
from .errors import CliError, EXIT_REFUSED
from .messages import tr
from .output import emit, progress


def cmd_gbmem_erase(args) -> int:
    """Apaga a flash de 1 MB do GB Memory Module. O firmware apaga e confere o branco (o "Blankcheck" do OSCR); antes, o PC guarda a ROM em --backup-dir
    (a não ser com --no-backup). O mapeamento escondido não é apagado aqui (o `rom-write --chip gb-memory-map` o apaga e grava)."""
    if not args.yes:
        if not sys.stdin.isatty():
            raise CliError("refused", tr("refused.gbmem_erase"), EXIT_REFUSED, tr("refused.repeat"))
        ans = input(tr("gbmem.erase_ask"))
        if ans.strip().lower() not in ("s", "sim", "y", "yes", "да", "д", "是", "是的"):
            print(tr("cancelled"))
            return 1
    c, t, info = common.connect(args)
    bpath = None
    try:
        if not args.no_backup:
            saved = c.dump_rom(GBM.SID, args.block, progress("backup", args.progress), GBM.MAPPER_ROM, 0, 0)
            bdir = Path(args.backup_dir).expanduser()
            bdir.mkdir(parents=True, exist_ok=True)
            bpath = bdir / f"gbmem_{time.strftime('%Y%m%d-%H%M%S')}.gb"
            bpath.write_bytes(saved.data)
            if not args.json:
                print(tr("save.backup", path=bpath, crc=f"{saved.crc32:08X}"))
        c.erase(GBM.SID, GBM.MAPPER_ROM, 0, 0, args.begin_timeout)
    finally:
        t.close()
    emit(args, {"erased": True, "blank": True, "backup": str(bpath) if bpath else None}, [tr("gbmem.erased")])
    return 0
