#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""D296: muda de lugar os textos de silk que o DRC aponta (silk_overlap, silk_over_copper, silk_edge_clearance) depois que as peças
foram mexidas (encolher.py, desacoplamento.py). Para cada texto apontado procura, em volta da posição atual (até 8 mm, passo 0,25 mm,
na mesma face, com rotação 0 ou 90 graus), o ponto mais perto em que a caixa do texto não encosta em outro silk, em pad nem na borda.
Roda o DRC de novo no fim e conta o que sobrou.
Uso: /usr/bin/python3 tools/boards/silk_refs.py <placa> <versão>"""
import json, math, subprocess, sys, tempfile
from pathlib import Path
import pcbnew

TIPOS = {"silk_overlap", "silk_over_copper", "silk_edge_clearance"}
FOLGA = 0.15        # mm entre a caixa do texto e qualquer obstáculo
BORDA = 0.5         # mm entre a caixa do texto e a borda da placa
ALCANCE, PASSO = 8.0, 0.25
mm, tomm = pcbnew.FromMM, pcbnew.ToMM


def drc(pcb):
    js = Path(tempfile.mkdtemp()) / "d.json"
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(js), str(pcb)], capture_output=True)
    return [v for v in json.loads(js.read_text())["violations"] if v["type"] in TIPOS]


def caixa(bb, m=0.0):
    return (tomm(bb.GetLeft()) - m, tomm(bb.GetTop()) - m, tomm(bb.GetRight()) + m, tomm(bb.GetBottom()) + m)


def toca(a, c):
    return not (a[2] <= c[0] or c[2] <= a[0] or a[3] <= c[1] or c[3] <= a[1])


def textos_da_placa(b):
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT":
            yield d
    for fp in b.GetFootprints():
        yield fp.Reference()
        yield fp.Value()
        for g in fp.GraphicalItems():
            if g.GetClass() == "PCB_TEXT":
                yield g


def obstaculos(b, camada, fora):
    obs = []
    for d in b.GetDrawings():
        if d.GetLayer() == camada and d.m_Uuid.AsString() not in fora:
            obs.append(caixa(d.GetBoundingBox(), FOLGA))
    for fp in b.GetFootprints():
        for g in list(fp.GraphicalItems()) + [fp.Reference(), fp.Value()]:
            if g.GetLayer() == camada and g.m_Uuid.AsString() not in fora and (g.GetClass() != "PCB_FIELD" or g.IsVisible()):
                obs.append(caixa(g.GetBoundingBox(), FOLGA))
        for p in fp.Pads():
            if p.IsOnLayer(pcbnew.F_Cu if camada == pcbnew.F_SilkS else pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                obs.append(caixa(p.GetBoundingBox(), FOLGA + 0.05))
    return obs


def mais_ok(t):
    """O "+" dos polarizados tem que ficar a até 3,5 mm do pad positivo e pelo menos 1 mm mais perto dele que do outro."""
    fp = t.GetParentFootprint()
    if t.GetText() != "+" or fp is None:
        return True
    pads = {p.GetNumber(): p for p in fp.Pads()}
    if "1" not in pads or "2" not in pads:
        return True
    mais, menos = ("2", "1") if fp.GetReference().startswith("D") else ("1", "2")     # LED e diodo: pad 1 é o catodo, o "+" vai no anodo (pad 2)
    d1 = tomm((t.GetPosition() - pads[mais].GetPosition()).EuclideanNorm())
    d2 = tomm((t.GetPosition() - pads[menos].GetPosition()).EuclideanNorm())
    return d1 <= 3.5 and d1 + 1.0 <= d2


def move_bloco(b, bl, borda, fora):
    """Bloco de linhas soltas: translada inteiro para o ponto livre mais perto (placa toda, passo 0,5 mm); se não couber, tenta a outra face, espelhado."""
    proprios = {t.m_Uuid.AsString() for t in bl}
    org = [(t.GetX(), t.GetY()) for t in bl]
    camada0 = bl[0].GetLayer()
    for camada in (camada0, pcbnew.B_SilkS if camada0 == pcbnew.F_SilkS else pcbnew.F_SilkS):
        for t in bl:
            t.SetLayer(camada); t.SetMirrored(camada == pcbnew.B_SilkS)
        obs = obstaculos(b, camada, fora | proprios)
        melhor = None
        larg, alt = borda[2] - borda[0], borda[3] - borda[1]
        for i in range(-int(larg / 0.5), int(larg / 0.5) + 1):
            for j in range(-int(alt / 0.5), int(alt / 0.5) + 1):
                d = math.hypot(i, j) * 0.5
                if melhor and d >= melhor[0]:
                    continue
                ok = True
                for t, (x, y) in zip(bl, org):
                    t.SetPosition(pcbnew.VECTOR2I(x + mm(i * 0.5), y + mm(j * 0.5)))
                    k = caixa(t.GetBoundingBox())
                    if not (borda[0] <= k[0] and k[2] <= borda[2] and borda[1] <= k[1] and k[3] <= borda[3]) or any(toca(k, o) for o in obs):
                        ok = False
                        break
                if ok:
                    melhor = (d, i, j)
        if melhor:
            for t, (x, y) in zip(bl, org):
                t.SetPosition(pcbnew.VECTOR2I(x + mm(melhor[1] * 0.5), y + mm(melhor[2] * 0.5)))
            print(f"  bloco {bl[0].GetText()[:30]!r} ({len(bl)} linhas): {melhor[0]:.1f} mm, {b.GetLayerName(camada)}")
            return
    for t, (x, y) in zip(bl, org):
        t.SetLayer(camada0); t.SetMirrored(camada0 == pcbnew.B_SilkS); t.SetPosition(pcbnew.VECTOR2I(x, y))
    print(f"  bloco {bl[0].GetText()[:30]!r}: sem lugar livre, ficou onde estava")


def main():
    placa, versao = sys.argv[1], sys.argv[2]
    pcb = Path(f"boards/{placa}/hardware-{versao}/dumper.kicad_pcb")
    b = pcbnew.LoadBoard(str(pcb))
    borda = caixa(b.GetBoardEdgesBoundingBox(), -BORDA)
    por_uuid = {t.m_Uuid.AsString(): t for t in textos_da_placa(b)}
    alvo = []
    for v in drc(pcb):
        for i in v["items"]:
            t = por_uuid.get(i["uuid"])
            if t is not None and t not in alvo and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                alvo.append(t)
                break       # um texto por violação: o outro item fica onde está
    blocos = []
    for t in alvo:      # textos soltos da placa (créditos, avisos) andam junto com as outras linhas do mesmo bloco
        if any(t in bl for bl in blocos):
            continue
        bl = [t]
        if t.GetClass() == "PCB_TEXT" and t.GetParentFootprint() is None:
            soltos = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == t.GetLayer() and abs(d.GetX() - t.GetX()) < mm(0.01)]
            mudou = True
            while mudou:
                mudou = False
                for d in soltos:
                    if d not in bl and any(abs(tomm(d.GetY() - e.GetY())) <= 3.5 for e in bl):
                        bl.append(d); mudou = True
        blocos.append(bl)
    for t in textos_da_placa(b):
        if not mais_ok(t) and not any(t in bl for bl in blocos):
            blocos.append([t])
    fora = {t.m_Uuid.AsString() for bl in blocos for t in bl}
    for bl in blocos:
        if len(bl) > 1 or (bl[0].GetClass() == "PCB_TEXT" and bl[0].GetParentFootprint() is None):
            move_bloco(b, bl, borda, fora)
            for t in bl:
                fora.discard(t.m_Uuid.AsString())
    for t in [bl[0] for bl in blocos if len(bl) == 1 and not (bl[0].GetClass() == "PCB_TEXT" and bl[0].GetParentFootprint() is None)]:
        fora.discard(t.m_Uuid.AsString())
        obs = obstaculos(b, t.GetLayer(), fora | {t.m_Uuid.AsString()})
        x0, y0, ang0 = t.GetX(), t.GetY(), t.GetTextAngleDegrees()
        melhor = None
        n = int(ALCANCE / PASSO)
        for ang in (ang0, (ang0 + 90) % 180):
            t.SetTextAngleDegrees(ang)
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    d = math.hypot(i, j) * PASSO + (0 if ang == ang0 else 1.0)
                    if d > ALCANCE + 1 or (melhor and d >= melhor[0]):
                        continue
                    t.SetPosition(pcbnew.VECTOR2I(x0 + mm(i * PASSO), y0 + mm(j * PASSO)))
                    k = caixa(t.GetBoundingBox())
                    if not (borda[0] <= k[0] and k[2] <= borda[2] and borda[1] <= k[1] and k[3] <= borda[3]):
                        continue
                    if any(toca(k, o) for o in obs) or not mais_ok(t):
                        continue
                    melhor = (d, t.GetX(), t.GetY(), ang)
        nome = t.GetText()[:30] if t.GetClass() != "PCB_FIELD" else f"{t.GetParentFootprint().GetReference()} {t.GetName()}"
        if melhor:
            t.SetTextAngleDegrees(melhor[3])
            t.SetPosition(pcbnew.VECTOR2I(melhor[1], melhor[2]))
            print(f"  {nome!r}: {melhor[0]:.2f} mm")
        else:
            t.SetTextAngleDegrees(ang0)
            t.SetPosition(pcbnew.VECTOR2I(x0, y0))
            print(f"  {nome!r}: sem lugar livre até {ALCANCE} mm, ficou onde estava")
    pcbnew.SaveBoard(str(pcb), b)
    resto = drc(pcb)
    print(f"{placa} {versao}: {len(alvo)} textos mexidos; sobram {len(resto)} avisos de silk")
    for v in resto:
        print("   ", v["type"], " | ".join(i["description"][:60] for i in v["items"]))


if __name__ == "__main__":
    main()
