#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Commodore 64 (docs/planos/adaptadores.md#adaptador-c64, D257) contra
1. o quadro "Cartridge Pinout" (duas colunas) no começo de firmware/oscr/src/cores/Commodore64.cpp (pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal -> porta AVR), o `readData` (A0-A7 em PORTF, A8-A15 em PORTK, dados em PINC),
   os `#define` de ROML, ROMH, IO1 e IO2 (PORTL) e o `cartOn` (com o Si5351, o PHI2 é a saída CLK1, que no slot SNES vai ao pino 57);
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
from check_adaptador_vic20 import core_controls, core_pinout  # noqa: E402

DOC = secao_doc("c64")
CORE = ROOT / "firmware/oscr/src/cores/Commodore64.cpp"
LETTERS = list("ABCDEFHJKLMNPRSTUVWXYZ")          # o conector não tem G, I, O e Q
ALL_PINS = [str(n) for n in range(1, 23)] + LETTERS
CONTROLS = {"/RESET": "PH0", "PHI2": "PH1", "/GAME": "PH3", "/EXROM": "PH4", "R/W": "PH6",
            "/ROML": "PL0", "/ROMH": "PL1", "/IO1": "PL2", "/IO2": "PL3"}


def expected_port(sig: str, ctl: dict[str, str]) -> str | None:
    m = re.fullmatch(r"A(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PF{n}" if n < 8 else f"PK{n - 8}"
    m = re.fullmatch(r"D(\d)", sig)
    if m:
        return f"PC{m.group(1)}"
    if sig == "PHI2":
        return "CLK1"                                 # com ENABLE_CLOCKGEN o `cartOn` liga a CLK1 e não usa o PH1
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != sorted(ALL_PINS):
        errs.append(f"quadro do núcleo com {len(cp)} pinos (esperado 44: 1 a 22 e A a Z sem G, I, O e Q)")
    ctl = core_controls(text)
    if ctl != CONTROLS:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint8_t readData(uint16_t addr)"):]
    body = body[:body.index("return ret;")]
    for want in ("PORTF = addr & 0xFF", "PORTK = (addr >> 8) & 0xFF", "PINC"):
        if want not in body:
            errs.append(f"readData do núcleo não tem '{want}'")
    for name, bit in (("ROML", 0), ("ROMH", 1), ("IO1", 2), ("IO2", 3)):
        if f"#define {name}_ENABLE PORTL &= ~(1 << {bit})" not in text:
            errs.append(f"o núcleo não define mais {name} no PL{bit}")
    on = text[text.index("void cartOn()"):text.index("void cartOff()")]
    if "set_freq(100000000ULL, SI5351_CLK1)" not in on or "output_enable(SI5351_CLK1, 1)" not in on:
        errs.append("o cartOn do núcleo não liga mais a CLK1 do Si5351 a 1 MHz (PHI2)")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z][A-Z0-9/]*) \| (\d+) \| (P[A-Z]\d|CLK1) \| (\d+|[A-Z]) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 33:
        errs.append(f"tabela com {len(rows)} linhas (esperado 33: A0-A15, D0-D7 e 9 controles)")
    used = []
    for sig, slot, port, conn in rows:
        used.append(conn)
        if cp.get(conn) != sig:
            errs.append(f"{sig}: pino {conn} do conector é '{cp.get(conn)}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig, ctl)}")
        got = pins.get(int(slot), ("?", "?"))
        if port == "CLK1":
            if not got[0].startswith("CLK1"):
                errs.append(f"{sig}: pino {slot} do slot SNES é {got[0]} no pinmap (tabela diz CLK1 do Si5351)")
        elif got[1] != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got[1]} no pinmap (tabela diz {port})")

    fixed = {"2": "+5VDC", "3": "+5VDC", "1": "GND", "22": "GND", "A": "GND", "Z": "GND"}
    unused = {"4": "/IRQ", "6": "DOTCLK", "12": "BA", "13": "/DMA", "D": "/NMI"}     # o núcleo não conduz (ver o plano)
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != sorted(ALL_PINS):
        errs.append("os 44 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e não conduzidos)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    pm = (ROOT / "boards/16_and_8_bits/docs/pinmap.md").read_text(encoding="utf-8")
    if "| Pull-up 1kΩ VCC→D7 (linha /IRQ do SNES) | D7 (PH4) |" not in pm:
        errs.append("o pinmap não tem mais o pull-up de 1 kΩ do D7 (/IRQ do SNES), que faz o pull-up do /EXROM (D259)")
    for e in errs:
        print("ERRO", e)
    print("adaptador C64:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} não conduzidos conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
