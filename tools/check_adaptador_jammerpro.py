#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Bandai Little Jammer Pro (docs/planos/adaptadores.md#adaptador-jammerpro, D272) contra
1. o quadro "Cartridge Pinout" no começo de firmware/oscr/src/cores/LittleJammerPro.cpp (um pino por linha: pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal -> porta), os "DATA PINS" (U1 em PORTF, U2 em PORTC) e o SCLK do fork (PA0, D272);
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

DOC = secao_doc("jammerpro")
CORE = ROOT / "firmware/oscr/src/cores/LittleJammerPro.cpp"


def core_pinout(text: str) -> dict[int, str]:
    """Pino do conector -> sinal, do quadro do cabeçalho (`// 5 U1_WP#/ACC`), entre LEFT SIDE e RIGHT SIDE."""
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
    """`// U1_HOLD#    (PH4) - SNES /IRQ` -> {'U1_HOLD#': 'PH4'}, entre CONTROL PINS e DATA PINS."""
    body = text[text.index("CONTROL PINS"):text.index("DATA PINS")]
    return {m.group(1): m.group(2) for m in re.finditer(r"//\s*(\S+?)\s*\((P[A-Z]\d)\)\s*-", body)}


def expected_port(sig: str, ctl: dict[str, str]) -> str | None:
    if sig == "SCLK":
        return "PA0"                                   # o fork tira o SCLK do PH1 (D272)
    m = re.fullmatch(r"U([12])_(?:SO/)?PO(\d)", sig)
    if m:
        return ("PF" if m.group(1) == "1" else "PC") + m.group(2)
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 49)):
        errs.append(f"quadro do núcleo com os pinos {sorted(cp)} (esperado 1 a 48)")
    ctl = core_controls(text)
    want_ctl = {"U1_HOLD#": "PH4", "U1_CS#": "PK0", "U1_SI": "PK1", "U1_WP#/ACC": "PK2", "U2_HOLD#": "PH0", "U2_SI": "PH3", "U2_WP#/ACC": "PH5",
                "U2_CS#": "PH6", "S1": "PK4", "S2": "PK5", "S3": "PK6", "S4": "PK7", "SCLK": "PH1"}
    if ctl != want_ctl:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    if "// U1 D0-D7 (PORTF)" not in text or "// U2 D0-D7 (PORTC)" not in text:
        errs.append("DATA PINS do núcleo mudaram (U1 em PORTF, U2 em PORTC)")
    for want in ("#define CS1_LOW   PORTK &= ~(1 << 0)", "#define CS2_LOW   PORTH &= ~(1 << 6)", "PORTK |= (1 << 1); // U1_SI HIGH;", "PORTH |= (1 << 3); // U2_SI HIGH;",
                 "serBits[i] = (PINF >> 7) & 0x1;", "serBits[i] = (PINC >> 7) & 0x1;"):
        if want not in text:
            errs.append(f"o núcleo não tem mais '{want}'")
    fork = text[text.index("# if OSCR_DUMPER   // fork oscr_minimal (D272): o PH1"):]
    fork = fork[:fork.index("# else")]
    for want in ("#define SCLK_LOW    PORTA &= ~(1 << 0)", "#define SCLK_HIGH   PORTA |= (1 << 0)", "#define SCLK_TOGGLE PORTA ^= (1 << 0)"):
        if want not in fork:
            errs.append(f"o SCLK do fork não está no PA0: falta '{want}'")
    if any(re.search(r"PORTH\s*[&|^]=\s*~?\(1 << 1\)", l) for l in text.splitlines() if "#define SCLK_" not in l):
        errs.append("o núcleo ainda mexe no PH1 direto (fora das macros SCLK_*)")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z0-9_#/]+) \| (\d+) \| (P[A-Z]\d) \| ([\d, ]+) \|$", line)
        if m:
            rows.append((m.group(1), int(m.group(2)), m.group(3), [int(c) for c in m.group(4).split(",")]))
    if len(rows) != 29:
        errs.append(f"tabela com {len(rows)} linhas (esperado 29: 16 saídas de dados, 8 controles, SCLK e S1 a S4)")
    used: list[int] = []
    for sig, slot, port, conns in rows:
        for c in conns:
            used.append(c)
            name = cp.get(c, "")
            ok = name in ("U1_SCLK", "U2_SCLK") if sig == "SCLK" else (name == sig or name == f"{sig} (GND)")
            if not ok:
                errs.append(f"{sig}: pino {c} do conector é '{name}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo (com o fork) usa {expected_port(sig, ctl)}")
        got = pins.get(slot, ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")
    fixed = {c: "VCC (+3V)" for c in (23, 24, 25, 26)} | {c: "GND" for c in (1, 2, 47, 48)}
    for c, want in fixed.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 49)):
        errs.append("os 48 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if pins.get(57, ("?", "?"))[0] != "CLK1 (Si5351)":
        errs.append("o pino 57 do slot SNES não é mais o CLK1 do Si5351: rever o SCLK no PA0 (D272)")
    if "setVoltage(OSCR::Voltage::k3V3)" not in text:
        errs.append("o núcleo não pede mais 3,3 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador Little Jammer Pro:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos conferidos; SCLK no PA0)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
