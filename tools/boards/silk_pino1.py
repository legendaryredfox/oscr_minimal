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


def ocupado(t):
    """o "1" encosta (a menos de 0,1 mm) em pad, furo ou outro silk da face de cima?"""
    sh, folga = t.GetEffectiveShape(pcbnew.F_SilkS), mm(0.1)
    silk = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.F_SilkS]
    for g in b.GetFootprints():
        silk += [i for i in g.GraphicalItems() if i.GetLayer() == pcbnew.F_SilkS and i.m_Uuid.AsString() != t.m_Uuid.AsString()]
        silk += [c for c in g.GetFields() if c.IsVisible() and c.GetLayer() == pcbnew.F_SilkS]
        if any(p.GetEffectiveShape(pcbnew.F_Cu).Collide(sh, folga) or p.GetEffectiveHoleShape().Collide(sh, folga) for p in g.Pads()):
            return True
    return any(i.GetEffectiveShape(pcbnew.F_SilkS).Collide(sh, folga) for i in silk)


LADOS = {"A1": ((-DIST, 0), (0, -DIST), (0, DIST)), "U1": ((0, DIST), (-DIST, 0), (DIST, 0))}      # ordem em que os lugares são tentados
for ref, pinos in (("A1", MEGA), ("U1", ("1",))):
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
        t.SetTextAngleDegrees(0)
        f.Add(t)
        for dx, dy in LADOS[ref]:
            t.SetPosition(pcbnew.VECTOR2I(p.x + mm(dx), p.y + mm(dy)))
            if not ocupado(t):
                break
        else:
            f.Remove(t)
            fora.append(t)
            print(f"{ref}.{n}: sem lugar livre para o 1")
pcbnew.SaveBoard(sys.argv[1], b)
