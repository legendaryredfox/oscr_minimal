#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extrai as ligações de um adaptador passivo a partir dos gerbers de cobre (GTL e GBL), sem esquema: pads retangulares
(dedos de borda e conector, aberturas dadas na linha de comando), vias e trilhas. Usado na D259 para cruzar a tabela do
adaptador do Commodore 64 com o PCB publicado pelo OSCR. Regiões (G36/G37, plano de terra) ficam de fora, então GND pode
aparecer em grupos separados. Imprime um grupo por linha: (camada, abertura, x, y) de cada pad ligado.

Uso: python3 -I tools/gerber_net.py TOPO.GTL BAIXO.GBL [abertura ...]   (padrão: 10 11)"""
import re, sys, math
from collections import defaultdict

def parse(path):
    ap = {}; cur = None; x = y = 0; flashes = []; segs = []; region = False; div = 1e5
    for raw in open(path).read().replace('\n', '').split('*'):
        s = raw.strip().strip('%')
        m = re.match(r'FSLAX(\d)(\d)Y', s)
        if m: div = 10.0 ** int(m.group(2)); continue          # casas decimais do formato (KiCad 4.6 ou 4.5, EAGLE 3.4)
        m = re.match(r'ADD(\d+)([RCO]),([\d.]+)(?:X([\d.]+))?', s)
        if m:
            w = float(m.group(3)); h = float(m.group(4)) if m.group(4) else w
            ap[int(m.group(1))] = (m.group(2), w, h); continue
        if s.startswith('G36'): region = True; continue
        if s.startswith('G37'): region = False; continue
        m = re.fullmatch(r'(?:G0?1)?D(\d+)', s)
        if m and int(m.group(1)) >= 10: cur = int(m.group(1)); continue
        m = re.fullmatch(r'(?:G0?1)?(?:X(-?\d+))?(?:Y(-?\d+))?D0?([123])', s)
        if m:
            nx = int(m.group(1)) / div if m.group(1) else x
            ny = int(m.group(2)) / div if m.group(2) else y
            op = m.group(3)
            if op == '3': flashes.append((cur, nx, ny))
            elif op == '1' and not region: segs.append((cur, x, y, nx, ny))
            x, y = nx, ny
    return ap, flashes, segs

def pseg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

def main(top, bot, pad_aps):
    pad_aps = set(pad_aps)
    nodes = []          # (kind, layer, data)
    parent = []
    def new(n):
        nodes.append(n); parent.append(len(parent)); return len(parent) - 1
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    def union(a, b): parent[find(a)] = find(b)
    vias = []
    layers = {}
    for L, path in (('T', top), ('B', bot)):
        ap, fl, sg = parse(path)
        pads = []; segs = []
        for d, x, y in fl:
            k, w, h = ap[d]
            if d in pad_aps:
                pads.append((new(('pad', L, d, x, y)), x, y, w, h))
            elif k == 'C':
                vias.append((L, x, y, w / 2))
        for d, x1, y1, x2, y2 in sg:
            segs.append((new(('seg', L)), x1, y1, x2, y2, ap[d][1] / 2))
        layers[L] = (pads, segs)
    # vias: une as camadas pela posição
    vnodes = {}
    for L, x, y, r in vias:
        key = (round(x, 3), round(y, 3))
        if key not in vnodes: vnodes[key] = (new(('via', x, y)), x, y, r)
    tol = 0.001
    for L, (pads, segs) in layers.items():
        for i, x1, y1, x2, y2, hw in segs:
            for (px, py) in ((x1, y1), (x2, y2)):
                for p, x, y, w, h in pads:
                    if abs(px - x) <= w / 2 + tol and abs(py - y) <= h / 2 + tol: union(i, p)
                for v, x, y, r in vnodes.values():
                    if math.hypot(px - x, py - y) <= r + hw + tol: union(i, v)   # a ponta redonda da trilha encosta no anel
                for j, a1, b1, a2, b2, hw2 in segs:
                    if j != i and pseg(px, py, a1, b1, a2, b2) <= hw + hw2 - 0.0005: union(i, j)
    return nodes, find, layers

if __name__ == '__main__':
    top, bot = sys.argv[1], sys.argv[2]
    nodes, find, layers = main(top, bot, [int(a) for a in sys.argv[3:]] or [10, 11])
    groups = defaultdict(list)
    for L, (pads, _) in layers.items():
        for p, x, y, w, h in pads:
            groups[find(p)].append((L, nodes[p][2], round(x, 4), round(y, 4)))
    for g in groups.values():
        print(sorted(g))
