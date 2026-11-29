#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do PC Engine / TurboGrafx-16 (docs/planos/adaptadores.md#adaptador-pce, D267) contra
1. o pinmap do slot SNES (pino do slot -> porta AVR);
2. as portas que o núcleo firmware/oscr/src/cores/PCEngine.cpp conduz e lê (`set_address`, `read_byte`, `write_byte`, `pin_read_write`, `cartOn`):
   A0 a A7 em PF, A8 a A15 em PK, A16 a A19 em PL0 a PL3, /CS no PL4, D0 a D7 em PC, RD no PH3, WR no PH5, RESET no PH0, /IRQ no PH4;
3. com `--gerbers DIR`, os gerbers do PCB corrigido da discussão sanni/cartreader#345 (pce_adapter.GTL e .GBL do higashis): refaz a extração
   com tools/gerber_net.py (posição 1 a 38 da esquerda para a direita; dedos do SNES 1 a 31 em cima e 32 a 62 embaixo) e compara.
O núcleo não tem quadro de pinagem do HuCard: a posição no conector vem dos gerbers (D267). Sai com 1 se algo divergir."""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
from check_adaptador_ngp import snes_pins  # noqa: E402

DOC = secao_doc("pce")
CORE = ROOT / "firmware/oscr/src/cores/PCEngine.cpp"


def expected_port(sig: str) -> str | None:
    m = re.fullmatch(r"([AD])(\d+)", sig)
    if m:
        n = int(m.group(2))
        if m.group(1) == "D":
            return f"PC{n}" if n < 8 else None
        return f"PF{n}" if n < 8 else f"PK{n - 8}" if n < 16 else f"PL{n - 16}" if n < 20 else None
    if re.fullmatch(r"PL[567]", sig):
        return sig
    return {"/CS": "PL4", "RD": "PH3", "WR": "PH5", "RESET": "PH0", "/IRQ": "PH4"}.get(sig)


def check_core(text: str, errs: list[str]) -> None:
    sa = text[text.index("void set_address(uint32_t address)"):]
    sa = sa[:sa.index("}")]
    for want in ("PORTF = address & 0xFF", "PORTK = (address >> 8) & 0xFF", "PORTL = (PORTL & 0xF0) | ((address >> 16) & 0x0F)"):
        if want not in sa:
            errs.append(f"set_address do núcleo não tem '{want}'")
    prw = text[text.index("void pin_read_write(void)"):text.index("void reset_cart()")]
    for want in ("DDRL |= (1 << 4)", "DDRH |= (1 << 0) | (1 << 3) | (1 << 5)", "DDRH &= ~(1 << 4)", "DDRC = 0x00"):
        if want not in prw:
            errs.append(f"pin_read_write do núcleo não tem '{want}'")
    cs = text[text.index("void set_cs_rd_low()"):text.index("uint8_t read_byte(uint32_t address)")]
    if "PORTL &= ~(1 << 4)" not in cs or "PORTH &= ~(1 << 3)" not in cs:
        errs.append("set_cs_rd_low do núcleo não baixa PL4 (/CS) e PH3 (RD)")
    wb = text[text.index("void write_byte(uint32_t address, uint8_t data)"):text.index("void detect_rom_size()")]
    if "PORTH &= ~(1 << 5)" not in wb:
        errs.append("write_byte do núcleo não baixa PH5 (WR)")
    if "ret = PINC;" not in text:
        errs.append("read_byte do núcleo não lê PINC")


def from_gerbers(d: Path) -> dict[int, set[int]]:
    """Posição do conector (1 a 38) -> pinos do slot SNES ligados, pelos gerbers do higashis (dedos: abertura 11; furos: abertura 12)."""
    import gerber_net as g
    nodes, find, layers = g.main(str(d / "pce_adapter.GTL"), str(d / "pce_adapter.GBL"), [11, 12])
    pads = [(p, L, nodes[p][2], round(x, 2), round(y, 2)) for L, (ps, _) in layers.items() for p, x, y, w, h in ps]
    par: dict[int, int] = {}

    def f(a: int) -> int:
        while par.get(a, a) != a:
            a = par[a]
        return a
    pos = defaultdict(list)
    for p, L, ap, x, y in pads:
        if ap == 12:
            pos[(x, y)].append(find(p))
    for ps in pos.values():
        for q in ps[1:]:
            par[f(ps[0])] = f(q)
    fx = sorted({x for p, L, ap, x, y in pads if ap == 11})
    hx = sorted({x for (x, y) in pos})
    net: dict[int, list[set]] = defaultdict(lambda: [set(), set()])
    for p, L, ap, x, y in pads:
        r = f(find(p))
        if ap == 11:
            net[r][0].add(fx.index(x) + 1 + (0 if L == "T" else 31))
        else:
            net[r][1].add(hx.index(x) + 1)
    out: dict[int, set[int]] = {}
    for s, h in net.values():
        for c in h:
            out[c] = s
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gerbers", type=Path, help="pasta com pce_adapter.GTL e pce_adapter.GBL (PCE_adapter_GERBER_2.zip)")
    a = ap.parse_args()
    errs: list[str] = []
    pins = snes_pins()
    check_core(CORE.read_text(encoding="utf-8"), errs)
    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+\d*) \| (\d+) \| (P[A-Z]\d) \| (\d+) \|$", line)
        if m:
            rows.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4))))
    if len(rows) != 36:
        errs.append(f"tabela com {len(rows)} linhas (esperado 36: 38 posições menos +5V e GND)")
    sigs = [r[0] for r in rows]
    want_sigs = {f"A{i}" for i in range(20)} | {f"D{i}" for i in range(8)} | {"/CS", "RD", "WR", "RESET", "/IRQ", "PL5", "PL6", "PL7"}
    if set(sigs) != want_sigs or len(sigs) != len(set(sigs)):
        errs.append(f"sinais da tabela diferentes do esperado: faltam {sorted(want_sigs - set(sigs))}, sobram {sorted(set(sigs) - want_sigs)}")
    table: dict[int, set[int]] = {1: {27, 58}, 21: {5, 36}}
    for sig, slot, port, conn in rows:
        table[conn] = {slot}
        if expected_port(sig) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig)}")
        got = pins.get(slot, ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")
    if sorted(table) != list(range(1, 39)):
        errs.append("as 38 posições do conector não aparecem todas uma vez (tabela mais +5V e GND)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "**As 38 posições batem com a tabela abaixo**" not in DOC.read_text(encoding="utf-8"):
        errs.append("a seção perdeu o registro da conferência com os gerbers")
    if a.gerbers:
        gb = from_gerbers(a.gerbers)
        for c in range(1, 39):
            if gb.get(c, set()) != table.get(c, set()):
                errs.append(f"posição {c}: gerbers ligam ao slot {sorted(gb.get(c, set()))}, a tabela diz {sorted(table.get(c, set()))}")
    for e in errs:
        print("ERRO", e)
    extra = " e gerbers" if a.gerbers else ""
    print("adaptador PC Engine:", "divergências" if errs else f"ok ({len(rows)} linhas, +5V e GND, núcleo{extra} conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
