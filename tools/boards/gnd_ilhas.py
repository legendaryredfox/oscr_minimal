#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Depois de um roteamento local (tools/boards/k5_local.py): apaga as vias de GND que ficaram sem cobre numa das faces e religa as ilhas de GND com o
mínimo de vias (0,6/0,3 mm). Só entra via onde ela une duas partes separadas do GND, a 0,3 mm de outra rede e 0,3 mm entre furos, fora dos textos do silk.
Uso: /usr/bin/python3 tools/boards/gnd_ilhas.py <placa.kicad_pcb> [--so-soltas]      (com --so-soltas só apaga as vias soltas: use se o DRC não acusa ilha;
sai com 1 se sobrar ilha com pad ou trilha de GND; confira com o DRC)"""
import sys
import pcbnew

mm = pcbnew.FromMM
SO_SOLTAS = "--so-soltas" in sys.argv
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
gnd = b.FindNet("GND")
zonas = [z for z in b.Zones() if z.GetNetCode() == gnd.GetNetCode()]
enche = lambda: pcbnew.ZONE_FILLER(b).Fill(b.Zones())
guarda = []                                                      # sem isto o coletor do Python apaga a via e derruba o pcbnew


def nos():
    """(camada, ilha) -> contorno preenchido"""
    return {(z.GetLayer(), i): z.GetFilledPolysList(z.GetLayer()).Outline(i) for z in zonas for i in range(z.GetFilledPolysList(z.GetLayer()).OutlineCount())}


def toca(no, lay, p, r):
    return next((k for k, o in no.items() if k[0] == lay and (o.PointInside(p) or o.Collide(p, r))), None)


def componentes(no):
    pai = {k: k for k in no}

    def raiz(k):
        while k in pai and pai[k] != k:
            k = pai[k]
        return k
    itens = [t for t in b.GetTracks() if t.GetNetCode() == gnd.GetNetCode()] + [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == gnd.GetNetCode()]
    for i, it in enumerate(itens):
        pai[i] = i
    for i, it in enumerate(itens):
        pts = (it.GetStart(), it.GetEnd()) if it.GetClass() == "PCB_TRACK" else (it.GetPosition(),)
        for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
            if it.IsOnLayer(lay):
                for p in pts:
                    k = toca(no, lay, p, mm(0.05) if it.GetClass() != "PAD" else max(it.GetSize().x, it.GetSize().y) // 2 + mm(0.35))
                    if k:
                        pai[raiz(i)] = raiz(k)
        for j in range(i):
            o = itens[j]
            if raiz(i) != raiz(j) and any(it.IsOnLayer(l) and o.IsOnLayer(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu)) and (
                    any(o.HitTest(p) for p in pts) or any(it.HitTest(p) for p in ((o.GetStart(), o.GetEnd()) if o.GetClass() == "PCB_TRACK" else (o.GetPosition(),)))):
                pai[raiz(i)] = raiz(j)
    return pai, raiz


no = nos()
trilhas = [t for t in b.GetTracks() if t.GetNetCode() == gnd.GetNetCode() and t.GetClass() == "PCB_TRACK"]
fora = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetCode() == gnd.GetNetCode()
        and any(toca(no, l, v.GetPosition(), mm(0.05)) is None and not any(t.IsOnLayer(l) and t.HitTest(v.GetPosition()) for t in trilhas) for l in (pcbnew.F_Cu, pcbnew.B_Cu))]
for v in fora:
    b.RemoveNative(v)
    guarda.append(v)
enche()
if SO_SOLTAS:
    pcbnew.SaveBoard(path, b)
    print(f"vias de GND soltas apagadas: {len(fora)}")
    sys.exit(0)
silk = [d.GetBoundingBox() for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
silk += [c.GetBoundingBox() for f in b.GetFootprints() for c in f.GetFields() if c.IsVisible() and c.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
itens = list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]
bb = b.GetBoardEdgesBoundingBox()
no = nos()
pai, raiz = componentes(no)
novas = 0
PASSO = mm(0.5)
for y in range(bb.GetTop() + mm(1.5), bb.GetBottom() - mm(1.5), PASSO):
    for x in range(bb.GetLeft() + mm(1.5), bb.GetRight() - mm(1.5), PASSO):
        if len({raiz(k) for k in no}) == 1:
            break
        p = pcbnew.VECTOR2I(x, y)
        if not all(z.HitTestFilledArea(z.GetLayer(), p, 0) for z in zonas):
            continue
        ks = [next((k for k, o in no.items() if k[0] == z.GetLayer() and o.PointInside(p)), None) for z in zonas]
        if None in ks or raiz(ks[0]) == raiz(ks[1]) or any(s.Contains(p) for s in silk):
            continue
        if any(i.HitTest(p, mm(0.3 + (0.3 if i.GetNetCode() != gnd.GetNetCode() else 0.25))) for i in itens if i.GetNetCode() != gnd.GetNetCode() or i.GetClass() != "PCB_TRACK"):
            continue
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(p); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd)
        b.Add(v)
        itens.append(v)
        pai[raiz(ks[0])] = raiz(ks[1])
        novas += 1
enche()
pcbnew.SaveBoard(path, b)
sobra = len({raiz(k) for k in no})
print(f"vias de GND soltas apagadas: {len(fora)}; vias novas: {novas}; partes do GND: {sobra}")
sys.exit(sobra > 1)
