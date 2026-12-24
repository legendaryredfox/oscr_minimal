#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""K-9 (D315, D316, D328, D330): lista as peças altas que ficam sob a carcaça de um cartucho encaixado.

Carcaças da D17, conferidas pelo usuário em 2026-12-22, centradas nos pads do slot (largura x espessura, em mm): SNES 136 x 20, NES 120 x 20,
Famicom 108 x 17. As de Mega Drive, Master System, N64 e GBA não têm medida com fonte e não entram. Ninguém mediu a que altura da placa a carcaça para,
por isso conta como alta qualquer peça das famílias de ALTAS; cerâmicos de disco e resistores não contam (o C2 da 16_bits v1.0 está inteiro sob a
carcaça de SNES e a placa leu cartuchos).
Uso: /usr/bin/python3 tools/check_carcacas.py <placa.kicad_pcb> [...]                 (precisa do módulo pcbnew)
     /usr/bin/python3 tools/check_carcacas.py --vagas REF[,REF...] <placa.kicad_pcb>  lugares livres para a peça REF, como se as outras da lista não existissem
Imprime uma linha por peça ("REF valor: carcaça do SLOT, entra <dx> x <dy> mm") e sai com 1 se achar alguma. Coordenadas: mm a partir do canto inferior
esquerdo do Mega (peça A1), y para cima, posição do pad 1 (as mesmas do tools/boards/k5_local.py)."""
import sys

import numpy as np
import pcbnew

CARCACAS = {"SNES_Slot": (136, 20), "NES_Slot": (120, 20), "FC_Slot": (108, 17)}
ALTAS = ("Fuseholder", "TO-220", "TO-92", "CP_", "PinSocket", "PinHeader", "LED", "DIP-")
MARGEM = 0.25                                                    # o courtyard passa 0,25 mm do corpo da peça
USB_B = (-7.35, 10.9, 30.75, 44.8)                               # com a margem do tools/check_usb_mega.py
FUROS_MEGA = ((13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56), (90.17, 50.8), (96.52, 2.54))
t = pcbnew.ToMM


def nome(f):
    return f.GetFPIDAsString().split(":")[-1]


def caixa(f, ox, oy):
    """Caixa do courtyard (ou do footprint, se ele não tem): x0, x1, y0, y1."""
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return t(bb.GetLeft()) - ox, t(bb.GetRight()) - ox, oy - t(bb.GetBottom()), oy - t(bb.GetTop())


def carcacas(b, ox, oy):
    r = []
    for f in b.GetFootprints():
        if nome(f) in CARCACAS:
            w, e = CARCACAS[nome(f)]
            xs, ys = [t(p.GetX()) - ox for p in f.Pads()], [oy - t(p.GetY()) for p in f.Pads()]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            if max(ys) - min(ys) > max(xs) - min(xs):            # slot em pé
                w, e = e, w
            r.append((f.GetReference(), (cx - w / 2, cx + w / 2, cy - e / 2, cy + e / 2)))
    return r


def entra(a, c):
    return min(a[1], c[1]) - max(a[0], c[0]), min(a[3], c[3]) - max(a[2], c[2])


def abre(path):
    b = pcbnew.LoadBoard(path)
    a1 = b.FindFootprintByReference("A1")
    if not a1:
        return b, None, None
    return b, t(a1.GetX()), t(a1.GetY())


def sob_carcaca(path):
    b, ox, oy = abre(path)
    if ox is None:
        return []
    r = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        if nome(f).startswith(ALTAS):
            for ref, c in carcacas(b, ox, oy):
                dx, dy = entra(caixa(f, ox, oy), c)
                if dx > MARGEM and dy > MARGEM:
                    r.append(f"{f.GetReference()} {f.GetValue()}: carcaça do {ref}, entra {dx:.1f} x {dy:.1f} mm")
    return r


def vagas(path, refs, passo=0.5, folga=0.3):
    """(distância até o lugar atual, x, y, rotação, área ocupada) de cada lugar livre para refs[0], o mais perto primeiro."""
    b, ox, oy = abre(path)
    f = b.FindFootprintByReference(refs[0])
    e = b.GetBoardEdgesBoundingBox()
    borda = t(e.GetLeft()) - ox, t(e.GetRight()) - ox, oy - t(e.GetBottom()), oy - t(e.GetTop())
    cs = [c for _, c in carcacas(b, ox, oy)]
    outras = [caixa(g, ox, oy) for g in b.GetFootprints() if g.GetReference() not in (*refs, "A1")]
    pinos = [(t(p.GetX()) - ox, oy - t(p.GetY())) for p in b.FindFootprintByReference("A1").Pads()]
    x0, y0 = t(f.GetX()) - ox, oy - t(f.GetY())
    r = []
    gx, gy = np.meshgrid(np.arange(borda[0], borda[1], passo), np.arange(borda[2], borda[3], passo))
    for rot in (0, 90, 180, -90):
        f.SetOrientationDegrees(rot)
        c = caixa(f, ox, oy)
        px, py = t(f.GetX()) - ox, oy - t(f.GetY())
        a0, a1, a2, a3 = gx + c[0] - px, gx + c[1] - px, gy + c[2] - py, gy + c[3] - py
        ok = (a0 > borda[0] + .5) & (a1 < borda[1] - .5) & (a2 > borda[2] + .5) & (a3 < borda[3] - .5)
        for o in cs + outras:
            ok &= ~((np.minimum(a1, o[1]) - np.maximum(a0, o[0]) > -folga) & (np.minimum(a3, o[3]) - np.maximum(a2, o[2]) > -folga))
        for qx, qy in pinos:
            ok &= ~((a0 - 1.1 < qx) & (qx < a1 + 1.1) & (a2 - 1.1 < qy) & (qy < a3 + 1.1))
        for p in f.Pads():
            mx, my = gx + t(p.GetX()) - ox - px, gy + oy - t(p.GetY()) - py
            ok &= ~((USB_B[0] < mx) & (mx < USB_B[1]) & (USB_B[2] < my) & (my < USB_B[3]))
            for hx, hy in FUROS_MEGA:
                ok &= (mx - hx) ** 2 + (my - hy) ** 2 >= 4.0 ** 2
        r += [(round(float(np.hypot(gx[k] - x0, gy[k] - y0)), 1), round(float(gx[k]), 2), round(float(gy[k]), 2), rot,
               [round(float(v[k]), 1) for v in (a0, a1, a2, a3)]) for k in zip(*np.nonzero(ok))]
    return sorted(r)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--vagas"]:
        for d, x, y, rot, a in vagas(args[2], args[1].split(",")):
            print(f"{x:.2f} {y:.2f} {rot} a {d} mm do lugar atual, ocupa x {a[0]}..{a[1]} y {a[2]}..{a[3]}")
        sys.exit(0)
    ruim = 0
    for path in args:
        for a in sob_carcaca(path):
            print(f"{path}: {a}" if len(args) > 1 else a)
            ruim += 1
    sys.exit(1 if ruim else 0)
