#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere docs/planos/adaptadores.md#adaptador-jaguar (D211, D281) contra o pinmap do slot SNES de todas as placas que o têm: os pinos que a tabela lista batem
com as portas; o SER do 74HC595 está no PJ0 (pino 4) no fork do núcleo (D281), porque o PE3 do upstream não chega ao slot SNES e o slot Mega Drive não tem PL7.
Sai com 1 se algo divergir; se o PE3 chegar ao slot SNES, avisa que o desvio da D281 pode ser desfeito."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
PINMAP = ROOT / "boards/16_and_8_bits/docs/pinmap.md"
CORE = ROOT / "firmware/oscr/src/cores/AtariJaguar.cpp"
DOC = secao_doc("jaguar")


def section(prefix: str, pinmap: Path = PINMAP) -> dict[str, str]:
    out: dict[str, str] = {}
    on = False
    for line in pinmap.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            on = line.startswith("## " + prefix)
            continue
        m = re.match(r"^\| (\S+) \| [^|]+ \| [^|]+ \| ([^|]+) \|", line)
        if on and m:
            out[m.group(1)] = m.group(2).strip()
    return out


def main() -> int:
    errs: list[str] = []
    snes, md = section("SNES"), section("Mega Drive")
    by_port_snes = {p: k for k, p in snes.items()}
    by_port_md = {p: k for k, p in md.items()}
    doc = DOC.read_text(encoding="utf-8")
    groups = {"PF": range(8), "PK": range(8), "PL": range(8), "PC": range(8)}
    rows = re.findall(r"^\| ([^|]+) \| (P[A-Z]\d(?: a P[A-Z]\d)?) \| ([\d, ]+) \|$", doc, re.M)
    if len(rows) != 15:
        errs.append(f"tabela com {len(rows)} linhas (esperado 15)")
    if ("SER do 74HC595 (fork, D281)", "PJ0", "4") not in rows:
        errs.append("a tabela não tem o SER no PJ0, pino 4")
    for sig, ports, pins in rows:
        plist = [int(x) for x in pins.replace(" ", "").split(",")]
        if " a " in ports:
            a, b = ports.split(" a ")
            names = [f"{a[:2]}{i}" for i in range(int(a[2]), int(b[2]) + 1)]
        else:
            names = [ports]
        if len(names) != len(plist):
            errs.append(f"{sig}: {len(names)} portas e {len(plist)} pinos")
            continue
        for n, pin in zip(names, plist):
            if snes.get(str(pin)) != n:
                errs.append(f"{sig}: pino {pin} do slot SNES é {snes.get(str(pin))} no pinmap (tabela diz {n})")
    # as outras placas com slot SNES têm a mesma pinagem nos pinos da tabela
    for pm in sorted(ROOT.glob("boards/*/docs/pinmap.md")):
        other = section("SNES", pm)
        if not other or pm == PINMAP:
            continue
        for sig, ports, pins in rows:
            for pin in pins.replace(" ", "").split(","):
                if other.get(pin) != snes.get(pin):
                    errs.append(f"{pm.relative_to(ROOT)}: pino {pin} do slot SNES é {other.get(pin)} (16_and_8_bits: {snes.get(pin)})")
    # o SER no PJ0 (D281)
    core = CORE.read_text(encoding="utf-8")
    fork = core[core.index("# if OSCR_DUMPER   // fork oscr_minimal (D281): nenhum slot"):]
    fork = fork[:fork.index("# else")]
    for want in ("#define SER_CLEAR PORTJ &= ~(1 << 0);", "#define SER_SET PORTJ |= (1 << 0);"):
        if want not in fork:
            errs.append(f"o fork do núcleo não tem '{want}'")
    on = core[core.index("void cartOn()"):core.index("void cartOff()")] if "void cartOff()" in core else core[core.index("void cartOn()"):]
    if "DDRJ |= (1 << 0);" not in on:
        errs.append("o `cartOn` do fork não põe o PJ0 como saída")
    if "PE3" in by_port_snes:
        errs.append("PE3 chegou ao slot SNES: o SER pode voltar ao PE3 do upstream (desfazer a D281)")
    if "PL7" in by_port_md:
        errs.append("PL7 chegou ao slot Mega Drive: rever a D281")
    if "PL7" not in by_port_snes or "PJ0" not in by_port_snes:
        errs.append("PL7 e PJ0 deveriam estar no slot SNES")
    if "PENDENTE" in doc:
        errs.append("o documento ainda se declara PENDENTE")
    for e in errs:
        print("ERRO", e)
    print("adaptador Atari Jaguar:", "divergências" if errs else "ok (15 linhas; SER no PJ0, pino 4, D281)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
