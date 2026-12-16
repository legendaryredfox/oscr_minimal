#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cria a v1.0 (chamada v0.9 até a D300) da nes (D292) ou da famicom (D293) a partir da v1.1: a mesma placa dentro de 100 x 100 mm (o preço mínimo da JLCPCB), com o
R1 fora do USB-B do Mega (K-5), o F1 fora do jack de energia e mais dois capacitores depois do fusível (C3, 100 nF; C4, 10 uF).

Copia boards/<placa>/hardware-v1.1/ para hardware-v1.0/, acrescenta C3 e C4 ao esquemático e ao PCB, refaz o contorno, move peças e textos e
apaga trilhas e zonas. Depois, nesta ordem:
  /usr/bin/python3 tools/troca/route.py boards/<placa>/hardware-v1.0 40
  /usr/bin/python3 tools/historico/revisao/widen_power.py boards/<placa>/hardware-v1.0/dumper.kicad_pcb
  /usr/bin/python3 tools/boards/megadrive/stitch.py boards/<placa>/hardware-v1.0/dumper.kicad_pcb 5
O stitch.py apaga as vias de GND do Freerouting (D253): se o DRC acusar uma ilha de GND, reponha a via (na famicom, em 70,48; 103,22).
Uso: /usr/bin/python3 tools/boards/v09.py nes|famicom"""
import json
import re
import shutil
import sys
import uuid
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
CAP = "/usr/share/kicad/footprints/Capacitor_THT.pretty"
DATA = "2026-12-11"
X0, Y0, X1, Y1 = 18.2, 52.0, 118.0, 114.5      # 99,8 x 62,5 mm; na nes, o corpo do slot (x = 16,0) passa 2,2 mm da borda esquerda
CERAMICO, ELETROLITICO = "C_Disc_D5.0mm_W2.5mm_P5.00mm", "CP_Radial_D5.0mm_P2.00mm"
POS = {"MH1": (22.2, 55), "MH2": (115, 55), "MH3": (22.2, 111.5), "MH4": (115, 111.5), "R1": (32.5, 69), "D1": (46, 69), "F1": (36, 102)}
# c2: posição do C2; novos: peça -> (footprint, valor, x, y, rotação); pwr: símbolos +5V_CART e GND do C2 no esquemático;
# refs: posição das referências no silk; mais: o "+" do LED
PLACAS = {
    "nes": dict(titulo="NES", c2=(21, 94.6), novos={"C3": (CERAMICO, "100n", 51.5, 65.5, 0), "C4": (ELETROLITICO, "10u/16V", 30.5, 95.8, 0)},
                pwr=("#PWR017", "#PWR018"), refs={"U1": (72, 69), "C3": (54, 63.2), "C2": (23.5, 97.2)}, mais=(50.2, 70.8)),
    # VCC nos pinos 30 (x = 104,6) e 31 (x = 31,0), nas pontas opostas do slot: um ceramico em cada
    "famicom": dict(titulo="FAMICOM", c2=(104.6, 92.3), novos={"C3": (CERAMICO, "100n", 25, 81.8, 270), "C4": (ELETROLITICO, "10u/16V", 24.5, 93, 0)},
                    pwr=("#PWR016", "#PWR017"), refs={"C2": (107.1, 94.9), "C3": (21.8, 84.3)}, mais=(50.4, 69)),
}
PLACA = sys.argv[1]
CFG = PLACAS[PLACA]
NOVOS = CFG["novos"]
POS["C2"] = CFG["c2"]
DE, PARA = ROOT / f"boards/{PLACA}/hardware-v1.1", ROOT / f"boards/{PLACA}/hardware-v1.0"
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def _uuid(nome):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"oscr_minimal/{PLACA}/v0.9/{nome}"))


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
        novos += [copia(simb[p], k, p, f"#PWR9{n}{ref[1]}") for n, p in enumerate(CFG["pwr"], 1)]
    itens = [i for i in itens if not i.startswith('\t(text "Bloco de troca')]
    fim = next(n for n, i in enumerate(itens) if i.startswith("\t(sheet_instances"))
    arq.write_text("".join(itens[:fim] + novos + itens[fim:]).replace('(rev "v1.1")', '(rev "v1.0")'), encoding="utf-8")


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
        elif d.GetClass() == "PCB_TEXT" and d.GetText().startswith(f"{CFG['titulo']}   v1.1"):
            d.SetText(f"{CFG['titulo']}   v1.0   {DATA}")
        elif d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS:      # créditos, na face de baixo da famicom: longe do D1
            d.SetX(d.GetX() + mm(5))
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
    for ref, (nome, valor, x, y, rot) in NOVOS.items():
        f = pcbnew.FootprintLoad(CAP, nome)
        f.SetFPIDAsString(f"Capacitor_THT:{nome}")
        f.SetReference(ref)
        f.SetValue(valor)
        f.SetPosition(V(x, y))
        f.SetOrientationDegrees(rot)
        f.SetPath(pcbnew.KIID_PATH("/" + _uuid(ref + "0")))
        assert _uuid(ref + "0") in sch
        f.Value().SetVisible(False)
        b.Add(f)
        f.FindPadByNumber("1").SetNet(b.FindNet("+5V_CART"))
        f.FindPadByNumber("2").SetNet(b.FindNet("GND"))
    for ref, (x, y) in CFG["refs"].items():
        b.FindFootprintByReference(ref).Reference().SetPosition(V(x, y))
    # pad de GND do canto do 2x18: alcançado só por um raio do alívio térmico; ligação cheia
    for ref, num in (("A1", "GND6"), *((("C2", "2"),) if PLACA == "famicom" else ())):
        p = b.FindFootprintByReference(ref).FindPadByNumber(num)
        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    mais = pcbnew.PCB_TEXT(b)                 # "+" no lado positivo do LED (ânodo, pad 2)
    mais.SetText("+")
    mais.SetLayer(pcbnew.F_SilkS)
    mais.SetTextSize(V(1, 1))
    mais.SetTextThickness(mm(0.15))
    mais.SetPosition(V(*CFG["mais"]))
    b.Add(mais)
    pcbnew.SaveBoard(arq, b)


if PARA.exists():
    raise SystemExit(f"{PARA} já existe")
shutil.copytree(DE, PARA, ignore=shutil.ignore_patterns("README.md", "render-*.png", "*.lck", "*.kicad_prl"))
pro = PARA / "dumper.kicad_pro"                 # a rede depois do fusível também na classe Power (0,8 mm desde o Freerouting)
proj = json.loads(pro.read_text())
proj["net_settings"]["netclass_patterns"].append({"netclass": "Power", "pattern": "+5V_CART"})
pro.write_text(json.dumps(proj, indent=2) + "\n")
man = PARA / "d138.json"                       # peças que o check_netlist.py ignora (o F1 e as novas)
d138 = json.loads(man.read_text())
d138["novos"] += sorted(NOVOS)
man.write_text(json.dumps(d138, indent=1) + "\n")
esquematico()
placa()
print("ok")
