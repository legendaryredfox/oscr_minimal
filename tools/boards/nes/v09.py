#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cria a nes v0.9 a partir da v1.0 (D292): a mesma placa dentro de 100 x 100 mm (o preço mínimo da JLCPCB), com o R1 fora do USB-B do
Mega (K-5), o F1 fora do jack de energia e mais dois capacitores (C3, 100 nF no Si5351; C4, 10 uF depois do fusível, junto ao slot).

Copia boards/nes/hardware-v1.0/ para hardware-v0.9/, acrescenta C3 e C4 ao esquemático e ao PCB, refaz o contorno, move peças e textos e
apaga trilhas e zonas. Depois, nesta ordem:
  /usr/bin/python3 tools/troca/route.py boards/nes/hardware-v0.9 40
  /usr/bin/python3 tools/historico/revisao/widen_power.py boards/nes/hardware-v0.9/dumper.kicad_pcb
  /usr/bin/python3 tools/boards/megadrive/stitch.py boards/nes/hardware-v0.9/dumper.kicad_pcb 5
Uso: /usr/bin/python3 tools/boards/nes/v09.py"""
import json
import re
import shutil
import uuid
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[3]
DE, PARA = ROOT / "boards/nes/hardware-v1.0", ROOT / "boards/nes/hardware-v0.9"
CAP = "/usr/share/kicad/footprints/Capacitor_THT.pretty"
DATA = "2026-12-11"
X0, Y0, X1, Y1 = 18.2, 52.0, 118.0, 114.5      # 99,8 x 62,5 mm; o corpo do slot (x = 16,0) passa 2,2 mm da borda esquerda
POS = {"MH1": (22.2, 55), "MH2": (115, 55), "MH3": (22.2, 111.5), "MH4": (115, 111.5), "R1": (32.5, 69), "D1": (46, 69),
       "F1": (36, 102), "C2": (21, 94.6)}
NOVOS = {"C3": ("C_Disc_D5.0mm_W2.5mm_P5.00mm", "100n", 51.5, 65.5), "C4": ("CP_Radial_D5.0mm_P2.00mm", "10u/16V", 30.5, 95.8)}
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def _uuid(nome):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "oscr_minimal/nes/v0.9/" + nome))


def copia(bloco, dx, de, para, troca=()):
    """Cópia de um símbolo do esquemático, dx mm à direita, com referência e UUIDs novos."""
    b = re.sub(r"\(at ([\d.]+) ", lambda m: f"(at {round(float(m.group(1)) + dx, 2):g} ", bloco)
    n = iter(range(1000))
    b = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{_uuid(para + str(next(n)))}")', b)
    for a, c in ((f'"{de}"', f'"{para}"'), *troca):
        assert a in b, (a, para)
        b = b.replace(a, c)
    return b


def esquematico():
    arq = PARA / "dumper.kicad_sch"
    itens = re.split(r"(?m)^(?=\t\()", arq.read_text(encoding="utf-8"))
    simb = {}
    for i in itens:
        if i.startswith("\t(symbol") and (m := re.search(r'\(property "Reference" "([^"]+)"', i)):
            simb[m.group(1)] = i
    novos = []
    for ref, (fp, valor, *_), base, dx in (("C3", NOVOS["C3"], "C2", 15.24), ("C4", NOVOS["C4"], "C1", 45.72)):
        troca = [] if base == "C2" else [('"470u/16V"', f'"{valor}"'), ("CP_Radial_D8.0mm_P3.50mm", fp)]
        novos.append(copia(simb[base], dx, base, ref, troca))
        k = 15.24 if ref == "C3" else 30.48             # os dois símbolos de alimentação são cópias dos do C2 (+5V_CART e GND)
        novos += [copia(simb["#PWR017"], k, "#PWR017", f"#PWR91{ref[1]}"), copia(simb["#PWR018"], k, "#PWR018", f"#PWR92{ref[1]}")]
    itens = [i for i in itens if not i.startswith('\t(text "Bloco de troca')]
    fim = next(n for n, i in enumerate(itens) if i.startswith("\t(sheet_instances"))
    arq.write_text("".join(itens[:fim] + novos + itens[fim:]).replace('(rev "v1.0")', '(rev "v0.9")'), encoding="utf-8")


def placa():
    arq = str(PARA / "dumper.kicad_pcb")
    b = pcbnew.LoadBoard(arq)
    for t in list(b.GetTracks()):
        b.RemoveNative(t)
    for z in list(b.Zones()):
        b.RemoveNative(z)
    for d in list(b.GetDrawings()):
        if d.GetLayer() == pcbnew.Edge_Cuts:
            b.RemoveNative(d)
        elif d.GetClass() == "PCB_TEXT" and d.GetText().startswith("FUSIVEL"):
            d.SetPosition(V(39, 107.5))
        elif d.GetClass() == "PCB_TEXT" and d.GetText().startswith("NES   v1.0"):
            d.SetText(f"NES   v0.9   {DATA}")
    cantos = ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))
    for a, c in zip(cantos, cantos[1:] + cantos[:1]):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(V(*a))
        s.SetEnd(V(*c))
        s.SetWidth(mm(0.1))
        b.Add(s)
    for ref, (x, y) in POS.items():
        b.FindFootprintByReference(ref).SetPosition(V(x, y))
    sch = (PARA / "dumper.kicad_sch").read_text(encoding="utf-8")
    for ref, (nome, valor, x, y) in NOVOS.items():
        f = pcbnew.FootprintLoad(CAP, nome)
        f.SetFPIDAsString(f"Capacitor_THT:{nome}")
        f.SetReference(ref)
        f.SetValue(valor)
        f.SetPosition(V(x, y))
        f.SetPath(pcbnew.KIID_PATH("/" + _uuid(ref + "0")))
        assert _uuid(ref + "0") in sch
        f.Value().SetVisible(False)
        b.Add(f)
        f.FindPadByNumber("1").SetNet(b.FindNet("+5V_CART"))
        f.FindPadByNumber("2").SetNet(b.FindNet("GND"))
    b.FindFootprintByReference("U1").Reference().SetPosition(V(72, 69))
    b.FindFootprintByReference("C3").Reference().SetPosition(V(54, 63.2))
    b.FindFootprintByReference("C2").Reference().SetPosition(V(23.5, 97.2))
    # pad de GND do canto do 2x18: alcançado só por um raio do alívio térmico; ligação cheia
    for p in b.FindFootprintByReference("A1").Pads():
        if p.GetNumber() == "GND6":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    mais = pcbnew.PCB_TEXT(b)                 # "+" no lado positivo do LED (ânodo, pad 2)
    mais.SetText("+")
    mais.SetLayer(pcbnew.F_SilkS)
    mais.SetTextSize(V(1, 1))
    mais.SetTextThickness(mm(0.15))
    mais.SetPosition(V(50.2, 70.8))
    b.Add(mais)
    pcbnew.SaveBoard(arq, b)


if PARA.exists():
    raise SystemExit(f"{PARA} já existe")
shutil.copytree(DE, PARA, ignore=shutil.ignore_patterns("README.md", "render-*.png", "*.lck", "*.kicad_prl"))
man = PARA / "d138.json"                       # peças que o check_netlist.py ignora (o F1 e as novas)
d138 = json.loads(man.read_text())
d138["novos"] += sorted(NOVOS)
man.write_text(json.dumps(d138, indent=1) + "\n")
esquematico()
placa()
print("ok")
