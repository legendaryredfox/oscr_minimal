#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Bandai Little Jammer (docs/planos/adaptadores.md#adaptador-jammer, D263) contra
1. o quadro "Cartridge Pinout" no começo de firmware/oscr/src/cores/LittleJammer.cpp (um pino por linha: pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal de controle -> bit de PORTH) e o `readData` (A-1 a A6 em PORTF, A7 a A14 em PORTK,
   A15 a A20 em PORTL, dados em PINC);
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

DOC = secao_doc("jammer")
CORE = ROOT / "firmware/oscr/src/cores/LittleJammer.cpp"


def core_pinout(text: str) -> dict[int, str]:
    """Pino do conector -> sinal, do quadro do cabeçalho (`// 2 A-1`), até a linha RIGHT SIDE."""
    out: dict[int, str] = {}
    on = False
    for line in text.splitlines():
        if "LEFT SIDE" in line:
            on = True
            continue
        if "RIGHT SIDE" in line:
            break
        m = re.match(r"^\s*//\s*(\d+)\s+(.+?)\s*$", line)
        if on and m:
            out[int(m.group(1))] = m.group(2)
    return out


def core_controls(text: str) -> dict[str, str]:
    """`// /CE(PH3)    - SNES /CS` -> {'/CE': 'PH3'}, só dentro do bloco CONTROL PINS."""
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
    """Bit de endereço de byte: A-1 é o bit 0 (PF0), An é o bit n+1; 0-7 em PF, 8-15 em PK, 16-23 em PL."""
    m = re.fullmatch(r"A(-?\d+)", sig)
    if m:
        b = int(m.group(1)) + 1
        return f"PF{b}" if b < 8 else f"PK{b - 8}" if b < 16 else f"PL{b - 16}"
    m = re.fullmatch(r"D(\d)", sig)
    if m:
        return f"PC{m.group(1)}"
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 49)):
        errs.append(f"quadro do núcleo com os pinos {sorted(cp)} (esperado 1 a 48)")
    ctl = core_controls(text)
    if ctl != {"/RESET": "PH0", "/CE": "PH3", "/WE": "PH5", "/OE": "PH6"}:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint8_t readData(uint32_t addr)"):]
    body = body[:body.index("return ret;")]
    for want in ("PORTF = addr  & 0xFF", "PORTK = (addr >> 8) & 0xFF", "PORTL = (addr >> 16) & 0xFF", "PORTH &= ~(1 << 3)", "PORTH &= ~(1 << 6)", "PINC"):
        if want not in body:
            errs.append(f"readData do núcleo não tem '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+-?\d*) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 34:
        errs.append(f"tabela com {len(rows)} linhas (esperado 34: A-1 a A20, D0 a D7, /WE, /RESET, /CE e /OE)")
    used = []
    for sig, slot, port, conn in rows:
        c = int(conn)
        used.append(c)
        if cp.get(c) != sig:
            errs.append(f"{sig}: pino {c} do conector é '{cp.get(c)}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig, ctl)}")
        got = pins.get(int(slot), ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")

    fixed = {24: "VCC (+5V)", 25: "VCC (+5V)", 1: "VSS (GND)", 38: "VSS (GND)", 47: "VSS (GND)", 48: "VSS (GND)"}
    unused = {c: "NC" for c in range(39, 47)}
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 49)):
        errs.append("os 48 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e sem ligação)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "setVoltage(OSCR::Voltage::k5V)" not in text:
        errs.append("o núcleo não pede mais 5 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador Little Jammer:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} sem ligação conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
