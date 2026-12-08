#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Texas Instruments TI-99/4A (docs/planos/adaptadores.md#adaptador-ti99, D273) contra
1. o quadro "Cartridge Pinout" no começo de firmware/oscr/src/cores/TI99.cpp (desenho em duas colunas: `Sinal -| par ímpar |- Sinal`);
2. a lista "CONTROL PINS" do mesmo arquivo, o `readROM` (endereço em PORTF e PORTK, dados em PINC) com os bits invertidos do TI-99 e o GRC do fork (PL7, D290);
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

DOC = secao_doc("ti99")
CORE = ROOT / "firmware/oscr/src/cores/TI99.cpp"


def core_pinout(text: str) -> dict[int, str]:
    """`//            Vss -| 36 35 |- GND` -> {36: 'Vss', 35: 'GND'}."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        m = re.search(r"(\S+)\s+-\|\s*(\d+)\s+(\d+)\s*\|-\s*(\S+)", line) if line.lstrip().startswith("//") else None
        if m:
            out[int(m.group(2))] = m.group(1)
            out[int(m.group(3))] = m.group(4)
    return out


def core_controls(text: str) -> dict[str, str]:
    """`// RESET(PH0) - SNES RESET` -> {'RESET': 'PH0'}; `/GS` vira `GS*` e `/ROMS` vira `ROMS*`, como no quadro."""
    body = text[text.index("CONTROL PINS"):text.index("/GS = LOW")]
    out = {}
    for m in re.finditer(r"//\s*(/?)(\w+)\((P[A-Z]\d)\)\s*-", body):
        out[m.group(2) + ("*" if m.group(1) else "")] = m.group(3)
    return out


def expected_port(sig: str, ctl: dict[str, str]) -> str | None:
    if sig == "GRC":
        return "PL7"                                   # o fork tira o GRC do PH1 (D273, D290)
    m = re.fullmatch(r"A(\d+)(?:/OUT)?", sig)
    if m:
        b = 15 - int(m.group(1))                        # A0 é o bit mais significativo no TI-99
        return f"PF{b}" if b < 8 else f"PK{b - 8}"
    m = re.fullmatch(r"D(\d)", sig)
    if m:
        return f"PC{7 - int(m.group(1))}"
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 37)):
        errs.append(f"quadro do núcleo com os pinos {sorted(cp)} (esperado 1 a 36)")
    ctl = core_controls(text)
    want = {"RESET": "PH0", "GRC": "PH1", "GS*": "PH3", "DBIN": "PH4", "WE*": "PH5", "ROMS*": "PH6", "GR": "PL0"}
    if ctl != want:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint8_t readROM(uint16_t addr)"):]
    body = body[:body.index("return ret;")]
    for w in ("PORTF = addr & 0xFF", "PORTK = (addr >> 8) & 0xFF", "PINC"):
        if w not in body:
            errs.append(f"readROM do núcleo não tem '{w}'")
    if "#define GROM_DATA PORTF &= ~(1 << 1) // A14/MO LOW" not in text:
        errs.append("A14/MO não está mais no PF1")
    fork = text[text.index("# if OSCR_DUMPER   // fork oscr_minimal (D273, D290): o PH1"):]
    fork = fork[:fork.index("# else")]
    if "#define GRC_TOGGLE PORTL ^= (1 << 7)" not in fork:
        errs.append("o GRC do fork não está no PL7")
    if "DDRL = 0xFE;" not in text:
        errs.append("o cartOn do núcleo não deixa mais o PL7 como saída (DDRL = 0xFE)")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z0-9*/]+) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4))))
    if len(rows) != 28:
        errs.append(f"tabela com {len(rows)} linhas (esperado 28: A3 a A15, D0 a D7 e 7 controles)")
    used = []
    for sig, slot, port, c in rows:
        used.append(c)
        if cp.get(c) != sig:
            errs.append(f"{sig}: pino {c} do conector é '{cp.get(c)}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo (com o fork) usa {expected_port(sig, ctl)}")
        got = pins.get(slot, ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")
    fixed = {19: "+5V", 2: "GND", 35: "GND", 33: "Vss", 36: "Vss", 29: "-5V", 4: "CRUCLK*", 6: "CRUIN"}
    for c, w in fixed.items():
        used.append(c)
        if cp.get(c) != w:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{w}')")
    if sorted(used) != list(range(1, 37)):
        errs.append("os 36 pinos do conector não aparecem todos uma vez (tabela, fixos e sem ligação)")
    if pins.get(57, ("?", "?"))[0] != "CLK1 (Si5351)":
        errs.append("o pino 57 do slot SNES não é mais o CLK1 do Si5351: rever o GRC no PL7 (D290)")
    src = (ROOT / "firmware/oscr/src/dumper/Dumper.cpp").read_text(encoding="utf-8")
    for fn in ("ti99Probe", "ti99Read"):
        m = re.search(rf"\n    \w+ {fn}\([^)]*\)\n    \{{\n(.*?)\n    \}}\n", src, re.S)
        if not m or "floatPin57();" not in m.group(1):
            errs.append(f"{fn} da costura não chama floatPin57() (D291)")
    if "SI5351_CLK_DISABLE_HI_Z" not in src:
        errs.append("floatPin57 da costura não solta mais o CLK1 (D291)")
    if "setVoltage(OSCR::Voltage::k5V)" not in text:
        errs.append("o núcleo não pede mais 5 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador TI-99/4A:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e sem ligação conferidos; GRC no PL7)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
