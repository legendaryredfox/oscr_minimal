#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do LeapFrog Leapster (docs/planos/adaptadores.md#adaptador-leapster, D278) contra
1. o quadro "60P 1.27mm pitch connector" no começo de firmware/oscr/src/cores/Leapster.cpp (`//  SINAL -| nB  nA |- SINAL`);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal -> porta), os comentários de endereço e dados do `cartOn` e o SCL do fork (PG5, D278);
3. o pinmap do slot SNES (pino do slot -> porta AVR);
4. as ligações do PCB da comunidade (`Leapster.Adapter.zip`, lidas uma vez com tools/gerber_net.py; tabela PCB abaixo).
Sai com 1 se algo divergir."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
from check_adaptador_ngp import snes_pins  # noqa: E402

DOC = secao_doc("leapster")
CORE = ROOT / "firmware/oscr/src/cores/Leapster.cpp"

# Posição do conector -> pino do slot SNES no PCB da comunidade (gerbers leap.GTL e leap.GBL, SHA-256 do zip 8f2273c1…76ab; D278).
# GND (5 e 36) e VCC (27 e 58) ficam de fora: aqui o VCC vem do LDO e parte do GND do PCB é plano.
PCB = {"3A": 50, "4A": 30, "5A": 51, "6A": 21, "7A": 59, "9A": 20, "10A": 28, "12A": 34, "13A": 49, "14A": 47, "15A": 48, "16A": 41,
       "17A": 40, "18A": 39, "19A": 38, "20A": 14, "21A": 13, "22A": 12, "23A": 11, "24A": 10, "25A": 42, "26A": 43, "27A": 46,
       "29A": 26, "30A": 57,
       "3B": 60, "4B": 22, "5B": 29, "7B": 61, "9B": 52, "10B": 3, "11B": 53, "12B": 19, "13B": 33, "15B": 4, "16B": 23, "17B": 17,
       "18B": 16, "19B": 15, "21B": 37, "22B": 6, "23B": 7, "24B": 8, "25B": 9, "26B": 44, "27B": 45, "28B": 54, "29B": 18}
CTL_NAMES = {"EEPROM WP": "EEP_WP", "EEPROM SCL": "EEP_SCL", "EEPROM SDA": "EEP_SDA", "OE": "OE", "WE": "WE", "CE": "CE", "BYTE": "BYTE", "FLASH CE": "FLA_CE"}


def core_pinout(text: str) -> dict[str, str]:
    """Posição ('1A', '1B'...) -> sinal, do quadro `//       VCC -| 1B   1A |- VCC`."""
    out: dict[str, str] = {}
    for m in re.finditer(r"//\s*(\S+)\s*-\|\s*(\d+)B\s+(\d+)A\s*\|-\s*(\S+)", text):
        out[m.group(2) + "B"] = m.group(1)
        out[m.group(3) + "A"] = m.group(4)
    return out


def core_controls(text: str) -> dict[str, str]:
    """`// EEPROM WP (PH0) - SNES /RESET` -> {'EEP_WP': 'PH0'}, entre CONTROL PINS e o fim do bloco de comentários."""
    body = text[text.index("// CONTROL PINS:"):text.index("using OSCR::Databases")]
    return {CTL_NAMES.get(m.group(1), m.group(1)): m.group(2) for m in re.finditer(r"//\s*(.+?)\s*\((P[A-Z]\d)\)\s*-", body)}


def expected_port(sig: str, ctl: dict[str, str]) -> str | None:
    if sig == "EEP_SCL":
        return "PG5"                                   # o fork tira o SCL do PH1 (D278)
    m = re.fullmatch(r"([AD])(\d+)", sig)
    if m:
        n = int(m.group(2))
        if m.group(1) == "D":
            return ("PC" if n < 8 else "PA") + str(n % 8)
        return ("PF", "PK", "PL")[n // 8] + str(n % 8) if n < 24 else None
    return ctl.get(sig)


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    want_pos = {f"{n}{s}" for n in range(1, 31) for s in "AB"}
    if set(cp) != want_pos:
        errs.append(f"quadro do núcleo com {len(cp)} posições (esperado 60, 1A a 30B)")
    ctl = core_controls(text)
    want_ctl = {"EEP_WP": "PH0", "EEP_SCL": "PH1", "EEP_SDA": "PH4", "OE": "PH3", "WE": "PH5", "CE": "PH6", "BYTE": "PE5", "FLA_CE": "PJ0"}
    if ctl != want_ctl:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    for want in ("DDRF = 0xFF;  // Address A0-A7", "DDRK = 0xFF;  // Address A8-A15", "DDRL = 0xFF;  // Address A16-A23",
                 "DDRC = 0x00;  // D0-D7 [INPUT]", "DDRA = 0x00;  // D8-D15 [INPUT]",
                 "#define OE_LOW PORTH &= ~(1<<3)", "#define WE_LOW PORTH &= ~(1<<5)", "#define CE_LOW PORTH &= ~(1<<6)",
                 "#define BYTE_LOW PORTE &= ~(1<<5)", "#define WP_LOW PORTH &= ~(1<<0)", "#define SDA_LOW PORTH &= ~(1<<4)",
                 "#define FL_CE_LOW PORTJ &= ~(1<<0)", "eepStatus = ((PINH & 0x10) >> 4); // SDA = PORTH4"):
        if want not in text:
            errs.append(f"o núcleo não tem mais '{want}'")
    fork = text[text.index("# if OSCR_DUMPER   // fork oscr_minimal (D278): o PH1"):]
    fork = fork[:fork.index("# else")]
    for want in ("#define SCL_HIGH PORTG |= (1<<5)", "#define SCL_LOW PORTG &= ~(1<<5)"):
        if want not in fork:
            errs.append(f"o SCL do fork não está no PG5: falta '{want}'")
    on = text[text.index("void cartOn()"):text.index("void cartOff()")]
    if "DDRG |= (1<<5);" not in on or "PORTG |= (1<<5);" not in on:
        errs.append("o `cartOn` do fork não deixa o PG5 como saída alta")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z][A-Z0-9_]*) \| (\d+) \| (P[A-Z]\d) \| (\d+[AB]) \|$", line)
        if m:
            rows.append((m.group(1), int(m.group(2)), m.group(3), m.group(4)))
    if len(rows) != 48:
        errs.append(f"tabela com {len(rows)} linhas (esperado 48: 24 de endereço, 16 de dados e 8 de controle)")
    used: list[str] = []
    for sig, slot, port, pos in rows:
        used.append(pos)
        if cp.get(pos) != sig:
            errs.append(f"{sig}: a posição {pos} do conector é '{cp.get(pos)}' no quadro do núcleo")
        if expected_port(sig, ctl) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo (com o fork) usa {expected_port(sig, ctl)}")
        got = pins.get(slot, ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")
        want_pcb = 57 if sig == "EEP_SCL" else slot             # a única diferença do PCB da comunidade: o SCL (D278)
        if PCB.get(pos) != want_pcb:
            errs.append(f"{sig}: a posição {pos} vai ao pino {PCB.get(pos)} no PCB da comunidade (esperado {want_pcb})")
    sigs = [r[0] for r in rows]
    if len(sigs) != len(set(sigs)):
        errs.append("sinal repetido na tabela")
    if set(PCB) != {r[3] for r in rows}:
        errs.append("as posições com sinal no PCB da comunidade não são as da tabela")
    fixed = {"1A": "VCC", "1B": "VCC"} | {p: "GND" for p in ("2A", "11A", "28A", "6B", "20B")} | {p: "nc" for p in ("8A", "2B", "8B", "14B", "30B")}
    for pos, want in fixed.items():
        used.append(pos)
        if cp.get(pos) != want:
            errs.append(f"posição {pos} do conector é '{cp.get(pos)}' no quadro (esperado '{want}')")
    if sorted(used) != sorted(want_pos):
        errs.append("as 60 posições do conector não aparecem todas uma vez (tabela mais posições fixas)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if pins.get(57, ("?", "?"))[0] != "CLK1 (Si5351)":
        errs.append("o pino 57 do slot SNES não é mais o CLK1 do Si5351: rever o SCL no PG5 (D278)")
    if "setVoltage(OSCR::Voltage::k3V3)" not in text:
        errs.append("o núcleo não pede mais 3,3 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador Leapster:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos conferidos; SCL no PG5; PCB da comunidade igual fora o SCL)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
