#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""16_bits v1.0: acrescenta C5 e C6 (100 nF extras do slot Mega Drive, junto aos pinos A31 e A2), copiados da v1.2 (D252).

Esquemático: copia da v1.2 os símbolos C5 e C6 e os quatro símbolos de alimentação ligados direto nos pinos (mesma posição e
mesmos UUIDs, para o PCB casar com o esquemático); as referências #PWR045 a #PWR048 da v1.2 viram #PWR034 a #PWR037.
PCB: clona os footprints C5 e C6 da v1.2 (mesma posição, rótulos e nets), apaga todas as trilhas, vias e zonas (a área entre
o header 2x18 do Mega e o slot Mega Drive não tem folga para encaixar os dois com o roteamento antigo). Depois:
  /usr/bin/python3 tools/troca/route.py boards/16_bits/hardware-v1.0 40   e o acabamento (widen_power, zonas, costura).
Uso: /usr/bin/python3 tools/boards/16_bits/v10_c5c6.py   (precisa do módulo pcbnew)"""
import re
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[3]
V10 = ROOT / "boards/16_bits/hardware-v1.0"
V12 = ROOT / "boards/16_bits/hardware-v1.2"
REFS = ("C5", "C6")
PWR = {"#PWR045": "#PWR034", "#PWR046": "#PWR035", "#PWR047": "#PWR036", "#PWR048": "#PWR037"}

# ---------------------------------------------------------------- esquemático
s12 = (V12 / "dumper.kicad_sch").read_text()
s10 = (V10 / "dumper.kicad_sch").read_text()
if '"Reference" "C5"' in s10:
    raise SystemExit("v1.0 já tem C5 no esquemático")
blocos = []
for m in re.finditer(r'\n\t\(symbol\n[\s\S]*?\n\t\)(?=\n)', s12):
    ref = re.search(r'"Reference" "([^"]*)"', m.group(0)).group(1)
    if ref in REFS or ref in PWR:
        b = m.group(0)
        if ref in PWR:
            b = b.replace(f'"{ref}"', f'"{PWR[ref]}"')
        blocos.append(b)
assert len(blocos) == 6, len(blocos)
for novo in PWR.values():
    assert f'"{novo}"' not in s10, novo
fim = s10.index("\n\t(sheet_instances")
s10 = s10[:fim] + "".join(blocos) + s10[fim:]
(V10 / "dumper.kicad_sch").write_text(s10)
print("esquemático: +", len(blocos), "símbolos")

# ---------------------------------------------------------------- PCB
b10 = pcbnew.LoadBoard(str(V10 / "dumper.kicad_pcb"))
b12 = pcbnew.LoadBoard(str(V12 / "dumper.kicad_pcb"))
for ref in REFS:
    if b10.FindFootprintByReference(ref):
        raise SystemExit(f"v1.0 já tem {ref} no PCB")
    f = pcbnew.Cast_to_FOOTPRINT(b12.FindFootprintByReference(ref).Duplicate(False))
    for p in f.Pads():
        p.SetNet(b10.FindNet(p.GetNetname()))
    b10.Add(f)
    print(ref, round(pcbnew.ToMM(f.GetX()), 2), round(pcbnew.ToMM(f.GetY()), 2), [(p.GetNumber(), p.GetNetname()) for p in f.Pads()])
for t in list(b10.GetTracks()):
    b10.RemoveNative(t)
for z in list(b10.Zones()):
    b10.RemoveNative(z)
pcbnew.SaveBoard(str(V10 / "dumper.kicad_pcb"), b10)
print("PCB salvo, sem trilhas nem zonas")
