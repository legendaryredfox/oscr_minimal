#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silk da face de cima: um "1" ao lado do primeiro pino (da esquerda, ou o de cima no 2x18) de cada grupo de pinos do Mega e do soquete do Si5351 (D315).

Os "1" são textos dos footprints A1 e U1 da placa dada. Idempotente: troca os que já existirem.
Uso: /usr/bin/python3 tools/boards/silk_pino1.py <placa.kicad_pcb>"""
import sys
import pcbnew

mm = pcbnew.FromMM
DIST = 1.9                                                       # mm, do centro do pino ao centro do "1"
MEGA = ("SCL", "D7", "D14", "IORF", "A0", "A8", "5V3")           # primeiro pino de cada grupo (os grupos de silk_mega.py)

b = pcbnew.LoadBoard(sys.argv[1])
fora = []                                                        # sem isto o coletor do Python apaga o texto e derruba o pcbnew
for ref, pinos, (dx, dy) in (("A1", MEGA, (-DIST, 0)), ("U1", ("1",), (0, DIST))):
    f = b.FindFootprintByReference(ref)
    for g in list(f.GraphicalItems()):
        if g.GetClass() == "PCB_TEXT" and g.GetText() == "1" and g.GetLayer() == pcbnew.F_SilkS:
            f.Remove(g)
            fora.append(g)
    for n in pinos:
        p = f.FindPadByNumber(n).GetPosition()
        t = pcbnew.PCB_TEXT(f)
        t.SetText("1")
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        t.SetTextThickness(mm(0.15))
        t.SetPosition(pcbnew.VECTOR2I(p.x + mm(dx), p.y + mm(dy)))
        t.SetTextAngleDegrees(0)
        f.Add(t)
pcbnew.SaveBoard(sys.argv[1], b)
