#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Super A'can (docs/planos/adaptadores.md#adaptador-supercan, D276) contra
1. o código do núcleo firmware/oscr/src/cores/SuperAcan.cpp: endereço em PORTF/PORTK/PORTL e dados em PINC/PINA (`readWord`), os controles nomeados
   no `cartOn` (/RST, /CS, C27, R/W, /AS no PH; 6619_124 no PE4; /CARTIN no PG5) e os relógios do Si5351 (CLK1 = CPU, CLK0 = mestre);
2. o pinmap do slot SNES (pino do slot -> net e porta AVR).
O conector (coluna e fileira do slot de NES de 72 pinos) vem dos gerbers do PCB da comunidade (PR #715 do OSCR), lidos uma vez com tools/gerber_net.py
(ver o documento).
3. a pinagem do cartucho original (PCCAR 16003-1B) tirada do esquemático de splash5/superacan-notes (D311): contatos 5 a 30 = posições 6B a 31B,
   39 a 64 = 6A a 31A. É uma segunda fonte, independente do PCB. Sai com 1 se algo divergir."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
from check_adaptador_ngp import snes_pins  # noqa: E402

DOC = secao_doc("supercan")
CORE = ROOT / "firmware/oscr/src/cores/SuperAcan.cpp"

# net do conector CN1 em schematics/PCCAR_16003-1B.sch (https://github.com/splash5/superacan-notes, 63731a2, MIT), por contato do cartucho
CART = {5: "GND", **{16 - i: f"A{i}" for i in range(1, 11)}, **{16 + i: f"D{i}" for i in range(8)}, 24: "R/W", 25: "/AS", 26: "/CS", 27: "C27", 28: "/CARTIN",
        29: "6619_124", 30: "+5V", 39: "+5V", **{29 + i: f"A{i}" for i in range(11, 24)}, **{68 - i: f"D{i}" for i in range(8, 16)}, 61: "CLK1", 62: "/RST", 64: "GND"}


def contato(pos: str) -> int:
    """Posição no slot de 72 pinos do PCB (ex.: 16B) -> contato do cartucho (15)."""
    return int(pos[:-1]) - 1 + (0 if pos[-1] == "B" else 34)


def core_signals(text: str) -> dict[str, str]:
    """Sinal -> porta AVR (ou relógio do Si5351), lido do núcleo."""
    out: dict[str, str] = {}
    rd = text[text.index("uint16_t readWord(uint32_t addr)"):text.index("uint32_t getFlashChipSize")]
    if not all(w in rd for w in ("PORTF = *ptr++;", "PORTK = *ptr++;", "PORTL = *ptr;", "*ptr++ = PINC;", "*ptr = PINA;")):
        raise SystemExit("ERRO readWord do núcleo mudou (endereço em PORTF/K/L, dados em PINC/PINA)")
    for i in range(8):
        out[f"A{i}"], out[f"A{8 + i}"], out[f"A{16 + i}"] = f"PF{i}", f"PK{i}", f"PL{i}"
        out[f"D{i}"], out[f"D{8 + i}"] = f"PC{i}", f"PA{i}"
    on = text[text.index("void cartOn()"):text.index("void cartOff()")]
    for m in re.finditer(r"(/?[A-Z0-9_/]+?)\((P[A-L]\d)\)", on):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r"set_freq\(\d+ULL, SI5351_(CLK\d)\);\s*//\s*(\w+)", on):
        if m.group(2) in ("cpu", "master"):
            out[m.group(1)] = f"{m.group(1)} (Si5351)"
    return out


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    sig = core_signals(text)
    for name, port in (("/RST", "PH0"), ("/CS", "PH3"), ("C27", "PH4"), ("R/W", "PH5"), ("/AS", "PH6"), ("6619_124", "PE4"), ("/CARTIN", "PG5"),
                       ("CLK1", "CLK1 (Si5351)"), ("CLK0", "CLK0 (Si5351)")):
        if sig.get(name) != port:
            errs.append(f"núcleo: {name} em {sig.get(name)} (esperado {port})")
    pins = snes_pins()
    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z0-9_/]+) \| (\d+) \| ([^|]+?) \| (\d+[AB]) \|$", line)
        if m:
            rows.append((m.group(1), int(m.group(2)), m.group(3), m.group(4)))
    if len(rows) != 48:
        errs.append(f"tabela com {len(rows)} linhas (esperado 48: A1 a A23, D0 a D15, 7 controles e 2 relógios)")
    for s, slot, port, conn in rows:
        if sig.get(s) != port:
            errs.append(f"{s}: tabela diz {port}, o núcleo usa {sig.get(s)}")
        net, p = pins.get(slot, ("?", "?"))
        if (p if port.startswith("P") else net) != port:
            errs.append(f"{s}: pino {slot} do slot SNES é {net}/{p} no pinmap (tabela diz {port})")
    for s, _, _, conn in rows:
        if s != "CLK0" and CART.get(contato(conn)) != s:              # CLK0 (33A) fica fora dos 52 contatos do cartucho
            errs.append(f"{s}: posição {conn} é {CART.get(contato(conn))} no esquemático do cartucho")
    faltam = set(CART.values()) - {"GND", "+5V"} - {r[0] for r in rows}
    if faltam:
        errs.append(f"sinais do cartucho sem linha na tabela: {sorted(faltam)}")
    for pos, net in (("6A", "+5V"), ("31B", "+5V"), ("6B", "GND"), ("31A", "GND")):
        if CART[contato(pos)] != net:
            errs.append(f"alimentação: posição {pos} não é {net} no esquemático do cartucho")
    usados = {v for k, v in sig.items() if k != "A0"}                 # A0 (PF0) fica sem ligação: barramento de 16 bits
    if {r[2] for r in rows} != usados:
        errs.append(f"portas da tabela diferentes das do núcleo: {sorted({r[2] for r in rows} ^ usados)}")
    if len({r[3] for r in rows}) != len(rows) or len({r[1] for r in rows}) != len(rows):
        errs.append("pino repetido no slot SNES ou no conector")
    for e in errs:
        print("ERRO", e)
    print("adaptador Super A'can:", "divergências" if errs else f"ok ({len(rows)} linhas, núcleo e pinmap conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
