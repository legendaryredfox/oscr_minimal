#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reprova trilha que passa entre os dedos da borda (J1) ou por baixo deles: ali o cobre fica sem máscara e os contatos do slot raspam nele ao
encaixar, o que pode unir dois sinais. O DRC não vê isso, porque a distância entre os cobres está certa.
Uso (python do sistema, com pcbnew): /usr/bin/python3 tools/adaptadores/trilhas_dedos.py <placa.kicad_pcb>"""
import sys

import pcbnew

FOLGA = 0.3           # mm abaixo do topo do dedo: a trilha que desce para o próprio dedo entra por ali


def ruins(arq):
    b = pcbnew.LoadBoard(arq)
    j = b.FindFootprintByReference("J1")
    y0, pads = j.GetPosition().y, list(j.Pads())
    topo = max(y0 - p.GetPosition().y + p.GetSize().y // 2 for p in pads) - pcbnew.FromMM(FOLGA)
    out = set()
    for t in b.GetTracks():
        a, c = t.GetStart(), t.GetEnd()
        n = max(1, int(pcbnew.ToMM(t.GetLength()) / 0.1))
        for i in range(n + 1):
            p = pcbnew.VECTOR2I(int(a.x + (c.x - a.x) * i / n), int(a.y + (c.y - a.y) * i / n))
            if y0 - p.y < topo and not any(d.IsOnLayer(t.GetLayer()) and d.HitTest(p) for d in pads):
                out.add((t.GetNetname(), b.GetLayerName(t.GetLayer())))
                break
    return sorted(out)


if __name__ == "__main__":
    r = ruins(sys.argv[1])
    for rede, camada in r:
        print(f"ERRO trilha de {rede} entre os dedos da borda ({camada})")
    print("trilhas na zona dos dedos:", len(r))
    sys.exit(1 if r else 0)
