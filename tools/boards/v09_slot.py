#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cria a v1.0 (chamada v0.9 até a D300) da snes, da megadrive ou da n64 a partir da v1.1: a mesma placa dentro de 100 x 100 mm (o preço mínimo da JLCPCB), como a
nes e a famicom v1.0 (D292, D293; aquelas pelo tools/boards/v09.py). Pedido do usuário: v1.0 de até 100 x 100 mm de cada placa de um slot,
com só os 4 furos de canto.

As v1.1 dessas três já têm o desacoplamento da D294 e a borda de baixo justa da D296; aqui só a largura muda: a placa vai de x = 18,2 a
118,0 mm (99,8 mm; os limites são o corpo do slot à esquerda e a coluna direita do 2x18 do Mega), o slot e o Mega não saem do lugar, os 4
furos de canto vão para x = 22,2 e 115,0 (os da nes v1.0), 3 mm abaixo da borda de cima e acima da de baixo, e o que encostaria num furo
anda (MOVER). As peças com pad de furo passante sobre o USB-B ou o jack de energia do Mega (K-5, D238) vão para o lugar livre mais perto
que deixa as ligações mais curtas (função k5, como a nes v1.0 fez à mão com o R1). Copia boards/<placa>/hardware-v1.1/ para hardware-v1.0/ e apaga trilhas e zonas. Depois:
  bash tools/boards/desacoplamento.sh <placa> v1.0
  /usr/bin/python3 tools/boards/silk_refs.py boards/<placa>/hardware-v1.0
  /usr/bin/python3 -I tools/troca/pads_solidos.py boards/<placa>/hardware-v1.0
Na gb_gba a largura não cabe com o slot ao lado do Mega (os headers vão de x = 38,8 a 116,5 e o slot GBA tem 27,5 mm de fundo): o slot
gira 90 graus e vai para baixo do Mega, fora da área dele, junto à fileira dos pinos analógicos (PF e PK, que o GBA usa), com a boca na borda
de baixo; o cartucho continua deitado, etiqueta para cima, e entra por baixo (decisão do usuário, 2026-12-14). A borda de baixo passa a
0,6 mm da boca, como a da direita na v1.1.
Uso: /usr/bin/python3 tools/boards/v09_slot.py snes|megadrive|n64|gb_gba"""
import math
import re
import shutil
import sys
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/boards"))
import check_usb_mega as usb  # noqa: E402
from encolher import JACK, _toca, alta, caixa, corpo  # noqa: E402
DATA = "2026-12-14"
X0, X1 = 18.2, 118.0
FUROS_X = {"MH1": 22.2, "MH2": 115.0, "MH3": 22.2, "MH4": 115.0}
# peças e textos que andam: referência (ou início do texto do silk) -> (dx, dy) em mm
MOVER = {
    # os pontos de teste da borda de baixo ficariam sobre o MH3 (22,2; 112,5)
    "snes": {f"TP{n}": (3.0, 0) for n in range(1, 6)},
    "megadrive": {f"TP{n}": (3.0, 0) for n in range(1, 7)},
    # o título começava em x = 14,8: vai para a direita do aviso "NÃO COLOQUE NEM RETIRE", abaixo do C2, C3 e U2
    "n64": {"texto:N64 (3,3 V)": (63.2, 4.6)},
}
# peças em posição absoluta: referência -> (x, y, rotação)
COLOCAR = {
    "gb_gba": {"GBA1": (80.0, 119.0, -90),      # corpo de x = 50,5 a 109,5 e y = 111,0 a 138,5; pad 1 (+3V3) em x = 103,25
               "C4": (112.5, 113.0, -90)},      # 100 nF do pad 1, à direita do corpo do slot
}
BORDA_Y = {"gb_gba": (52.0, 139.1)}             # (cima, baixo); nas outras, a da v1.1
# textos do silk em posição absoluta: início do texto -> (texto novo, x, y)
TEXTOS = {"gb_gba": {"GBA: ETIQUETA P/ CIMA": ("GBA: ETIQUETA P/ CIMA", 36.0, 116.5),
                     "ENTRA PELA DIREITA": ("ENTRA POR BAIXO", 36.0, 118.5)}}
PLACA = sys.argv[1]
DE, PARA = ROOT / f"boards/{PLACA}/hardware-v1.1", ROOT / f"boards/{PLACA}/hardware-v1.0"
mm, um = pcbnew.FromMM, pcbnew.ToMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def placa():
    arq = str(PARA / "dumper.kicad_pcb")
    b = pcbnew.LoadBoard(arq)
    ys = [um(q.y) for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts for q in (d.GetStart(), d.GetEnd())]
    y0, y1 = BORDA_Y.get(PLACA, (round(min(ys), 2), round(max(ys), 2)))   # pelos vértices: a caixa da borda inclui a largura da linha
    for t in list(b.GetTracks()):
        b.RemoveNative(t)
    for z in list(b.Zones()):
        b.RemoveNative(z)
    mover = dict(MOVER.get(PLACA, {}))
    for d in list(b.GetDrawings()):
        if d.GetLayer() == pcbnew.Edge_Cuts:
            b.RemoveNative(d)
            continue
        if d.GetClass() != "PCB_TEXT":
            continue
        txt = d.GetText()
        for k, (novo, x, y) in TEXTOS.get(PLACA, {}).items():
            if txt.startswith(k):
                d.SetText(novo)
                d.SetPosition(V(x, y))
        if "   v1.1   " in txt:
            d.SetText(re.sub(r"v1\.1   \d{4}-\d\d-\d\d", f"v1.0   {DATA}", txt))
        for k in [k for k in mover if k.startswith("texto:") and txt.startswith(k[6:])]:
            dx, dy = mover.pop(k)
            d.Move(V(dx, dy))
    cantos = ((X0, y0), (X1, y0), (X1, y1), (X0, y1))
    for a, c in zip(cantos, cantos[1:] + cantos[:1]):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(V(*a))
        s.SetEnd(V(*c))
        s.SetWidth(mm(0.1))
        b.Add(s)
    for ref, x in FUROS_X.items():
        f = b.FindFootprintByReference(ref)
        f.SetPosition(V(x, y0 + 3 if ref in ("MH1", "MH2") else y1 - 3))
    for ref, (x, y, rot) in COLOCAR.get(PLACA, {}).items():
        f = b.FindFootprintByReference(ref)
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(x, y))
    for k in [k for k in mover if not k.startswith("texto:")]:
        b.FindFootprintByReference(k).Move(V(*mover.pop(k)))
    assert not mover, f"não achei: {sorted(mover)}"
    k5(b, y0, y1)
    # nada pode passar da borda nova (corpo das peças, sem os campos de fabricação)
    fora = []
    for f in b.GetFootprints():
        g = f.GetBoundingBox(False)
        if f.GetReference() != "A1" and (um(g.GetLeft()) < X0 or um(g.GetRight()) > X1):
            fora.append(f"{f.GetReference()} x {um(g.GetLeft()):.1f} a {um(g.GetRight()):.1f}")
    for d in b.GetDrawings():
        g = d.GetBoundingBox()
        if d.GetLayer() != pcbnew.Edge_Cuts and (um(g.GetLeft()) < X0 or um(g.GetRight()) > X1):
            fora.append(f"{d.GetClass()} {getattr(d, 'GetText', lambda: '')()!r}")
    if fora:
        raise SystemExit("fora da placa: " + "; ".join(fora))
    pcbnew.SaveBoard(arq, b)
    return y1 - y0


def k5(b, y0, y1):
    """Tira de cima do USB-B e do jack de energia do Mega as peças com pad de furo passante (K-5, D238; zona de check_usb_mega.py com 1 mm
    a mais, como no encolher.py). Procura numa grade de 0,25 mm, a até 20 mm, girando 0 ou 90 graus: sem encostar em courtyard, pad do
    Mega, borda ou texto do silk; peça alta a 5,5 mm do contorno dos slots. Custo: soma da distância de cada pad ao pad mais perto da mesma rede."""
    a1 = b.FindFootprintByReference("A1")
    ox, oy = um(a1.GetX()), um(a1.GetY())
    proibido = [(ox + x0 - 1.2, oy - y1_ - 1.2, ox + x1_ + 1.2, oy - y0_ + 1.2) for x0, x1_, y0_, y1_ in (usb.USB_B, JACK)]
    tht = (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)

    def ruins(f):
        return [p for p in f.Pads() if p.GetAttribute() in tht and any(_toca(caixa(p.GetBoundingBox()), z) for z in proibido)]

    fps = [f for f in b.GetFootprints() if f.GetReference() != "A1"]
    furos = [f for f in fps if f.GetReference().startswith("MH")]      # os de canto ficam (a nes v1.0 também tem o MH3 sobre o jack)
    slots = [corpo(f, 5.5) for f in fps if str(f.GetFPID().GetLibItemName()).endswith("_Slot")]
    mega = [caixa(p.GetBoundingBox(), 0.6) for p in a1.Pads()]
    silk = [caixa(d.GetBoundingBox(), 0.2) for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.IsOnLayer(pcbnew.F_SilkS)]
    for f in [f for f in fps if f not in furos and ruins(f)]:
        ref = f.GetReference()
        outros = [corpo(o, 0.05) for o in fps if o is not f]
        alvos = {}
        for o in [a1, *fps]:
            if o is f:
                continue
            for p in o.Pads():
                if p.GetNetname():
                    alvos.setdefault(p.GetNetname(), []).append((um(p.GetX()), um(p.GetY())))
        x_ini, y_ini, r_ini = um(f.GetX()), um(f.GetY()), f.GetOrientationDegrees()
        melhor = None
        for rot in (r_ini, r_ini + 90):
            f.SetOrientationDegrees(rot)
            for i in range(-80, 81):
                for j in range(-80, 81):
                    x, y = x_ini + i * 0.25, y_ini + j * 0.25
                    f.SetPosition(V(x, y))
                    c = corpo(f, 0.05)
                    if c[0] < X0 + 0.6 or c[2] > X1 - 0.6 or c[1] < y0 + 0.6 or c[3] > y1 - 0.6:
                        continue
                    if any(_toca(c, o) for o in outros) or ruins(f):
                        continue
                    pads = [caixa(p.GetBoundingBox()) for p in f.Pads()]
                    if any(_toca(q, m) for q in pads for m in mega):
                        continue
                    tudo = caixa(f.GetBoundingBox(False, False))      # com o silk da peça, sem os textos
                    if any(_toca(tudo, s) for s in silk):
                        continue
                    if alta(f) and any(_toca(c, s) for s in slots):
                        continue
                    custo = sum(min((math.dist((um(p.GetX()), um(p.GetY())), a) for a in alvos.get(p.GetNetname(), [])), default=0)
                                for p in f.Pads()) + 0.1 * math.dist((x, y), (x_ini, y_ini))
                    if melhor is None or custo < melhor[0]:
                        melhor = (custo, x, y, rot)
        if melhor is None:
            raise SystemExit(f"K-5: sem lugar para o {ref}")
        _, x, y, rot = melhor
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(x, y))
        print(f"  K-5: {ref} de ({x_ini:.2f}; {y_ini:.2f}) a ({x:.2f}; {y:.2f}), {rot:.0f} graus")


if PARA.exists():
    raise SystemExit(f"{PARA} já existe")
shutil.copytree(DE, PARA, ignore=shutil.ignore_patterns("README.md", "render-*.png", "*.lck", "*.kicad_prl"))
sch = PARA / "dumper.kicad_sch"
sch.write_text(sch.read_text(encoding="utf-8").replace('(rev "v1.1")', '(rev "v1.0")'), encoding="utf-8")
alt = placa()
print(f"ok: {X1 - X0:.1f} x {alt:.1f} mm")
