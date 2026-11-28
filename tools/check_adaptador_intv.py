#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Mattel Intellivision (docs/planos/adaptadores.md#adaptador-intv, D265) contra
1. o quadro "Cartridge Pinout" (duas colunas) no começo de firmware/oscr/src/cores/Intellivision.cpp (pino do conector -> sinal);
2. a lista "CONTROL PINS" do mesmo arquivo (sinal -> bit de PORTH -> pino do conector) e o `readData` (DB0 a DB7 em PC e DB8 a DB15 em PA,
   endereço e dado nas mesmas linhas);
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

DOC = secao_doc("intv")
CORE = ROOT / "firmware/oscr/src/cores/Intellivision.cpp"


def core_pinout(text: str) -> dict[int, str]:
    """`//       CBLNK -| 4   3 |- /MSYNC` -> {4: 'CBLNK', 3: '/MSYNC'} (só a primeira palavra de cada rótulo)."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*(.+?)\s+-\|\s*(\d+)\s+(\d+)\s*\|-\s*(.+?)\s*$", line)
        if m:
            out[int(m.group(2))] = m.group(1).split(" ")[0]
            out[int(m.group(3))] = m.group(4).split(" ")[0]
    return out


def core_controls(text: str) -> dict[str, tuple[str, int]]:
    """`// BC1(PH4)   - PIN 41 [ROM PIN 28]` -> {'BC1': ('PH4', 41)}."""
    out: dict[str, tuple[str, int]] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*//\s*(\S+?)\((P[A-Z]\d)\)\s*-\s*PIN (\d+)", line)
        if m:
            out[m.group(1)] = (m.group(2), int(m.group(3)))
    return out


def expected_port(sig: str, ctl: dict[str, tuple[str, int]]) -> str | None:
    m = re.fullmatch(r"DB(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PC{n}" if n < 8 else f"PA{n - 8}"
    return ctl.get(sig, (None, 0))[0]


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 45)):
        errs.append(f"quadro do núcleo com {len(cp)} pinos (esperado 1 a 44)")
    ctl = core_controls(text)
    if ctl != {"/MSYNC": ("PH3", 3), "BC1": ("PH4", 41), "BC2": ("PH5", 39), "BDIR": ("PH6", 37)}:
        errs.append(f"lista CONTROL PINS do núcleo mudou: {ctl}")
    body = text[text.index("uint16_t readData(uint32_t addr)"):]
    body = body[:body.index("return ret;")]
    for want in ("PORTC = addr & 0xFF", "PORTA = (addr >> 8) & 0xFF", "(((PINA & 0xFF) << 8) | (PINC & 0xFF))"):
        if want not in body:
            errs.append(f"readData do núcleo não tem '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+\d*) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 20:
        errs.append(f"tabela com {len(rows)} linhas (esperado 20: DB0 a DB15, /MSYNC, BC1, BC2 e BDIR)")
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

    fixed = {43: "VCC(+5V)", **{c: "GND" for c in (1, 2, 20, 22, 24, 26, 28, 44)}}
    unused = {4: "CBLNK", 6: "EXT", 8: "EXT", 10: "MCLK", 12: "RESET", 14: "SR1", 16: "VOICE", 18: "VOICE", 30: "/BUSAK",
              32: "BC1", 34: "BC2", 36: "BDIR", 38: "BDIR", 40: "BC2", 42: "BC1"}
    for c, want in {**fixed, **unused}.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino {c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 45)):
        errs.append("os 44 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos e sem ligação)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "**batem com as 20 linhas da tabela**" not in DOC.read_text(encoding="utf-8"):
        errs.append("a seção perdeu o registro da conferência com o PCB do OSCR")
    for e in errs:
        print("ERRO", e)
    print("adaptador Intellivision:", "divergências" if errs else f"ok ({len(rows)} linhas, {len(fixed)} fixos e {len(unused)} sem ligação conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
