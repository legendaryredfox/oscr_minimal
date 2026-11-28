#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Commodore VIC-20 (docs/planos/adaptadores.md#adaptador-vic20, D256) contra
1. o quadro "Cartridge Pinout" (duas colunas) no começo de firmware/oscr/src/cores/VIC20.cpp (pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (/BLK1 a /BLK5 -> bit de PORTH) e o `readData` (A0-A7 em PORTF, A8-A13 em PORTK, dados em PINC);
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

DOC = secao_doc("vic20")
CORE = ROOT / "firmware/oscr/src/cores/VIC20.cpp"
LETTERS = list("ABCDEFHJKLMNPRSTUVWXYZ")          # o conector não tem G, I, O e Q
ALL_PINS = [str(n) for n in range(1, 23)] + LETTERS


def core_pinout(text: str) -> dict[str, str]:
    """Pino do conector -> sinal. Cada linha do quadro tem um pino da frente (número) e um de trás (letra)."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*(\S+)\s+-\|\s*(\d+)\s+([A-Z])\s*\|-\s*(\S+)\s*$", line)
        if m:
            out[m.group(2)] = m.group(1)
            out[m.group(3)] = m.group(4)
    return out


def core_controls(text: str) -> dict[str, str]:
    """`// /BLK1(PH3) - SNES /CS  - [...]` -> {'/BLK1': 'PH3'}, só dentro do bloco CONTROL PINS."""
    out: dict[str, str] = {}
    on = False
    for line in text.splitlines():
        if "CONTROL PINS" in line:
            on = True
            continue
        if on:
            m = re.match(r"^\s*//\s*(\S+)\((P[A-Z]\d)\)\s*-", line)
            if not m:
                break
            out[m.group(1)] = m.group(2)
    return out


def expected_port(sig: str, ctl: dict[str, str]) -> str | None:
    m = re.fullmatch(r"A(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PF{n}" if n < 8 else f"PK{n - 8}"
    m = re.fullmatch(r"D(\d)", sig)
    if m:
        return f"PC{m.group(1)}"
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != sorted(ALL_PINS):
        errs.append(f"quadro do núcleo com {len(cp)} pinos (esperado 44: 1 a 22 e A a Z sem G, I, O e Q)")
    ctl = core_controls(text)
    if ctl != {"/BLK1": "PH3", "/BLK2": "PH4", "/BLK3": "PH5", "/BLK5": "PH6"}:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint8_t readData(uint16_t addr)"):]
    body = body[:body.index("return ret;")]
    for want in ("PORTF = addr & 0xFF", "PORTK = (addr >> 8) & 0xFF", "PINC"):
        if want not in body:
            errs.append(f"readData do núcleo não tem '{want}'")
    for bit in (3, 4, 5, 6):
        if f"PORTH &= ~(1 << {bit})" not in text:
            errs.append(f"o readROM do núcleo não baixa mais o PH{bit}")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+\d*) \| (\d+) \| (P[A-Z]\d) \| (\d+|[A-Z]) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 26:
        errs.append(f"tabela com {len(rows)} linhas (esperado 26: A0-A13, D0-D7, /BLK1, /BLK2, /BLK3 e /BLK5)")
    used = []
    for sig, slot, port, conn in rows:
        used.append(conn)
        if cp.get(conn) != sig:
            errs.append(f"{sig}: pino {conn} do conector é '{cp.get(conn)}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig, ctl)}")
        got = pins.get(int(slot), ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")

    fixed = {"21": "+5V", "1": "GND", "22": "GND", "A": "GND", "Z": "GND"}
    unused = {"14": "/RAM1", "15": "/RAM2", "16": "/RAM3", "17": "VR/W", "18": "CR/W", "19": "IRQ", "20": "NC", "Y": "NC",
              "T": "IO2", "U": "IO3", "V": "PHI2", "W": "/NMI", "X": "/RESET"}     # o núcleo não conduz (ver o plano)
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != sorted(ALL_PINS):
        errs.append("os 44 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e não conduzidos)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    for e in errs:
        print("ERRO", e)
    print("adaptador VIC-20:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} não conduzidos conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
