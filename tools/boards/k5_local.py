#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""K-5 (D238, D307): tira de cima do USB-B do Mega os pads de R1, R2 e C4 sem rerotear a placa.

Move só essas peças (MOVER), apaga o que o lugar novo atinge (a trilha ou via que fica a menos de 0,2 mm dos pads) e as pontas soltas que sobram, e
religa cada rede atingida, no ponto mais perto do cobre que ficou, com um roteador de labirinto (A* em grade de 0,1 mm, duas faces, curvas de 45 graus). O resto do cobre não muda.
Os lugares novos ficam a mais de 4 mm dos furos de fixação do Mega (cabeça do parafuso M3). O GND volta pelas zonas, preenchidas no fim.
Uso: /usr/bin/python3 tools/boards/k5_local.py <placa> <placa.kicad_pcb>      ex.: ... megadrive boards/megadrive/hardware-v1.1/dumper.kicad_pcb
(a 16_bits v1.0 tem chave própria, "16_bits-v1.0")
K-9 (D330): as chaves com -k9 tiram peças altas de baixo da carcaça de um cartucho; confira com tools/check_carcacas.py.
K-6 (D312): as chaves com versão de K6 tiram peças de perto dos furos de fixação do Mega, do mesmo jeito; depois, tools/check_usb_mega.py confere os dois defeitos.
Sai com 1 se alguma rede não fechar (a placa não é salva). Depois: DRC, tools/check_usb_mega.py e tools/silk_mais.py."""
import heapq
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
import pcbnew

mm, tomm = pcbnew.FromMM, pcbnew.ToMM
R1 = {"R1": (18.9, 47.5, -90)}                                   # (x, y, rotação) do pad 1, em mm a partir do canto inferior esquerdo do Mega
MOVER = {p: R1 for p in ("8_bits", "famicom", "n64", "nes")}
MOVER["megadrive"] = MOVER["megadrive_sms"] = {**R1, "C4": (11.0, 35.5, 0)}
MOVER["snes"] = {**R1, "R2": (24.32, 33.0, 180)}
MOVER["16_bits"] = {"R1": (4.0, 46.6, 0), "R2": (24.32, 33.5, 180)}
MOVER["16_bits-v1.0"] = {"R1": (-0.5, 49.4, 0)}                  # D309: já estava fora do USB-B (D253), mas com o pad 2 a 1,8 mm do centro de um furo do Mega
TEXTO = {p: {"R1": (16.2, 42.4, 90)} for p in MOVER}
TEXTO["snes"] = {**TEXTO["snes"], "R2": (19.2, 30.6, 0)}
TEXTO["16_bits"] = {"R2": (19.2, 31.1, 0)}
TEXTO["16_bits-v1.0"] = {"R1": (4.58, 51.77, 0)}
TEXTO["n64"] = {**TEXTO["n64"], "D1": (23.25, 45.6, 0)}
K6 = {                                                           # D312: peças que tinham pads sob a cabeça de um M3 nos furos do Mega
    "megadrive_sms-v1.1": {"Q2": (70.0, 35.0, 0), "R2": (75.2, 37.5, 0), "R4": (59.4, 36.5, 0)},
    "gb_gba-v1.0": {"F1": (70.75, 15.7, 90)},
    "gb_gba-v1.1": {"F1": (70.75, 15.7, 90)},
    "megadrive-v1.2": {"F1": (67.0, 12.0, 0)},
    "16_bits-v1.3": {"Q5": (59.87, 8.93, 0), "C9": (70.45, 8.25, -90), "C8": (61.7, 37.0, -90)},
    "16_bits-v1.0-f1": {"F1": (68.87, 39.38, 0)},                # D313: a placa que a chave "16_bits-v1.0" (D309) já tinha mudado
    "famicom_nes-v1.0": {"U1": (64.76, 44.0, 90)},               # D315: o módulo Si5351, em pé, ficava sob a carcaça do cartucho de NES
    "famicom_nes-v1.0-f1": {"F1": (-10.5, 52.0, 0), "C1": (-9.0, 44.0, -90)},      # D328: a placa que a chave "famicom_nes-v1.0" já tinha mudado; F1 estava sob a carcaça de Famicom
    "famicom_nes-v1.1": {"U1": (48.0, 47.2, 90)},                # D316: o mesmo nas outras placas com slot NES
    "8_bits-v1.0": {"U1": (66.0, 43.4, 90)},
    "8_bits-v1.1": {"U1": (46.0, 44.0, 90)},
    **{f"{p}-{v}": {"U1": (128.0, 79.0, 0)} for p in ("16_and_8_bits", "completa") for v in ("v1.0", "v1.1")},      # também estava sob a do SNES
}
_F1U3 = {"F1": (118.47, 57.97, 0), "U3": (102.47, 48.97, -90), "D1": (102.5, 10.5, 0)}
K9 = {                                                           # D330: peças altas que ficavam sob a carcaça de um cartucho (tools/check_carcacas.py)
    "8_bits-v1.0-k9": {"F1": (-10.5, 52.0, 0), "C1": (-9.0, 44.0, -90)},           # como na famicom_nes v1.0 (D328)
    "8_bits-v1.1-k9": {"U2": (72.29, 10.44, 0), "C6": (84.5, 7.45, -90)},
    "famicom_nes-v1.1-k9": {"U2": (72.29, 10.44, 0), "C5": (83.25, 7.45, -90)},
    "16_and_8_bits-v1.0-k9": {**_F1U3, "U3": (113.47, 51.47, 0)},                # no lugar das outras, a /CIC_DATA_1 não fecha
    "16_and_8_bits-v1.1-k9": {**_F1U3, "Q2": (70.45, 31.95, 90)},
    "completa-v1.0-k9": _F1U3,
    "completa-v1.1-k9": _F1U3,
    "nes-v1.0-k9": {"C4": (10.15, 11.95, -90)},
    "nes-v1.2-k9": {"Q2": (84.45, 36.95, 0)},
    "famicom-v1.0-k9": {"C4": (4.15, 15.95, -90)},
    "famicom-v1.2-k9": {"J1": (64.45, 46.45, -90), "Q5": (79.03, 37.55, 0)},
}
K6.update(K9)
MOVER.update(K6)
TEXTO["megadrive_sms-v1.1"] = {"Q2": (67.0, 35.3, 0), "R2": (80.0, 38.3, 0), "R4": (60.7, 34.5, 0)}
TEXTO["gb_gba-v1.0"] = TEXTO["gb_gba-v1.1"] = {"F1": (66.55, 35.91, 90)}
TEXTO["megadrive-v1.2"] = {"F1": (87.2, 16.2, 0)}
TEXTO["16_bits-v1.3"] = {"Q5": (63.53, 12.49, 0), "C9": (70.45, 10.99, 0), "C8": (61.7, 32.26, 0)}
TEXTO["16_bits-v1.0-f1"] = {"F1": (70.0, 43.9, 0)}
TEXTO["famicom_nes-v1.0"] = {"U1": (61.6, 44.0, 0)}
TEXTO["famicom_nes-v1.0-f1"] = {"F1": (13.5, 52.0, 0), "C1": (-2.8, 42.0, 0)}
TEXTO["famicom_nes-v1.1"] = {"U1": (44.8, 47.2, 0), "F1": (62.5, 41.2, 0)}
TEXTO["8_bits-v1.0"] = {"U1": (62.8, 43.4, 0)}
TEXTO["8_bits-v1.1"] = {"U1": (42.8, 44.0, 0)}
TEXTO.update({f"{p}-{v}": {"U1": (128.0, 82.1, 0)} for p in ("16_and_8_bits", "completa") for v in ("v1.0", "v1.1")})
TEXTO.update({k: {} for k in K9})                                # as referências andam com a peça; o que encostar sai com tools/boards/silk_refs.py
TEXTO["8_bits-v1.0-k9"] = {"F1": (13.5, 52.0, 0), "C1": (-2.8, 42.0, 0)}
TEXTO["famicom-v1.2-k9"] = {"J1": (58.8, 46.45, 0)}
DESLOCA = {                                                      # textos da placa que saem do lugar novo das peças: (dx, dy[, ângulo]) em mm, y para cima
    "famicom_nes-v1.0": {"Si5351": (-19.12, 2.1, 0)},
    "famicom_nes-v1.0-f1": {"FUSIVEL 5x20 500 mA": (9.8, -8.0, 0)},
    "famicom_nes-v1.1": {"Si5351": (-23.5, 8.2, 0), "FUSIVEL 5x20 500 mA": (-1.0, -9.8)},
    "8_bits-v1.0": {"Si5351": (-17.88, 1.5, 0)},
    "8_bits-v1.1": {"Si5351": (-37.88, 2.1, 0)},
    **{f"{p}-{v}": {"Si5351  pino 1 = VIN": (2.0, 5.0)} for p in ("16_and_8_bits", "completa") for v in ("v1.0", "v1.1")},
    "gb_gba-v1.0": {"FUSIVEL 5x20 500 mA": (2.8, 0)},
    "gb_gba-v1.1": {"FUSIVEL 5x20 500 mA": (2.8, 0)},
    "megadrive-v1.2": {"FUSIVEL 5x20 500 mA": (3.3, 2.0), "Adaptado por: github.com/legendaryredfox/oscr_minimal": (-10, 0),
                       "Baseado no Open Source Cartridge Reader de sanni — CC BY 4.0": (-10, 0), "Projeto original: github.com/sanni/cartreader": (-10, 0)},
}
DESLOCA["8_bits-v1.0-k9"] = {"FUSIVEL 5x20 500 mA": (0.2, 18.2)}
DESLOCA["famicom-v1.2-k9"] = {"TRAVA 3,3 V": (-6.0, 11.35)}
DESLOCA.update({f"{p}-{v}-k9": {"Si5351  pino 1 = VIN": (0, 26.0), "FUSIVEL 5x20 500 mA": (1.28, -23.0)} for p in ("16_and_8_bits", "completa") for v in ("v1.0", "v1.1")})
LINHA = "Projeto original: github.com/sanni/cartreader"                 # nestas placas o texto passava onde o R1 ficou: (x, y) do centro
LINHA_XY = {"8_bits": (32.0, 31.9), "nes": (32.0, 31.9), "n64": (43.0, 48.1)}
DATA = "2026-12-23" if sys.argv[1] in K9 else "2026-12-22" if sys.argv[1] == "famicom_nes-v1.0-f1" else "2026-12-19" if sys.argv[1] in ("16_bits-v1.0", *K6) else "2026-12-18"     # data do silk, para distinguir dos gerbers com o defeito
PASSO, FOLGA, BORDA = 0.1, 0.27 if sys.argv[1] == "megadrive_sms-v1.1" else 0.23, 0.6      # a ponta fora da grade pode comer até 0,07 mm da folga
FINO = 4                                                         # os obstáculos são desenhados numa grade FINO vezes mais fina e amostrados no centro da célula
VIA_D, VIA_F = 0.6, 0.3
CUSTO_VIA = 2.5                                                  # em mm de trilha
# furos do Mega (x, y, raio) onde as redes refeitas não passam: a cabeça do M3 encosta ali. Nas placas de K6 o bloqueio vale para a face de baixo e
# as vias: o shield não tem furo nesses pontos, então o parafuso fica todo do lado do Mega
FUROS = [(15.24, 50.8, 3.3)] if sys.argv[1] == "16_bits-v1.0" else [(66.04, 7.62, 3.3), (66.04, 35.56, 3.3)] if sys.argv[1] in K6 else []
CAMADAS = (pcbnew.F_Cu, pcbnew.B_Cu)
POTENCIA = ("+5V", "+5V_CART", "VCC_CART", "+3V3")

placa, path = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
a1 = b.FindFootprintByReference("A1")
OX, OY = tomm(a1.GetX()), tomm(a1.GetY())
_bb = b.GetBoardEdgesBoundingBox()
X0, X1, Y0, Y1 = tomm(_bb.GetLeft()), tomm(_bb.GetRight()), tomm(_bb.GetTop()), tomm(_bb.GetBottom())
W, H = int((X1 - X0) / PASSO) + 1, int((Y1 - Y0) / PASSO) + 1


def pads():
    return [p for f in b.GetFootprints() for p in f.Pads()]


def cel(v):
    return round((tomm(v.x) - X0) / PASSO), round((tomm(v.y) - Y0) / PASSO)


def ponto(c):
    return pcbnew.VECTOR2I(mm(X0 + c[0] * PASSO), mm(Y0 + c[1] * PASSO))


def em(item, lay):
    return item.IsOnLayer(lay)


def pinta(draw, item, lay, infla):
    """Desenha o item, crescido de `infla` mm, na grade."""
    poly = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(poly, lay, mm(infla), mm(0.01), pcbnew.ERROR_OUTSIDE)
    for i in range(poly.OutlineCount()):
        o = poly.Outline(i)
        pts = [((tomm(o.CPoint(k).x) - X0) / PASSO * FINO, (tomm(o.CPoint(k).y) - Y0) / PASSO * FINO) for k in range(o.PointCount())]
        if len(pts) > 2:
            draw.polygon(pts, fill=1, outline=1)


def circulo(draw, pos, r):
    x, y, r = (tomm(pos.x) - X0) / PASSO * FINO, (tomm(pos.y) - Y0) / PASSO * FINO, r / PASSO * FINO
    draw.ellipse([x - r, y - r, x + r, y + r], fill=1)


def obstaculos(net, larg):
    """Células proibidas para o centro da trilha (por camada) e para o centro de uma via."""
    trilha, via = [], Image.new("1", (W * FINO, H * FINO))
    dv = ImageDraw.Draw(via)
    itens = [i for i in list(b.GetTracks()) + pads()]
    for lay in CAMADAS:
        im = Image.new("1", (W * FINO, H * FINO))
        d = ImageDraw.Draw(im)
        for i in itens:
            if i.GetNetCode() != net and em(i, lay):
                pinta(d, i, lay, FOLGA + larg / 2)
                pinta(dv, i, lay, FOLGA + VIA_D / 2)
        trilha.append(im)
    for i in itens:                                              # furos: a via fica a 0,3 mm de qualquer um, a trilha a 0,27 mm dos de outra rede
        r = tomm(i.GetDrillValue()) / 2 if i.GetClass() == "PCB_VIA" else tomm(max(i.GetDrillSize().x, i.GetDrillSize().y)) / 2 if i.GetClass() == "PAD" else 0
        if r:
            circulo(dv, i.GetPosition(), r + 0.3 + VIA_F / 2)
            if i.GetNetCode() != net or not net:
                for im in trilha:
                    circulo(ImageDraw.Draw(im), i.GetPosition(), r + 0.27 + larg / 2)
    for im in [trilha[1], via] if placa in K6 else trilha + [via]:
        for fx, fy, fr in FUROS:
            circulo(ImageDraw.Draw(im), pcbnew.VECTOR2I(mm(OX + fx), mm(OY - fy)), fr + larg / 2)
    bb = b.GetBoardEdgesBoundingBox()
    bx = [(tomm(bb.GetLeft()) - X0) / PASSO, (tomm(bb.GetTop()) - Y0) / PASSO, (tomm(bb.GetRight()) - X0) / PASSO, (tomm(bb.GetBottom()) - Y0) / PASSO]
    out = []
    for im, meia in ((trilha[0], larg / 2), (trilha[1], larg / 2), (via, VIA_D / 2)):
        m = np.array(im, dtype=bool)[::FINO, ::FINO]
        k = (BORDA + meia) / PASSO
        yy, xx = np.mgrid[0:H, 0:W]
        out.append(m | (xx < bx[0] + k) | (yy < bx[1] + k) | (xx > bx[2] - k) | (yy > bx[3] - k))
    return out


def itens_da_rede(net):
    return [i for i in list(b.GetTracks()) + pads() if i.GetNetCode() == net]


def ancoras(i):
    return (i.GetStart(), i.GetEnd()) if i.GetClass() == "PCB_TRACK" else (i.GetPosition(),)


def tocam(p, q):
    """A ponta de uma trilha dentro do cobre do outro item, ou dois pads/vias com o centro de um no outro. Encostar de lado, ou um pad no meio de uma
    trilha, não conta: aí o `liga` corta a trilha no ponto, e a poda pode tirar o pedaço que sobra."""
    if not any(em(p, l) and em(q, l) for l in CAMADAS):
        return False
    tp, tq = p.GetClass() == "PCB_TRACK", q.GetClass() == "PCB_TRACK"
    return (any(q.HitTest(v) for v in ancoras(p)) if tp or not tq else False) or (any(p.HitTest(v) for v in ancoras(q)) if tq or not tp else False)


def grupos(net):
    its = itens_da_rede(net)
    pai = list(range(len(its)))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    for i in range(len(its)):
        for j in range(i):
            if raiz(i) != raiz(j) and its[i].GetBoundingBox().Intersects(its[j].GetBoundingBox()) and tocam(its[i], its[j]):
                pai[raiz(i)] = raiz(j)
    g = {}
    for i, it in enumerate(its):
        g.setdefault(raiz(i), []).append(it)
    return list(g.values())


def alvos(grupo):
    """célula (camada, x, y) -> ponto exato do cobre do grupo"""
    r = {}
    for it in grupo:
        if it.GetClass() in ("PCB_VIA", "PAD"):
            pts, lays = [pcbnew.VECTOR2I(it.GetPosition())], [k for k, l in enumerate(CAMADAS) if em(it, l)]
        else:
            s, e = pcbnew.VECTOR2I(it.GetStart()), pcbnew.VECTOR2I(it.GetEnd())
            n = max(1, int(math.hypot(e.x - s.x, e.y - s.y) / mm(PASSO)))
            pts = [pcbnew.VECTOR2I(round(s.x + (e.x - s.x) * k / n), round(s.y + (e.y - s.y) * k / n)) for k in range(n + 1)]
            pts = [next((q for q in (s, e) if math.hypot(v.x - q.x, v.y - q.y) < mm(0.2)), v) for v in pts]      # perto da ponta, usa a ponta
            lays = [CAMADAS.index(it.GetLayer())]
        for p in pts:
            x, y = cel(p)
            if 0 <= x < W and 0 <= y < H:
                for k in lays:
                    r.setdefault((k, x, y), p)
    return r


VIZ = [(dx, dy, math.hypot(dx, dy) * PASSO) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def corta(net, p):
    """Divide em duas a trilha da rede que passa por `p` no meio, para a poda poder tirar só o pedaço que sobrou.
    O corte é no eixo da trilha: cortar em `p` fora do eixo entortaria uma trilha larga e comeria a folga (D330)."""
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == net and t.HitTest(p) and min(
                math.hypot(p.x - q.x, p.y - q.y) for q in (t.GetStart(), t.GetEnd())) > mm(0.15):
            ini, fim = pcbnew.VECTOR2I(t.GetStart()), pcbnew.VECTOR2I(t.GetEnd())      # cópia: o GetEnd devolve uma referência, que o SetEnd muda
            c2 = (fim.x - ini.x) ** 2 + (fim.y - ini.y) ** 2
            k = ((p.x - ini.x) * (fim.x - ini.x) + (p.y - ini.y) * (fim.y - ini.y)) / c2 if c2 else 0
            if not 0 < k < 1:
                continue
            q = pcbnew.VECTOR2I(round(ini.x + (fim.x - ini.x) * k), round(ini.y + (fim.y - ini.y) * k))
            t.SetEnd(q)
            n = pcbnew.PCB_TRACK(b)
            n.SetStart(q); n.SetEnd(fim); n.SetLayer(t.GetLayer()); n.SetWidth(t.GetWidth()); n.SetNetCode(net); b.Add(n)


def liga(net, larg):
    """Liga dois grupos da rede pelo caminho mais curto. Devolve falso se não há caminho."""
    gs = sorted(grupos(net), key=len)
    ori = alvos(gs[0])
    des = {}
    for g in gs[1:]:
        for k, v in alvos(g).items():
            des.setdefault(k, v)
    if not ori or not des:
        return False
    t0, t1, vv = obstaculos(net, larg)
    livre = (~t0, ~t1)
    dist, prev = {}, {}
    fila = []
    for s in ori:
        if livre[s[0]][s[2], s[1]]:
            dist[s] = 0.0
            heapq.heappush(fila, (0.0, s, None))
    fim = None
    feito = set()
    while fila:
        d, c, dr = heapq.heappop(fila)
        if c in feito:
            continue
        feito.add(c)
        if c in des:
            fim = c
            break
        k, x, y = c
        for dx, dy, cu in VIZ:
            n = (k, x + dx, y + dy)
            if 0 <= n[1] < W and 0 <= n[2] < H and n not in feito and livre[k][n[2], n[1]]:
                nd = d + cu + (0.15 if dr is not None and dr != (dx, dy) else 0)
                if nd < dist.get(n, 1e9):
                    dist[n], prev[n] = nd, c
                    heapq.heappush(fila, (nd, n, (dx, dy)))
        n = (1 - k, x, y)
        if n not in feito and not vv[y, x] and livre[1 - k][y, x] and d + CUSTO_VIA < dist.get(n, 1e9):
            dist[n], prev[n] = d + CUSTO_VIA, c
            heapq.heappush(fila, (d + CUSTO_VIA, n, None))
    if fim is None:
        return False
    cam = [fim]
    while cam[-1] in prev:
        cam.append(prev[cam[-1]])
    cam.reverse()
    pts = [(c[0], ponto(c[1:])) for c in cam]
    pts[0] = (pts[0][0], ori[cam[0]])
    pts[-1] = (pts[-1][0], des[cam[-1]])
    perto = lambda p, q: math.hypot(p.x - q.x, p.y - q.y) < mm(0.005)
    if len(pts) > 2 and perto(pts[0][1], pts[1][1]):               # o ponto da grade é o próprio ponto do cobre, a menos do arredondamento
        pts[1] = (pts[1][0], pts[0][1])
    if len(pts) > 2 and perto(pts[-1][1], pts[-2][1]):
        pts[-2] = (pts[-2][0], pts[-1][1])
    corta(net, pts[0][1])
    corta(net, pts[-1][1])
    i = 0
    while i < len(cam) - 1:                                       # junta as células em linha reta
        if cam[i][0] != cam[i + 1][0]:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pts[i][1]); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_F)); v.SetNetCode(net); b.Add(v)
            i += 1
            continue
        j, passo = i + 1, (cam[i + 1][1] - cam[i][1], cam[i + 1][2] - cam[i][2])
        while j + 1 < len(cam) and cam[j + 1][0] == cam[i][0] and (cam[j + 1][1] - cam[j][1], cam[j + 1][2] - cam[j][2]) == passo:
            j += 1
        if not perto(pts[i][1], pts[j][1]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pts[i][1]); t.SetEnd(pts[j][1]); t.SetLayer(CAMADAS[cam[i][0]]); t.SetWidth(mm(larg)); t.SetNetCode(net); b.Add(t)
        i = j
    if len(cam) == 1 and not perto(ori[cam[0]], des[cam[0]]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(ori[cam[0]]); t.SetEnd(des[cam[0]]); t.SetLayer(CAMADAS[cam[0][0]]); t.SetWidth(mm(larg)); t.SetNetCode(net); b.Add(t)
    return True


def com_pad(net):
    return sum(1 for g in grupos(net) if any(i.GetClass() == "PAD" for i in g))


def corta_encontros(net):
    """Divide as trilhas da rede onde outra trilha ou via termina no meio delas: sem isso a poda tiraria a trilha inteira por causa de uma ponta solta.
    O corte é no eixo da trilha (a projeção da ponta da outra), para não entortar o cobre."""
    for o in itens_da_rede(net):
        for v in [pcbnew.VECTOR2I(q) for q in ancoras(o)] if o.GetClass() != "PAD" else []:
            for t in itens_da_rede(net):
                if t.GetClass() != "PCB_TRACK" or t.m_Uuid.AsString() == o.m_Uuid.AsString() or not em(o, t.GetLayer()) or not t.HitTest(v):
                    continue
                s, e = pcbnew.VECTOR2I(t.GetStart()), pcbnew.VECTOR2I(t.GetEnd())
                c = math.hypot(e.x - s.x, e.y - s.y)
                k = ((v.x - s.x) * (e.x - s.x) + (v.y - s.y) * (e.y - s.y)) / c if c else 0
                if mm(0.15) < k < c - mm(0.15):
                    q = pcbnew.VECTOR2I(round(s.x + (e.x - s.x) * k / c), round(s.y + (e.y - s.y) * k / c))
                    t.SetEnd(q)
                    n = pcbnew.PCB_TRACK(b)
                    n.SetStart(q); n.SetEnd(e); n.SetLayer(t.GetLayer()); n.SetWidth(t.GetWidth()); n.SetNetCode(net); b.Add(n)


def junta_pontas(net):
    """Toco de menos de 0,3 mm com uma ponta solta, que faz a ponte entre duas pontas de trilha quase no mesmo lugar: leva a ponta solta até a outra trilha.
    O cobre fica dentro do que já existia, então a folga não muda."""
    for t in itens_da_rede(net):
        if t.GetClass() != "PCB_TRACK" or not 0 < t.GetLength() < mm(0.3):
            continue
        pontas = [(round(v.x), round(v.y)) for o in itens_da_rede(net) if em(o, t.GetLayer()) and o.m_Uuid.AsString() != t.m_Uuid.AsString() for v in ancoras(o)]
        for fixa, solta, poe in ((t.GetStart(), t.GetEnd(), t.SetEnd), (t.GetEnd(), t.GetStart(), t.SetStart)):
            fixa, solta = (fixa.x, fixa.y), (solta.x, solta.y)
            if fixa not in pontas or solta in pontas:
                continue
            q = next((v for v in pontas if v != fixa and math.dist(v, fixa) < mm(0.2) and t.HitTest(pcbnew.VECTOR2I(*v))), None)
            if q:
                poe(pcbnew.VECTOR2I(*q))
                break


def poda(net):
    """Apaga as trilhas da rede com uma ponta solta (a ponta que chegava ao pad antigo), em cadeia; e vias sem trilha."""
    n, fica, inteira = 0, set(), com_pad(net)
    while True:
        its = itens_da_rede(net)
        fora = None
        for t in its:
            if t.m_Uuid.AsString() in fica:
                continue
            if t.GetClass() == "PCB_VIA":
                viz = [o for o in its if o.m_Uuid.AsString() != t.m_Uuid.AsString() and tocam(t, o)]
                if len(viz) < 2:
                    fora = t
                    break
                if placa in K6 and not all(any(em(o, l) for o in viz) for l in CAMADAS):      # cobre numa face só: sai se não une trilhas
                    ng = len(grupos(net))
                    b.RemoveNative(t)
                    junto = len(grupos(net)) == ng
                    b.Add(t)
                    if junto:
                        fora = t
                        break
            elif t.GetClass() == "PCB_TRACK":
                for p in (t.GetStart(), t.GetEnd()):
                    if not any(o.m_Uuid.AsString() != t.m_Uuid.AsString() and em(o, t.GetLayer()) and o.HitTest(p) for o in its):
                        fora = t
                        break
                if fora:
                    break
        if fora is None:                                          # toco curto com as duas pontas dentro de outro cobre da rede: sai se não ligava nada
            ng = len(grupos(net))
            for t in its:
                if t.GetClass() == "PCB_TRACK" and t.GetLength() < mm(1.0 if placa in K6 else 0.3):
                    b.RemoveNative(t)
                    if len(grupos(net)) == ng:
                        n += 1
                        break
                    b.Add(t)
            else:
                return n
            continue
        b.RemoveNative(fora)
        if placa in K6 and com_pad(net) > inteira:                # separaria pads: volta
            b.Add(fora)
            fica.add(fora.m_Uuid.AsString())
            continue
        n += 1


gnd = b.FindNet("GND").GetNetCode()
movidos, redes, largura = [], {}, {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK":
        largura.setdefault(t.GetNetCode(), []).append(t.GetWidth())
gnd_velho = []                                                   # onde estavam os pads de GND das peças movidas
for ref, (xm, ym, rot) in MOVER[placa].items():
    f = b.FindFootprintByReference(ref)
    gnd_velho += [pcbnew.VECTOR2I(p.GetPosition()) for p in f.Pads() if p.GetNetCode() == gnd]
    f.SetOrientationDegrees(rot)
    f.SetPosition(pcbnew.VECTOR2I(mm(OX + xm), mm(OY - ym)))
    for g in f.GraphicalItems():                                 # o "+" dos polarizados continua em pé
        if g.GetClass() == "PCB_TEXT" and g.GetText() == "+":
            g.SetTextAngleDegrees(0)
    movidos += list(f.Pads())
for p in movidos:
    redes[p.GetNetCode()] = p.GetNetname()
apagadas = 0
for t in list(b.GetTracks()):
    bate = any(t.GetNetCode() != p.GetNetCode() and p.GetEffectiveShape(pcbnew.F_Cu).Collide(t.GetEffectiveShape(), mm(0.21)) for p in movidos)
    if t.GetNetCode() in redes and t.GetNetCode() != gnd:
        bate |= (placa not in K6 or t.IsOnLayer(pcbnew.B_Cu)) and any(t.GetEffectiveShape().Collide(pcbnew.VECTOR2I(mm(OX + fx), mm(OY - fy)), mm(fr)) for fx, fy, fr in FUROS)
    if bate or (t.GetNetname() == "Net-(D1-K)" and "R1" in MOVER[placa]):      # a rede do LED é só R1 e D1: refeita inteira
        redes[t.GetNetCode()] = t.GetNetname()
        b.RemoveNative(t)
        apagadas += 1
for t in list(b.GetTracks()):                                    # trilhas de comprimento zero que o Freerouting deixou nas redes refeitas
    if t.GetClass() == "PCB_TRACK" and t.GetNetCode() in redes and math.hypot(t.GetStart().x - t.GetEnd().x, t.GetStart().y - t.GetEnd().y) < mm(0.005):
        b.RemoveNative(t)
for n in redes:
    for g in grupos(n) if n != gnd else []:                      # pedaço que ficou sem nenhum pad
        if not any(i.GetClass() == "PAD" for i in g):
            for i in g:
                b.RemoveNative(i)
                apagadas += 1
while placa in K6 and gnd_velho:                                 # trilha de GND que ia ao pad antigo: sai em cadeia até achar outro cobre
    v = gnd_velho.pop()
    its = itens_da_rede(gnd)
    if sum(1 for i in its if i.HitTest(v)) == 1:
        t = next(i for i in its if i.HitTest(v))
        if t.GetClass() == "PCB_TRACK" and min(math.hypot(v.x - q.x, v.y - q.y) for q in (t.GetStart(), t.GetEnd())) < mm(0.6):
            gnd_velho.append(pcbnew.VECTOR2I(max((t.GetStart(), t.GetEnd()), key=lambda q: math.hypot(v.x - q.x, v.y - q.y))))
            b.RemoveNative(t)
            apagadas += 1
for ref, (xm, ym, rot) in TEXTO[placa].items():                  # a referência no silk, fora das peças vizinhas
    r = b.FindFootprintByReference(ref).Reference()
    r.SetPosition(pcbnew.VECTOR2I(mm(OX + xm), mm(OY - ym)))
    r.SetTextAngleDegrees(rot)
for d in b.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        d.SetText(re.sub(r"\b20\d\d-\d\d-\d\d\b", DATA, d.GetText()))
        dx, dy, *ang = DESLOCA.get(placa, {}).get(d.GetText(), (0, 0))
        d.Move(pcbnew.VECTOR2I(mm(dx), mm(-dy)))
        if ang:
            d.SetTextAngleDegrees(ang[0])
        if d.GetText() == LINHA and placa in LINHA_XY:
            d.SetPosition(pcbnew.VECTOR2I(mm(OX + LINHA_XY[placa][0]), mm(OY - LINHA_XY[placa][1])))
print(f"{placa}: {apagadas} trilhas e vias apagadas; redes:", ", ".join(sorted(redes.values())))
ok = True
primeiro = os.environ.get("PRIMEIRO", "").split()                   # redes que não fecharam na tentativa anterior: vão na frente
falhou = []
ordem = sorted((n for n in redes if n != gnd), key=lambda n: (primeiro.index(redes[n]) if redes[n] in primeiro else 99, redes[n] in POTENCIA, redes[n] == "Net-(D1-K)", redes[n]))
for n in ordem:
    w = [0.8, 0.5, 0.3] if redes[n] in POTENCIA else [tomm(int(np.median(largura.get(n, [mm(0.3)]))))]
    while len(grupos(n)) > 1:
        usada = next((k for k in w if liga(n, k)), None)
        if usada is None:
            print("  SEM CAMINHO:", redes[n], len(grupos(n)), "grupos")
            ok = False
            falhou.append(redes[n])
            break
        print(f"  {redes[n]}: ligada com {usada:.2f} mm")
    if placa in K6:
        corta_encontros(n)
    print(f"  {redes[n]}: {poda(n)} pontas soltas apagadas")
    if placa in K6:
        junta_pontas(n)
if not ok:
    tenta = falhou + [n for n in primeiro if n not in falhou]
    if tenta == primeiro or int(os.environ.get("TENTATIVA", "1")) >= 12:
        sys.exit(1)
    print("  nova tentativa, primeiro:", *tenta, flush=True)
    os.environ.update(PRIMEIRO=" ".join(tenta), TENTATIVA=str(int(os.environ.get("TENTATIVA", "1")) + 1))
    os.execv(sys.executable, [sys.executable, *sys.argv])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
