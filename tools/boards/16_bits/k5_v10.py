#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""K-5 (D238) na 16_bits v1.0: tira R1 e R2 de cima do USB-B do Mega (D253).

Os dois continuam horizontais e sobem para a faixa livre entre o C1 e a fileira de cima do header do Mega
(R1.1 e R2.1 estavam em x_m 4,0, y_m 41 e 37; agora ficam em y_m 49,4 e 46,0, fora da área do USB-B mais 1 mm).
Apaga todas as trilhas, vias e zonas: a placa é roteada de novo do zero (o roteamento incremental deixa ligações abertas, D251).
Depois: /usr/bin/python3 tools/troca/route.py boards/16_bits/hardware-v1.0 40   e o acabamento (D252).
Uso: /usr/bin/python3 tools/boards/16_bits/k5_v10.py"""
from pathlib import Path
import pcbnew

PCB = str(Path(__file__).resolve().parents[3] / "boards/16_bits/hardware-v1.0/dumper.kicad_pcb")
MOVER = {"R1": (24.0, 61.6, 0), "R2": (24.0, 65.0, 0)}   # (x, y, rotação) do pad 1, mm do PCB

b = pcbnew.LoadBoard(PCB)
for ref, (x, y, rot) in MOVER.items():
    f = b.FindFootprintByReference(ref)
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    print(ref, [(p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetX()), 2), round(pcbnew.ToMM(p.GetY()), 2)) for p in f.Pads()])
for t in list(b.GetTracks()):
    b.RemoveNative(t)
for z in list(b.Zones()):
    b.RemoveNative(z)
pcbnew.SaveBoard(PCB, b)
print("salvo sem trilhas nem zonas:", PCB)
