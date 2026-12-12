#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""D296: tira a faixa vazia de baixo das placas. O fusível (F1) e o bloco do seletor de tensão ficavam sozinhos numa faixa abaixo do Mega e
dos slots; este script procura lugar livre para eles dentro da placa, muda os textos que ficariam de fora, sobe a borda de baixo e os furos
de canto de baixo, e apaga trilhas e zonas (depois: tools/boards/desacoplamento.sh <placa> <versão>, que roteia de novo).

Cada grupo de GRUPOS muda inteiro, sem girar (o F1 pode girar 90 graus), para o lugar livre que deixa as ligações mais curtas: nada encosta
em courtyard, pad, borda ou texto; os pads de furo passante ficam fora do USB-B e do jack de energia do Mega (D238, D292); peças altas
(fusível, TO-220, eletrolítico) ficam a 5,5 mm do contorno dos slots (carcaça do cartucho). O resto não muda de lugar, exceto o que estiver
em DESLOCA. A borda de baixo passa a 1 mm abaixo da peça ou texto mais baixo (no mínimo a 3 mm do furo de canto).
Uso: /usr/bin/python3 tools/boards/encolher.py <placa> <versão> [--teste]   (--teste: só mostra, não grava)"""
import math
import re
import sys
from pathlib import Path

import numpy as np
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import check_usb_mega as usb  # noqa: E402

PASSO = 0.25                                   # grade da procura, mm
JACK = (-1.9, 13.7, 3.3, 12.2)                 # jack de energia do Mega, coordenadas do Mega como USB_B (aproximado; D292)
ALTAS = ("Fuseholder", "TO-220", "CP_Radial")  # peças que passam da altura da carcaça do cartucho
SEL = ["J1", "Q*", "R*", "U*", "C*"]           # peças do seletor (só as que estiverem abaixo do limite entram no grupo)
# placa, versão -> grupos (listas de referências; "*" casa qualquer número), DESLOCA {ref: (dx, dy)} antes da procura
CFG = {
    ("snes", "v1.0"): dict(grupos=[["F1"]]),
    ("megadrive", "v1.0"): dict(grupos=[["F1"]]),
    ("n64", "v1.0"): dict(grupos=[["F1"]]),
    ("gb_gba", "v1.0"): dict(grupos=[["F1"]]),
    ("famicom_nes", "v1.1"): dict(grupos=[["F1"]]),
    ("16_and_8_bits", "v1.0"): dict(grupos=[["F1"]]),
    ("nes", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("famicom", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("megadrive", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("megadrive_sms", "v1.0"): dict(grupos=[["F1"]]),
    ("megadrive_sms", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("16_bits", "v1.3"): dict(grupos=[["F1"], SEL]),
    ("8_bits", "v1.0"): dict(grupos=[["F1"]]),
    ("8_bits", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("16_and_8_bits", "v1.1"): dict(grupos=[["F1"], SEL]),
    ("completa", "v1.0"): dict(grupos=[["F1"]]),
    ("completa", "v1.1"): dict(grupos=[["F1"], SEL]),
}
mm, tomm = pcbnew.FromMM, pcbnew.ToMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def caixa(bb, folga=0.0):
    return (tomm(bb.GetLeft()) - folga, tomm(bb.GetTop()) - folga, tomm(bb.GetRight()) + folga, tomm(bb.GetBottom()) + folga)


def casa(ref, padroes):
    return any(re.fullmatch(p.replace("*", r"\d+"), ref) for p in padroes)


def alta(f):
    return any(a in str(f.GetFPID().GetLibItemName()) for a in ALTAS)


def corpo(f, folga=0.1):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    return caixa(c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False), folga)


def textos(b, camada):
    return [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.IsOnLayer(camada)]


class Mapa:
    """Grade de ocupação da placa (True = ocupado), com somas acumuladas para testar um retângulo de uma vez."""

    def __init__(self, borda):
        self.x0, self.y0 = borda[0], borda[1]
        self.nx, self.ny = int((borda[2] - borda[0]) / PASSO) + 1, int((borda[3] - borda[1]) / PASSO) + 1
        self.g = np.zeros((self.ny, self.nx), bool)

    def marca(self, c):
        i0, j0 = max(0, int((c[0] - self.x0) / PASSO)), max(0, int((c[1] - self.y0) / PASSO))
        i1, j1 = min(self.nx, math.ceil((c[2] - self.x0) / PASSO) + 1), min(self.ny, math.ceil((c[3] - self.y0) / PASSO) + 1)
        if i0 < i1 and j0 < j1:
            self.g[j0:j1, i0:i1] = True

    def livre(self):
        s = np.zeros((self.ny + 1, self.nx + 1), np.int32)
        s[1:, 1:] = self.g.cumsum(0).cumsum(1)
        return s

    def vazio(self, s, c):
        i0, j0 = int((c[0] - self.x0) / PASSO), int((c[1] - self.y0) / PASSO)
        i1, j1 = math.ceil((c[2] - self.x0) / PASSO) + 1, math.ceil((c[3] - self.y0) / PASSO) + 1
        if i0 < 0 or j0 < 0 or i1 > self.nx or j1 > self.ny:
            return False
        return s[j1, i1] - s[j0, i1] - s[j1, i0] + s[j0, i0] == 0


def main():
    placa, ver = sys.argv[1:3]
    teste = "--teste" in sys.argv
    cfg = CFG[placa, ver]
    arq = ROOT / f"boards/{placa}/hardware-{ver}/dumper.kicad_pcb"
    b = pcbnew.LoadBoard(str(arq))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for r, (dx, dy) in cfg.get("desloca", {}).items():
        fps[r].Move(V(dx, dy))
    borda = caixa(b.GetBoardEdgesBoundingBox())
    a1 = fps["A1"]
    ox, oy = tomm(a1.GetX()), tomm(a1.GetY())
    proibido = [(ox + x0 - 1.2, oy - y1 - 1.2, ox + x1 + 1.2, oy - y0 + 1.2) for x0, x1, y0, y1 in (usb.USB_B, JACK)]
    slots = [corpo(f, 5.5) for f in fps.values() if str(f.GetFPID().GetLibItemName()).endswith("_Slot") and f.GetReference() != "GBA1"]
    furos = {r: f for r, f in fps.items() if r.startswith("MH")}

    # quem muda: os grupos, só com as peças cujo topo fica abaixo do que não muda
    fixos = [f for r, f in fps.items() if r not in furos]
    rotulos = [caixa(t.GetBoundingBox())[3] for t in textos(b, pcbnew.F_SilkS) if "ETIQUETA" in t.GetText()]   # lado da etiqueta: fica junto do slot
    grupos = []
    for padroes in cfg["grupos"]:
        g = [f for f in fixos if casa(f.GetReference(), padroes)]
        grupos.append(g)
    while True:
        movem = {f.GetReference() for g in grupos for f in g}
        limite = max([corpo(f, 0)[3] for f in fixos if f.GetReference() not in movem] + rotulos)
        novos = [[f for f in g if corpo(f, 0)[1] > limite + 1.0 or f.GetReference() == "F1"] for g in grupos]
        if novos == grupos:
            break
        grupos = novos
    grupos = [g for g in grupos if g]
    print(f"{placa} {ver}: borda de baixo {borda[3]:.1f}, limite {limite:.1f}")
    for g in grupos:
        print("  grupo:", " ".join(f.GetReference() for f in g))

    movem = {f.GetReference() for g in grupos for f in g}
    area = (borda[0] + 0.6, borda[1] + 0.6, borda[2] - 0.6, limite)

    def mapa_base(camada, pular):
        m = Mapa(borda)
        for r, f in fps.items():
            if r in pular or r in furos and tomm(f.GetY()) > limite:
                continue
            if camada == pcbnew.F_SilkS:
                if r != "A1":
                    m.marca(corpo(f, 0.25))
                for t in list(f.GetFields()) + list(f.GraphicalItems()):
                    if t.GetClass() in ("PCB_FIELD", "PCB_TEXT") and t.IsOnLayer(pcbnew.F_SilkS) and t.IsVisible():
                        m.marca(caixa(t.GetBoundingBox(), 0.2))
            else:
                for d in f.GraphicalItems():
                    if d.IsOnLayer(pcbnew.B_SilkS):
                        m.marca(caixa(d.GetBoundingBox(), 0.2))
            for p in f.Pads():
                m.marca(caixa(p.GetBoundingBox(), 0.4))
        for t in textos(b, camada):
            if not any(t in bl for bl in blocos):
                m.marca(caixa(t.GetBoundingBox(), 0.2))
        return m

    def custo(g, dx, dy):
        """Soma das distâncias de cada pad do grupo (menos GND) ao pad mais perto da mesma rede fora do grupo."""
        tot = 0.0
        for f in g:
            for p in f.Pads():
                n = p.GetNetname()
                if not n or n.endswith("GND") or n.startswith("unconnected"):
                    continue
                alvo = redes.get(n)
                if alvo:
                    px, py = tomm(p.GetX()) + dx, tomm(p.GetY()) + dy
                    tot += min(math.dist((px, py), a) for a in alvo)
        return tot

    redes = {}
    for r, f in fps.items():
        if r in movem:
            continue
        for p in f.Pads():
            redes.setdefault(p.GetNetname(), []).append((tomm(p.GetX()), tomm(p.GetY())))

    def procura(g, mapa, ancora=None):
        livre = mapa.livre()
        melhor = None
        rots = (0, 90) if [f.GetReference() for f in g] == ["F1"] else (0,)
        for rot in rots:
            for f in g:
                f.SetOrientationDegrees(f.GetOrientationDegrees() + rot)
                f.BuildCourtyardCaches()
            cx = [corpo(f, 0.1) for f in g]
            px = [caixa(p.GetBoundingBox(), 0.3) for f in g for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
            altos = [corpo(f, 0) for f in g if alta(f)]
            bx = (min(c[0] for c in cx), min(c[1] for c in cx), max(c[2] for c in cx), max(c[3] for c in cx))
            for i in range(int((area[0] - bx[0]) / PASSO), int((area[2] - bx[2]) / PASSO) + 1):
                dx = i * PASSO
                for j in range(int((area[1] - bx[1]) / PASSO), int((area[3] - bx[3]) / PASSO) + 1):
                    dy = j * PASSO
                    if not all(mapa.vazio(livre, (c[0] + dx, c[1] + dy, c[2] + dx, c[3] + dy)) for c in cx):
                        continue
                    if any(_toca((c[0] + dx, c[1] + dy, c[2] + dx, c[3] + dy), z) for c in px for z in proibido):
                        continue
                    if any(_toca((c[0] + dx, c[1] + dy, c[2] + dx, c[3] + dy), s) for c in altos for s in slots):
                        continue
                    nota = custo(g, dx, dy)
                    if ancora:
                        nota += 0.2 * math.dist(ancora, ((bx[0] + bx[2]) / 2 + dx, (bx[1] + bx[3]) / 2 + dy))
                    if melhor is None or nota < melhor[0]:
                        melhor = (nota, dx, dy, rot)
            for f in g:
                f.SetOrientationDegrees(f.GetOrientationDegrees() - rot)
                f.BuildCourtyardCaches()
        if melhor is None:
            return False
        nota, dx, dy, rot = melhor
        for f in g:
            f.SetOrientationDegrees(f.GetOrientationDegrees() + rot)
            f.Move(V(dx, dy))
            f.BuildCourtyardCaches()
            mapa.marca(corpo(f, 0.25))
            for p in f.Pads():
                mapa.marca(caixa(p.GetBoundingBox(), 0.4))
                redes.setdefault(p.GetNetname(), []).append((tomm(p.GetX()), tomm(p.GetY())))
            for t in list(f.GetFields()) + list(f.GraphicalItems()):
                if t.GetClass() in ("PCB_FIELD", "PCB_TEXT") and t.IsOnLayer(pcbnew.F_SilkS) and t.IsVisible():
                    mapa.marca(caixa(t.GetBoundingBox(), 0.2))
        print(f"  {' '.join(f.GetReference() for f in g)}: ({dx:+.2f}; {dy:+.2f}) mm, giro {rot}, ligações {nota:.0f} mm")
        return True

    # textos que ficariam abaixo do limite, em blocos (linhas vizinhas de mesmo x andam juntas)
    blocos = []
    for camada in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for t in sorted(textos(b, camada), key=lambda t: t.GetY()):
            if caixa(t.GetBoundingBox())[3] <= limite:
                continue
            bl = next((bl for bl in blocos if bl[-1].GetLayer() == camada and abs(bl[-1].GetX() - t.GetX()) < mm(0.5)
                       and abs(bl[-1].GetY() - t.GetY()) < mm(3.5)), None)
            if bl:
                bl.append(t)
            else:
                blocos.append([t])
    mapa = mapa_base(pcbnew.F_SilkS, movem)
    for g in sorted(grupos, key=lambda g: -sum((corpo(f)[2] - corpo(f)[0]) * (corpo(f)[3] - corpo(f)[1]) for f in g)):
        if not procura(g, mapa):
            print(f"  {' '.join(f.GetReference() for f in g)} não cabe junto: uma peça por vez")
            feitos = []
            for f in sorted(g, key=lambda f: -(corpo(f)[2] - corpo(f)[0]) * (corpo(f)[3] - corpo(f)[1])):
                ancora = (sum(tomm(o.GetX()) for o in feitos) / len(feitos), sum(tomm(o.GetY()) for o in feitos) / len(feitos)) if feitos else None
                feitos.append(f)
                if not procura([f], mapa, ancora):
                    raise SystemExit(f"  sem lugar para {f.GetReference()}")

    def poe(bl, m, alvo):
        c = [caixa(t.GetBoundingBox(), 0.2) for t in bl]
        bx = (min(q[0] for q in c), min(q[1] for q in c), max(q[2] for q in c), max(q[3] for q in c))
        livre = m.livre()
        melhor = None
        for i in range(int((area[0] - bx[0]) / PASSO), int((area[2] - bx[2]) / PASSO) + 1):
            for j in range(int((area[1] - bx[1]) / PASSO), int((area[3] - bx[3]) / PASSO) + 1):
                dx, dy = i * PASSO, j * PASSO
                d = math.dist(alvo, ((bx[0] + bx[2]) / 2 + dx, (bx[1] + bx[3]) / 2 + dy))
                if (melhor is None or d < melhor[0]) and all(m.vazio(livre, (q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy)) for q in c):
                    melhor = (d, dx, dy)
        if melhor is None:
            return False
        for t in bl:
            t.Move(V(melhor[1], melhor[2]))
            m.marca(caixa(t.GetBoundingBox(), 0.2))
        return True

    mapas = {pcbnew.F_SilkS: mapa, pcbnew.B_SilkS: mapa_base(pcbnew.B_SilkS, ())}
    f1 = fps["F1"]
    for bl in blocos:
        bb = [caixa(t.GetBoundingBox()) for t in bl]
        alvo = ((min(q[0] for q in bb) + max(q[2] for q in bb)) / 2, (min(q[1] for q in bb) + max(q[3] for q in bb)) / 2)
        if bl[0].GetText().startswith("FUSIVEL"):
            alvo = (tomm(f1.GetX()) + 11.3, tomm(f1.GetY()) - 4.5) if f1.GetOrientationDegrees() % 180 == 0 else \
                   (tomm(f1.GetX()) - 4.5, tomm(f1.GetY()) - 11.3)
        camada = bl[0].GetLayer()
        if not poe(bl, mapas[camada], alvo):
            if camada == pcbnew.B_SilkS:
                raise SystemExit(f"  sem lugar para o texto {bl[0].GetText()!r}")
            for t in bl:
                t.SetLayer(pcbnew.B_SilkS)
                t.SetMirrored(True)
            if not poe(bl, mapas[pcbnew.B_SilkS], alvo):
                raise SystemExit(f"  sem lugar para o texto {bl[0].GetText()!r}, nem na face de baixo")
        for t in bl:
            print(f"  texto {t.GetText()[:30]!r}: ({tomm(t.GetX()):.1f}; {tomm(t.GetY()):.1f}) {t.GetLayerName()}")

    # borda de baixo e furos de canto (desce de 0,5 em 0,5 mm até o furo não encostar em nada)
    fundo = max([corpo(f, 0)[3] for r, f in fps.items() if r not in furos] +
                [caixa(t.GetBoundingBox())[3] for c in (pcbnew.F_SilkS, pcbnew.B_SilkS) for t in textos(b, c)])
    bordas = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    if any(d.GetShape() not in (pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_RECT) for d in bordas):
        raise SystemExit("  contorno com arco ou curva: só sei mexer em segmentos e retângulos")
    velha = max(tomm(p.y) for d in bordas for p in (d.GetStart(), d.GetEnd()))
    baixo = [f for f in furos.values() if tomm(f.GetY()) > (borda[1] + borda[3]) / 2]
    recuo = velha - tomm(baixo[0].GetY()) if baixo else 3.0
    nova = math.ceil((fundo + 1.0) * 2) / 2
    apagados = []
    furos_mega = [(tomm(p.GetX()), tomm(p.GetY())) for p in fps["A1"].Pads() if tomm(p.GetDrillSize().x) >= 2.5]
    while True:
        bate = []
        for f in list(baixo):
            perto = min((math.dist((tomm(f.GetX()), nova - recuo), m) for m in furos_mega), default=99)
            if perto < PERTO_MEGA:      # o furo do Mega já faz o papel do furo de canto: dois furos quase juntos não cabem espaçador ou pé
                print(f"  {f.GetReference()} apagado: ficaria a {perto:.1f} mm de um furo do Mega")
                b.Remove(f); baixo.remove(f); del furos[f.GetReference()], fps[f.GetReference()]; apagados.append(f)      # guarda a referência: o SWIG solta o objeto
                continue
            f.SetPosition(V(tomm(f.GetX()), nova - recuo))
            f.BuildCourtyardCaches()
            c = corpo(f, 0.2)
            bate += [r for r, o in fps.items() if o is not f and r not in furos and r != "A1" and _toca(c, corpo(o, 0))]
            bate += [t.GetText()[:20] for t in textos(b, pcbnew.F_SilkS) + textos(b, pcbnew.B_SilkS) if _toca(c, caixa(t.GetBoundingBox()))]
        if not bate:
            break
        if nova > velha:
            raise SystemExit(f"  furo de canto encosta em {' '.join(bate)}")
        nova += 0.5
    for d in bordas:
        for get, put in ((d.GetStart, d.SetStart), (d.GetEnd, d.SetEnd)):
            p = get()
            if abs(tomm(p.y) - velha) < 0.01:
                put(pcbnew.VECTOR2I(p.x, mm(nova)))
    for t in list(b.GetTracks()):
        b.RemoveNative(t)
    for z in list(b.Zones()):
        b.RemoveNative(z)
    larg, alt = borda[2] - borda[0], nova - borda[1]
    print(f"  placa: {larg:.1f} x {velha - borda[1] - 0.05:.1f} mm -> {larg:.1f} x {alt + 0.05:.1f} mm (furos de baixo a {recuo:.1f} mm da borda)")
    if not teste:
        pcbnew.SaveBoard(str(arq), b)


PERTO_MEGA = 9.0      # mm entre centros: abaixo disso, o furo de canto e o do Mega disputam o mesmo espaçador M3 ou pé de borracha


def _toca(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


if __name__ == "__main__":
    main()
