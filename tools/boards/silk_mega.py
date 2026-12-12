#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silk da face de baixo: um retângulo em volta de cada grupo de pinos do Arduino Mega (D295), como o que os slots têm na face de cima.

Os retângulos são desenhos do footprint do Mega (B.SilkS): entram nas cópias A1 dos PCBs dados e, com --lib, nos dois footprints de boards/_lib.
Idempotente: troca os retângulos que já existirem.
Uso: /usr/bin/python3 tools/boards/silk_mega.py [--lib] [placa.kicad_pcb ...]"""
import sys
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
MARGEM, TRACO = 1.27, 0.15          # mm, do centro dos pinos ao retângulo; largura da linha (a dos slots)
mm = pcbnew.FromMM
GRUPOS = (("SCL", "D8"), ("D7", "D0"), ("D14", "D21"), ("IORF", "VIN"), ("A0", "A7"), ("A8", "A15"), ("5V3", "GND6"))      # pinos das pontas
FORA = []


def desenha(f):
    for g in list(f.GraphicalItems()):
        if g.GetLayer() == pcbnew.B_SilkS and g.GetClass() in ("PCB_SHAPE", "FP_SHAPE"):
            f.Remove(g)
            FORA.append(g)          # sem isto o coletor do Python apaga o desenho e derruba o pcbnew
    m = mm(MARGEM)
    for grupo in GRUPOS:
        a, b = (f.FindPadByNumber(n).GetPosition() for n in grupo)
        s = pcbnew.PCB_SHAPE(f)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetLayer(pcbnew.B_SilkS)
        s.SetWidth(mm(TRACO))
        s.SetFilled(False)
        s.SetStart(pcbnew.VECTOR2I(min(a.x, b.x) - m, min(a.y, b.y) - m))
        s.SetEnd(pcbnew.VECTOR2I(max(a.x, b.x) + m, max(a.y, b.y) + m))
        f.Add(s)


args = sys.argv[1:]
if "--lib" in args:
    args.remove("--lib")
    lib = str(ROOT / "boards/_lib/dumper.pretty")
    for nome in ("Mega2560_R3_Shield", "Mega2560_R3_Shield_4MH"):
        f = pcbnew.FootprintLoad(lib, nome)
        desenha(f)
        pcbnew.FootprintSave(lib, f)
for arq in args:
    b = pcbnew.LoadBoard(arq)
    f = b.FindFootprintByReference("A1")
    desenha(f)
    pcbnew.SaveBoard(arq, b)
