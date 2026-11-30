#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Bandai WonderSwan (docs/planos/adaptadores.md#adaptador-ws, D268) contra
1. o quadro "Cartridge pinout" no começo de firmware/oscr/src/cores/WonderSwan.cpp (`// C16-C23 : D7-D0`, `// C2,C3,C4,C5 : A14,A9,A10,A8`...);
2. os controles no código do núcleo (`cartOn`, `writeBytePort`, `readBytePort`, `unlockMMC2003`, `readWord`) e o CLK no PE5 do cabeçalho
   (`OPTION_WS_ADAPTER_V2 || OSCR_DUMPER`);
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

DOC = secao_doc("ws")
CORE = ROOT / "firmware/oscr/src/cores/WonderSwan.cpp"
HDR = ROOT / "firmware/oscr/include/cores/WonderSwan.h"

# Controles: sinal da tabela -> (porta, trecho do núcleo que mostra o uso).
CONTROLS = {
    "/RST": ("PH0", "// RST(PH0) and CLK(PE3or5) to LOW"),
    "/CART": ("PH3", "// switch CART(PH3), MMC(PH4) to LOW"),
    "/MMC": ("PH4", "// switch CART(PH3), MMC(PH4) to LOW"),
    "/WE": ("PH5", "// switch WE(PH5) to LOW"),
    "/OE": ("PH6", "// switch OE(PH6) to LOW"),
    "/IO": ("PE4", "// IO? as input with internal pull-up enabled\n    DDRE &= ~(1 << 4);"),
    "INT": ("PG5", "// INT as input with internal pull-up enabled\n    DDRG &= ~(1 << 5);"),
    "CLK": ("PE5", "DDRE |= (1 << WS_CLK_BIT);"),
}


def _seq(a: str, b: str) -> list[str]:
    """`D7`-`D0` ou `A(-1)`-`A2` -> lista de nomes, na ordem do quadro."""
    ma, mb = re.fullmatch(r"([AD])\(?(-?\d+)\)?", a), re.fullmatch(r"([AD])\(?(-?\d+)\)?", b)
    if not ma or not mb or ma.group(1) != mb.group(1):
        raise ValueError(f"faixa de sinais estranha: {a}-{b}")
    x, y = int(ma.group(2)), int(mb.group(2))
    step = 1 if y >= x else -1
    return [f"{ma.group(1)}{n}" for n in range(x, y + step, step)]


def core_pinout(text: str) -> dict[int, str]:
    """Pino do conector -> sinal, do quadro do cabeçalho do núcleo (entre "48P 1.25mm" e a primeira linha que não é do quadro)."""
    out: dict[int, str] = {}
    on = False
    for line in text.splitlines():
        if "48P 1.25mm pitch connector" in line:
            on = True
            continue
        if not on:
            continue
        m = re.match(r"^\s*//\s*(C[\d,C\-\s]+?)\s*:\s*(.+?)\s*$", line)
        if not m:
            break
        left, right = m.group(1).replace(" ", ""), m.group(2)
        if "-" in left:
            a, b = left.split("-")
            pins = list(range(int(a[1:]), int(b[1:]) + 1))
        else:
            pins = [int(p[1:]) for p in left.split(",")]
        name = right.split(" (")[0].split()[0] if not right.startswith("A(") else right.split()[0]
        if "," in name:
            names = name.split(",")
        elif re.fullmatch(r"[AD]\(?-?\d+\)?-[AD]\d+", name):
            a, b = re.fullmatch(r"([AD]\(?-?\d+\)?)-([AD]\d+)", name).groups()
            names = _seq(a, b)
        else:
            names = [name.rstrip("?")] * len(pins)
        if len(names) != len(pins):
            raise ValueError(f"linha do quadro com {len(pins)} pinos e {len(names)} sinais: {line.strip()}")
        for p, n in zip(pins, names):
            if p in out:
                raise ValueError(f"pino C{p} aparece duas vezes no quadro")
            out[p] = n
    return out


def expected_port(sig: str) -> str | None:
    """Bit de endereço de byte: A-1 é o bit 0 (PF0), An é o bit n+1 (PF, PK, PL); D0 a D7 em PC, D8 a D15 em PA; controles pela tabela."""
    m = re.fullmatch(r"A(-?\d+)", sig)
    if m:
        b = int(m.group(1)) + 1
        return f"PF{b}" if b < 8 else f"PK{b - 8}" if b < 16 else f"PL{b - 16}"
    m = re.fullmatch(r"D(\d+)", sig)
    if m:
        n = int(m.group(1))
        return f"PC{n}" if n < 8 else f"PA{n - 8}"
    return CONTROLS.get(sig, (None,))[0]


def main() -> int:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    hdr = HDR.read_text(encoding="utf-8")
    pins = snes_pins()
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 49)):
        errs.append(f"quadro do núcleo com os pinos {sorted(cp)} (esperado 1 a 48)")
    for sig, (port, trecho) in CONTROLS.items():
        if trecho not in text:
            errs.append(f"{sig}: o núcleo não tem mais '{trecho.splitlines()[0]}' ({port})")
    if "#   if defined(OPTION_WS_ADAPTER_V2) || OSCR_DUMPER" not in hdr or "#     define WS_CLK_BIT 5  // USE PE5 as CLK" not in hdr:
        errs.append("WonderSwan.h: o CLK do fork não está mais no PE5 (pino 33 do slot)")
    body = text[text.index("uint16_t readWord(uint32_t addr)"):]
    body = body[:body.index("return ret;")]
    for want in ("PORTF = addr & 0xFF", "PORTK = (addr >> 8) & 0xFF", "PORTL = (addr >> 16) & 0x0F", "PORTH &= ~((1 << 3) | (1 << 6))", "((PINA << 8) | PINC)"):
        if want not in body:
            errs.append(f"readWord do núcleo não tem '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (/?[A-Z]+-?\d*) \| (\d+) \| (P[A-Z]\d) \| C(\d+) \|$", line)
        if m:
            rows.append(m.groups())
    if len(rows) != 44:
        errs.append(f"tabela com {len(rows)} linhas (esperado 44: A-1 a A18, D0 a D15 e 8 controles)")
    used = []
    for sig, slot, port, conn in rows:
        c = int(conn)
        used.append(c)
        if cp.get(c) != sig:
            errs.append(f"{sig}: pino C{c} do conector é '{cp.get(c)}' no quadro do núcleo")
        if expected_port(sig) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig)}")
        got = pins.get(int(slot), ("?", "?"))[1]
        if got != port:
            errs.append(f"{sig}: pino {slot} do slot SNES é {got} no pinmap (tabela diz {port})")

    fixed = {24: "VDD", 25: "VDD", 1: "GND", 48: "GND"}
    for c, want in fixed.items():
        used.append(c)
        if cp.get(c) != want:
            errs.append(f"pino C{c} do conector é '{cp.get(c)}' no quadro (esperado '{want}')")
    if sorted(used) != list(range(1, 49)):
        errs.append("os 48 pinos do conector não aparecem todos uma vez (tabela mais pinos fixos)")
    for p, want in ((5, "GND"), (36, "GND"), (27, "5V (fixo)"), (58, "5V (fixo)")):
        if pins.get(p, ("?", "?"))[0] != want:
            errs.append(f"pino {p} do slot SNES não é '{want}' no pinmap")
    if "setVoltage(OSCR::Voltage::k3V3)" not in text or "VDD (+3.3v)" not in text:
        errs.append("o núcleo não pede mais 3,3 V")
    for e in errs:
        print("ERRO", e)
    print("adaptador WonderSwan:", "divergências" if errs else f"ok ({len(rows)} linhas e {len(fixed)} fixos conferidos)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
