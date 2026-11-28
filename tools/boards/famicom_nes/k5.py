#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""K-5 (D238) na famicom_nes: tira as peças de cima do USB-B do Mega, sem refazer a placa inteira.

Move as peças da tabela MOVER, apaga as trilhas que iam aos pads antigos (o trecho até a primeira via, pad ou junção)
e as trilhas de outras redes que passam por cima da nova posição; o resto do roteamento fica. Depois:
  /usr/bin/python3 tools/troca/route.py boards/famicom_nes/hardware-vX.Y 30 --incremental
Uso: /usr/bin/python3 tools/boards/famicom_nes/k5.py <pasta hardware-vX.Y> [--seco]"""
import sys
from pathlib import Path
import pcbnew

mm = pcbnew.FromMM
tomm = pcbnew.ToMM
HW = Path(sys.argv[1]).resolve()
SECO = "--seco" in sys.argv
PCB = str(HW / "dumper.kicad_pcb")
# referência: (x, y, rotação) novos, em mm do PCB
MOVER = {
    "R1": (37.0, 75.0, 90),     # sai de cima do USB-B (R1.1 estava em x_m 4,0; y_m 42,0); vertical entre C1 e D1
}
POT = {"GND", "+5V", "+5V_CART", "VCC_CART", "+3V3", "+5V_F"}


class Conj(dict):
    """conjunto de trilhas pelo UUID (PCB_TRACK não é hashable)"""
    def add(self, t): self[t.m_Uuid.AsString()] = t
    def __contains__(self, t): return dict.__contains__(self, t.m_Uuid.AsString())
    def __ior__(self, ts):
        for t in ts: self.add(t)
        return self
    def __iter__(self): return iter(list(self.values()))

b = pcbnew.LoadBoard(PCB)


def no_ponto(p, net, ignora):
    """há pad, via ou outra trilha da rede em p?"""
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetCode() == net and pad.HitTest(p):
                return True
    for t in b.GetTracks():
        if t in ignora or t.GetNetCode() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T and t.HitTest(p):
            return True
        if t.Type() == pcbnew.PCB_TRACE_T and (t.GetStart() == p or t.GetEnd() == p):
            return True
    return False


def apaga_ramal(p0, net, apagar):
    """apaga as trilhas da rede que saem de p0, seguindo enquanto a outra ponta ficar solta"""
    pend = [p0]
    while pend:
        p = pend.pop()
        for t in list(b.GetTracks()):
            if t in apagar or t.GetNetCode() != net or t.Type() != pcbnew.PCB_TRACE_T:
                continue
            if t.GetStart() == p or t.GetEnd() == p or t.HitTest(p, 1):
                apagar.add(t)
                for q in (t.GetStart(), t.GetEnd()):
                    if q != p and not no_ponto(q, net, apagar):
                        pend.append(q)


apagar = Conj()
movidos = []
for ref, (x, y, rot) in MOVER.items():
    f = b.FindFootprintByReference(ref)
    if not f:
        continue
    redes = {}
    for pad in f.Pads():
        redes.setdefault(pad.GetNetCode(), []).append(pad.GetPosition())
    for net, pts in redes.items():
        nome = b.FindNet(net).GetNetname()
        if nome in POT:
            for p in pts:
                apaga_ramal(p, net, apagar)
        else:   # rede de sinal: refaz a rede inteira
            apagar |= [t for t in b.GetTracks() if t.GetNetCode() == net]
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    movidos.append(f)
    print(ref, "->", (x, y, rot), "pads:", [(p.GetNumber(), round(tomm(p.GetX()), 2), round(tomm(p.GetY()), 2)) for p in f.Pads()])

# trilhas e vias de outras redes que passam por cima da peça na posição nova (pads + 0,5 mm)
for f in movidos:
    for pad in f.Pads():
        box = pad.GetBoundingBox()
        box.Inflate(mm(0.5))
        for t in b.GetTracks():
            if t.GetNetCode() == pad.GetNetCode() or t in apagar:
                continue
            if t.GetBoundingBox().Intersects(box) and t.HitTest(box, False):
                nome = t.GetNetname()
                if nome in POT or t.Type() == pcbnew.PCB_VIA_T:
                    apagar.add(t)
                else:
                    apagar |= [u for u in b.GetTracks() if u.GetNetCode() == t.GetNetCode()]
import collections
print("redes tocadas:", dict(collections.Counter(t.GetNetname() for t in apagar)))
print("trilhas/vias a apagar:", len(apagar))
if SECO:
    sys.exit(0)
for t in apagar:
    b.RemoveNative(t)
for z in list(b.Zones()):     # o route.py --incremental recria as zonas
    b.RemoveNative(z)
pcbnew.SaveBoard(PCB, b)
print("salvo", PCB)
