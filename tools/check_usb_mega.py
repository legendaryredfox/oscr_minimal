#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""K-5 (D238): lista os pads de furo passante que ficam sobre a carcaça metálica do USB-B do Mega (GND), que quase encosta na face de baixo do shield.

Área em coordenadas do Mega (origem no canto inferior esquerdo, y para cima): x -6,35 a 9,9 mm, y 31,75 a 43,8 mm (aproximada, não medida; D238),
mais 1 mm de margem. Pads SMD da face de cima não contam (não atravessam a placa). O Mega é a peça A1.
K-6 (D309, D312): lista também os pads de furo passante com a borda a menos de 2,75 mm do centro de um furo de fixação do Mega, onde a cabeça de um
parafuso M3 (5,5 mm de diâmetro) encostaria na solda do shield.
Uso: /usr/bin/python3 tools/check_usb_mega.py <placa.kicad_pcb> [...]   (precisa do módulo pcbnew)
Imprime uma linha por pad ("REF.pad rede x_m y_m", com "furo do Mega a <borda> mm" nos do K-6) e sai com 1 se achar algum."""
import sys
import pcbnew

USB_B = (-6.35, 9.9, 31.75, 43.8)
MARGEM = 1.0
FUROS = ((13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56), (90.17, 50.8), (96.52, 2.54))      # furos de fixação do Mega 2560 R3
CABECA = 2.75


def pads_no_usb(path):
    b = pcbnew.LoadBoard(path)
    a1 = b.FindFootprintByReference("A1")
    if not a1:
        return []
    if round(a1.GetOrientationDegrees()) % 360:
        raise SystemExit(f"{path}: A1 girado, a conta não vale")
    ox, oy = pcbnew.ToMM(a1.GetX()), pcbnew.ToMM(a1.GetY())
    x0, x1, y0, y1 = USB_B[0] - MARGEM, USB_B[1] + MARGEM, USB_B[2] - MARGEM, USB_B[3] + MARGEM
    achados = []
    for f in b.GetFootprints():
        if f.GetReference() == "A1":
            continue
        for p in f.Pads():
            if p.GetAttribute() not in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                continue
            xm, ym = pcbnew.ToMM(p.GetX()) - ox, oy - pcbnew.ToMM(p.GetY())
            if x0 <= xm <= x1 and y0 <= ym <= y1:
                achados.append(f"{f.GetReference()}.{p.GetNumber()} {p.GetNetname() or '-'} {xm:.1f} {ym:.1f}")
            for fx, fy in FUROS if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ():      # os furos M3 do shield (NPTH) não têm solda
                centro, forma = pcbnew.VECTOR2I(pcbnew.FromMM(ox + fx), pcbnew.FromMM(oy - fy)), p.GetEffectiveShape(pcbnew.B_Cu)
                if forma.Collide(centro, pcbnew.FromMM(CABECA)):
                    borda = next(k / 100 for k in range(int(CABECA * 100) + 1) if forma.Collide(centro, pcbnew.FromMM(k / 100) + 1))
                    achados.append(f"{f.GetReference()}.{p.GetNumber()} {p.GetNetname() or '-'} {xm:.1f} {ym:.1f} furo do Mega a {borda:.2f} mm")
    return achados


if __name__ == "__main__":
    ruim = 0
    for path in sys.argv[1:]:
        for a in pads_no_usb(path):
            print(a)
            ruim += 1
    sys.exit(1 if ruim else 0)
