#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Nintendo Virtual Boy (docs/planos/adaptadores.md#adaptador-vb, D264) contra
1. o quadro "Cartridge Pinout" (duas colunas) no começo de firmware/oscr/src/cores/VirtualBoy.cpp (pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal -> bit de PORTH -> pino do conector) e o `readWord` (endereço de palavra em PF, PK e PL;
   D0 a D7 em PINC e D8 a D15 em PINA);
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

DOC = secao_doc("vb")
CORE = ROOT / "firmware/oscr/src/cores/VirtualBoy.cpp"


def short(label: str) -> str:
    """'/WE0 (SRAM WRITE ENABLE)' -> '/WE0'; 'VCC(+5V)' fica como está."""
    return label if label.startswith("VCC") else label.split(" ")[0]


def core_pinout(text: str) -> dict[int, str]:
    out: dict[int, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*(.+?)\s+-\|\s*(\d+)\s+(\d+)\s*\|-\s*(.+?)\s*$", line)
        if m:
            out[int(m.group(2))] = short(m.group(1))
            out[int(m.group(3))] = short(m.group(4))
    return out


def core_controls(text: str) -> dict[str, tuple[str, int]]:
    """`// CS2(SRAM) - (PH0) - VBOY PIN 7 - SNES RST` -> {'CS2': ('PH0', 7)}."""
    out: dict[str, tuple[str, int]] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*([^\s(]+)(?:\([^)]*\))?\s+-\s+\((P[A-Z]\d)\)\s+-\s+VBOY PIN (\d+)", line)
        if m:
            out[m.group(1)] = (m.group(2), int(m.group(3)))
    return out


def expected_port(sig: str, ctl: dict[str, tuple[str, int]]) -> str | None:
    m = re.fullmatch(r"A(\d+)", sig)
    if m:
        b = int(m.group(1)) - 1                                # endereço de palavra: A1 é o bit 0
        return f"PF{b}" if b < 8 else f"PK{b - 8}" if b < 16 else f"PL{b - 16}"
    m = re.fullmatch(r"D(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PC{n}" if n < 8 else f"PA{n - 8}"
    return ctl.get(sig, (None, 0))[0]


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 61)):
        errs.append(f"quadro do núcleo com {len(cp)} pinos (esperado 1 a 60)")
    ctl = core_controls(text)
    if ctl != {"CS2": ("PH0", 7), "/CE": ("PH3", 31), "/CS1": ("PH4", 6), "/WE0": ("PH5", 3), "/OE": ("PH6", 35)}:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint16_t readWord(uint32_t myAddress)"):]
    body = body[:body.index("return tempWord;")]
    for want in ("PORTF = myAddress & 0xFF", "PORTK = (myAddress >> 8) & 0xFF", "PORTL = (myAddress >> 16) & 0xFF", "((PINA & 0xFF) << 8) | (PINC & 0xFF)"):
        if want not in body:
            errs.append(f"readWord do núcleo não tem '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+\d*) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 44:
        errs.append(f"tabela com {len(rows)} linhas (esperado 44: A1 a A23, D0 a D15 e 5 controles)")
    used = []
    for sig, slot, port, conn in rows:
        c = int(conn)
        used.append(c)
        if cp.get(c) != sig:
            errs.append(f"{sig}: pino {c} do conector é '{cp.get(c)}' no quadro do núcleo")
        if sig in ctl and ctl[sig][1] != c:
            errs.append(f"{sig}: a lista CONTROL PINS diz pino {ctl[sig][1]}, a tabela diz {c}")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig, ctl)}")
        got = pins.get(int(slot), ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")

    fixed = {8: "VCC(+5V)", 36: "VCC(+5V)", 53: "VCC(+5V)", 54: "VCC(+5V)", 1: "GND", 2: "GND", 33: "GND", 59: "GND", 60: "GND"}
    unused = {c: "nc" for c in (4, 5, 9, 55, 56, 57, 58)}
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 61)):
        errs.append("os 60 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e sem ligação)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "**batem com as 44 linhas da tabela**" not in DOC.read_text(encoding="utf-8"):
        errs.append("a seção perdeu o registro da conferência com o PCB do OSCR")
    for e in errs:
        print("ERRO", e)
    print("adaptador Virtual Boy:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} sem ligação conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
