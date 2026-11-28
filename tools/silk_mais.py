#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silk: um "+" pequeno do lado positivo de cada peça polarizada (pedido do usuário, 2026-11-28, D251), para facilitar a montagem.

O "+" vira texto do próprio footprint (anda com a peça), em F.SilkS, 1,0 mm de altura e traço de 0,15 mm (mínimos da JLCPCB),
fora do corpo: na reta do centro da peça até o pad positivo, logo depois do contorno do corpo.
Pad positivo pela família do footprint (POS_PAD): CP_* pad 1, LED* pad 2 (anodo), D_* pad 2 (anodo); outro footprint para o script com erro.
Uso: /usr/bin/python3 tools/silk_mais.py <placa.kicad_pcb> REF[:dx,dy] [...]
  dx,dy (mm, opcional) desloca o "+" a partir da posição automática. Idempotente: troca o "+" que já existir."""
import math
import sys
import pcbnew

mm = pcbnew.FromMM
tomm = pcbnew.ToMM
POS_PAD = {"LED": "2", "CP_": "1", "D_": "2"}   # anodo do LED; + do eletrolítico; anodo do diodo (cátodo = pad 1)


def pad_positivo(f):
    fpid = f.GetFPIDAsString().split(":")[-1]
    for pref, n in POS_PAD.items():
        if fpid.startswith(pref):
            return next(p for p in f.Pads() if p.GetNumber() == n)
    raise SystemExit(f"{f.GetReference()}: footprint {fpid} sem regra de polaridade")


path = sys.argv[1]
b = pcbnew.LoadBoard(path)
for arg in sys.argv[2:]:
    ref, _, off = arg.partition(":")
    dx, dy = (float(v) for v in off.split(",")) if off else (0.0, 0.0)
    f = b.FindFootprintByReference(ref)
    for g in list(f.GraphicalItems()):
        if g.GetClass() == "PCB_TEXT" and g.GetText() == "+" and g.GetLayer() == pcbnew.F_SilkS:
            f.Remove(g)
    p = pad_positivo(f)
    bb = f.GetBoundingBox(False, False)       # corpo + silk, sem os textos
    cx, cy = tomm(bb.GetCenter().x), tomm(bb.GetCenter().y)
    px, py = tomm(p.GetX()), tomm(p.GetY())
    ux, uy = px - cx, py - cy
    n = math.hypot(ux, uy) or 1.0
    ux, uy = ux / n, uy / n
    # anda do pad para fora até sair da caixa do footprint, mais 0,9 mm
    t = 0.0
    while bb.Contains(pcbnew.VECTOR2I(mm(px + ux * t), mm(py + uy * t))) and t < 20:
        t += 0.1
    x, y = px + ux * (t + 0.9) + dx, py + uy * (t + 0.9) + dy
    txt = pcbnew.PCB_TEXT(f)
    txt.SetText("+")
    txt.SetLayer(pcbnew.F_SilkS)
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    txt.SetTextThickness(mm(0.15))
    txt.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    txt.SetTextAngleDegrees(0)
    f.Add(txt)
    print(f"{ref}: + junto do pad {p.GetNumber()} ({p.GetNetname()}) em ({x:.2f}, {y:.2f})")
pcbnew.SaveBoard(path, b)
