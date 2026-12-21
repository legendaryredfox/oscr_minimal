# SPDX-License-Identifier: GPL-3.0-or-later
"""Comando firmware-flash: grava o firmware do fork (`firmware/oscr`) no Arduino Mega pela USB, com o avrdude (D131).

Sem PlatformIO: basta o `.hex` e o `avrdude`. O `.hex` vem de --hex, da variável OSCR_FIRMWARE_HEX ou da compilação do projeto
(`firmware/oscr/.pio/build/<--env>/firmware.hex`). O avrdude vem de --avrdude, da variável AVRDUDE, do PATH ou do PlatformIO."""
from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import threading
import sys
import time
from pathlib import Path

from . import common
from .errors import CliError, EXIT_ERROR, EXIT_NO_DEVICE, EXIT_OK, EXIT_REFUSED, EXIT_USAGE
from .messages import tr
from .output import emit, progress

REPO = Path(__file__).resolve().parents[3]
DEFAULT_ENV = "SerialASCII"
ENV_HELP = "SerialASCII (padrão) ou SerialASCII_Volt (placas com o seletor de tensão 3,3 V/5 V)"
BOOTLOADER_BAUD = 115_200                                     # bootloader do Mega 2560 (wiring/STK500v2)
_PCT = re.compile(r"(Writing|Reading)\s*\|[# ]*\|\s*(\d+)%")


def find_hex(args) -> Path:
    cand = args.hex or os.environ.get("OSCR_FIRMWARE_HEX") or str(REPO / "firmware" / "oscr" / ".pio" / "build" / args.env / "firmware.hex")
    p = Path(cand).expanduser()
    if not p.is_file():
        raise CliError("no_hex", tr("fw.no_hex", path=p), EXIT_USAGE, tr("fw.no_hex.hint", env=args.env))
    return p


def find_avrdude(args) -> str:
    cand = getattr(args, "avrdude", None) or os.environ.get("AVRDUDE")
    if cand:
        if not (shutil.which(cand) or Path(cand).is_file()):
            raise CliError("no_avrdude", tr("fw.no_avrdude_given", path=cand), EXIT_USAGE, tr("fw.no_avrdude_given.hint"))
        return cand
    found = shutil.which("avrdude")
    if found:
        return found
    pio = sorted(glob.glob(str(Path.home() / ".platformio" / "packages" / "tool-avrdude*" / "avrdude*")))
    pio = [x for x in pio if Path(x).is_file() and not x.endswith((".conf", ".txt"))]
    if pio:
        return pio[0]
    raise CliError("no_avrdude", tr("fw.no_avrdude"), EXIT_USAGE, tr("fw.no_avrdude.hint"))


def avrdude_cmd(exe: str, port: str, hex_path: Path, verify: bool) -> list[str]:
    conf = Path(exe).with_name("avrdude.conf")               # o avrdude do PlatformIO traz o .conf ao lado e não o acha sozinho
    cmd = [exe] + (["-C", str(conf)] if conf.is_file() else []) + ["-p", "atmega2560", "-c", "wiring", "-P", port, "-b", str(BOOTLOADER_BAUD), "-D"]
    if not verify:
        cmd.append("-V")
    return cmd + ["-U", f"flash:w:{hex_path}:i"]


AVRDUDE_TIMEOUT_S = 300          # gravar e verificar 230 KB leva cerca de 70 s a 115200 baud


def run_avrdude(cmd: list[str], cb_for) -> tuple[int, str]:
    """Roda o avrdude e traduz as barras dele ("Writing | ### | 45%") em progresso. Devolve (código, texto de erro)."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
    timed_out = []
    def _kill():                                          # avrdude 8 travado (porta que ele não abre) fica em laço para sempre (D197, D199)
        timed_out.append(True)
        proc.kill()
    watchdog = threading.Timer(AVRDUDE_TIMEOUT_S, _kill)
    watchdog.daemon = True
    watchdog.start()
    tail, buf, cbs = [], b"", {}
    assert proc.stderr is not None
    while True:
        ch = proc.stderr.read(1)
        if not ch:
            break
        if ch in (b"\r", b"\n"):
            line = buf.decode("utf-8", "replace"); buf = b""
            m = _PCT.search(line)
            if m:
                label = "writing" if m.group(1) == "Writing" else "verifying"
                cbs.setdefault(label, cb_for(label))(int(m.group(2)), 100)
            elif line.strip():
                tail.append(line.strip())
                tail = tail[-8:]
        else:
            buf += ch
    proc.wait()
    watchdog.cancel()
    if timed_out:
        tail.append(f"avrdude timeout after {AVRDUDE_TIMEOUT_S} s")
        return 124, " | ".join(tail[-8:])
    return proc.returncode, " | ".join(tail)


def _info_after(args, timeout: float = 12.0) -> dict | None:
    """O Mega reinicia ao fim da gravação e a porta some por um instante: tenta o INFO por alguns segundos."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            c, t, info = common._open(args)
            t.close()
            return info
        except Exception:
            time.sleep(1.0)
    return None


def write_firmware(args, hex_path: Path, port: str, wait: float = 12.0) -> dict | None:
    """Grava `hex_path` pelo avrdude (com conferência) e devolve o `INFO` do firmware novo, ou None se ele não respondeu a tempo (D162).
    Quem chama já confirmou com o usuário e soltou a porta."""
    exe = find_avrdude(args)
    cmd = avrdude_cmd(exe, port, hex_path, True)
    mode = getattr(args, "progress", "auto")
    code, err = run_avrdude(cmd, lambda label: progress(label, mode))
    if code != 0:
        raise CliError("avrdude", tr("fw.failed", code=code, detail=err or tr("fw.failed.no_message")), EXIT_NO_DEVICE if code in (1, 127) else EXIT_ERROR,
                       tr("fw.failed.hint"))
    return _info_after(args, wait)


def cmd_firmware_flash(args) -> int:
    hex_path = find_hex(args)
    simulate = args.simulate
    exe = tr("fw.simulated_exe") if simulate else find_avrdude(args)
    port = args.port or (tr("fw.simulator") if simulate else common.auto_port())
    before = None
    try:                                                      # a versão de antes só se o firmware atual responder; placa nova responde nada
        c, t, before = common._open(args)
        t.close()
    except Exception:
        before = None
    what = tr("fw.what", hex=hex_path.name, size=hex_path.stat().st_size, port=port)
    if args.dry_run:
        cmd = avrdude_cmd(exe, port, hex_path, not args.no_verify)
        emit(args, {"dry_run": True, "port": port, "hex": str(hex_path), "avrdude": exe, "command": cmd,
                    "firmware_before": before["firmware"] if before else None},
             [tr("fw.dry_run", cmd=" ".join(cmd))])
        return EXIT_OK
    if not args.yes:
        if not sys.stdin.isatty():
            raise CliError("refused", tr("refused.firmware"), EXIT_REFUSED, tr("refused.repeat"))
        ans = input(tr("fw.ask", what=what[:1].upper() + what[1:]))
        if ans.strip().lower() not in ("s", "sim", "y", "yes", "да", "д", "是", "是的"):
            print(tr("cancelled"))
            return EXIT_ERROR
    if simulate:
        after = before
        out = {"simulated": True, "port": port, "hex": str(hex_path), "firmware_before": before["firmware"] if before else None,
               "firmware_after": after["firmware"] if after else None}
        emit(args, out, [tr("fw.simulated", what=what)])
        return EXIT_OK
    cmd = avrdude_cmd(exe, port, hex_path, not args.no_verify)
    mode = getattr(args, "progress", "auto")
    code, err = run_avrdude(cmd, lambda label: progress(label, mode))
    if code != 0:
        raise CliError("avrdude", tr("fw.failed", code=code, detail=err or tr("fw.failed.no_message")), EXIT_NO_DEVICE if code in (1, 127) else EXIT_ERROR,
                       tr("fw.failed.hint"))
    after = _info_after(args, args.wait)
    out = {"port": port, "hex": str(hex_path), "verified": not args.no_verify, "firmware_before": before["firmware"] if before else None,
           "firmware_after": after["firmware"] if after else None, "responds": after is not None}
    lines = [tr("fw.done", port=port) + ("" if args.no_verify else tr("fw.done_verified"))]
    if after:
        lines.append(tr("fw.answered", fw=after["firmware"], proto=after["proto"]) + (tr("fw.before", fw=before["firmware"]) if before else ""))
    else:
        lines.append(tr("fw.no_answer"))
    emit(args, out, lines)
    return EXIT_OK
