#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Benesse Pocket Challenge W (docs/planos/adaptadores.md#adaptador-pcw, D269) contra
1. o quadro "Cartridge Pinout" no começo de firmware/oscr/src/cores/PocketChallengeW.cpp (`//     |   3   |-- AD0 (A0 IN/D0 OUT)`);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal de controle -> bit de PORTH) e o `read_rom_byte` (A16 a A21 em PORTL, A8 a A15 em PORTK,
   AD0 a AD7 em PORTC, dado em PINC);
3. o pinmap do slot SNES (pino do slot -> porta AVR).
Sai com 1 se algo divergir."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
from check_adaptador_ngp import snes_pins  # noqa: E402

DOC = secao_doc("pcw")
CORE = ROOT / "firmware/oscr/src/cores/PocketChallengeW.cpp"


def core_pinout(text: str) -> dict[int, str]:
    """Pino do conector -> sinal (primeira palavra depois de `--`), do quadro do cabeçalho."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*\|\s*(\d+)\s*\|--\s*(\S+)", line)
        if m:
            out[int(m.group(1))] = m.group(2)
        if "CONTROL PINS" in line:
            break
    return out


def core_controls(text: str) -> dict[str, tuple[str, int]]:
    """`// LE - (PH0) - PCW PIN 30 - SNES RST` -> {'LE': ('PH0', 30)}, só dentro do bloco CONTROL PINS."""
    out: dict[str, tuple[str, int]] = {}
    on = False
    for line in text.splitlines():
        if "CONTROL PINS:" in line:
            on = True
            continue
        if on:
            m = re.match(r"^\s*//\s*(\S+) - \((P[A-Z]\d)\) - PCW PIN (\d+) -", line)
            if not m:
                break
            out[m.group(1)] = (m.group(2), int(m.group(3)))
    return out


def expected_port(sig: str, ctl: dict[str, tuple[str, int]]) -> str | None:
    m = re.fullmatch(r"AD(\d)", sig)
    if m:
        return f"PC{m.group(1)}"
    m = re.fullmatch(r"A(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PK{n - 8}" if 8 <= n < 16 else f"PL{n - 16}" if 16 <= n < 22 else None
    return ctl.get(sig, (None, 0))[0]


def core_name(sig: str) -> str:
    """Nome no quadro do núcleo: A8 -> A08."""
    m = re.fullmatch(r"A(\d)", sig)
    return f"A0{m.group(1)}" if m else sig


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 39)):
        errs.append(f"quadro do núcleo com os pinos {sorted(cp)} (esperado 1 a 38)")
    ctl = core_controls(text)
    if ctl != {"LE": ("PH0", 30), "1A": ("PH3", 27), "1B": ("PH4", 26), "WE": ("PH5", 29), "OE": ("PH6", 28)}:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    for sig, (port, _) in ctl.items():
        bit = port[-1]
        if f"#define {sig if sig in ('LE', 'WE', 'OE') else 'NAND_' + sig}_LOW PORTH &= ~(1 << {bit})" not in text:
            errs.append(f"{sig}: o #define do núcleo não baixa o PH{bit}")
    body = text[text.index("uint8_t read_rom_byte(uint32_t address)"):]
    body = body[:body.index("return data;")]
    for want in ("PORTL = (address >> 16) & 0xFF", "PORTK = (address >> 8) & 0xFF", "PORTC = address & 0xFF", "LE_HIGH", "LE_LOW", "OE_LOW", "PINC"):
        if want not in body:
            errs.append(f"read_rom_byte do núcleo não tem '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z0-9]+) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 27:
        errs.append(f"tabela com {len(rows)} linhas (esperado 27: AD0 a AD7, A8 a A21, LE, 1A, 1B, WE e OE)")
    used = []
    for sig, slot, port, conn in rows:
        c = int(conn)
        used.append(c)
        if cp.get(c) != core_name(sig):
            errs.append(f"{sig}: pino {c} do conector é '{cp.get(c)}' no quadro do núcleo")
        if sig in ctl and ctl[sig][1] != c:
            errs.append(f"{sig}: CONTROL PINS diz pino {ctl[sig][1]} do cartucho (tabela diz {c})")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig, ctl)}")
        got = pins.get(int(slot), ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")

    fixed = {1: "VCC", 33: "VCC", 2: "GND", 34: "GND"}
    unused = {c: "NC" for c in (25, 31, 32, 35, 36, 37, 38)}
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 39)):
        errs.append("os 38 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e sem ligação)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "setVoltage(OSCR::Voltage::k5V)" not in text:
        errs.append("o núcleo não pede mais 5 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador Pocket Challenge W:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} sem ligação conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
