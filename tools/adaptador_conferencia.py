#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Conferência pino a pino dos adaptadores da comunidade contra o plano (F-21, item 5; D288).

Para cada pacote de pedido de adaptadores/fontes.json, dos originais e das v1.1 daqui ("proprios"), o zip que vai para o
fabricante, só gerbers e furação:
1. monta as ligações a partir do cobre de cima e de baixo (trilhas, pads, regiões e planos, com o gerbonara e o
   shapely); cada furo liga as ilhas de cobre das duas faces que ele atravessa (furo metalizado);
2. acha os dedos de borda do slot (pitch de 2,5 mm no SNES e no NES, 2,54 mm no Mega Drive), a fileira mais perto da
   borda da placa, e numera os dedos pelo molde do slot SNES: 4 dedos, recorte de 2, 23 dedos, recorte de 2, 4 dedos;
   uma face é 1 a 31 e a outra 32 a 62, com o pino n em frente ao n + 31;
3. agrupa os outros pads (o conector do cartucho) em fileiras e tenta as numerações usuais (fileira após fileira,
   zigue-zague, números numa fileira e letras na outra, A/B), nos dois sentidos, e as 4 orientações do slot (qual face
   é 1–31 e para que lado cresce); fica com a combinação que mais bate com a tabela do plano
   (docs/planos/adaptadores.md, âncora #adaptador-<chave>, colunas "Pino do slot SNES" e a última, a do conector);
4. lista as linhas da tabela que não batem, os pinos do slot ligados no PCB que a tabela não usa e os pinos do conector
   que caem no GND (slot 5 e 36) e no VCC (slot 27 e 58).

Uma numeração errada não acerta quase nada; a certa acerta tudo menos as divergências de verdade. O que não for
regular aparece com poucos acertos e fica para conferir à mão.

Depois aplica as regras da seção 5 de docs/planos/adaptadores-v1.1.md (função `regras`) e aprova ou reprova cada pacote.
Num cartucho de 3,3 V a linha do VCC também vale quando ele está na rede do regulador da v1.1, sem tocar nenhum dedo.
Os v1.0 que se sabe que reprovam estão em CONHECIDAS, com as falhas exatas e o que fazer. Sai com 1 se aparecer uma
falha que não está lá ou se uma que está lá sumir, e com 2 se faltar o gerbonara ou o shapely.

Precisa de `gerbonara` e `shapely` (pip install gerbonara shapely; fora do requirements do host, como o pcbnew do
gen_readme_versoes.py). Leva de segundos a um minuto por placa; guarda as ligações em ~/.cache/oscr_minimal/conferencia.

Uso: python3 tools/adaptador_conferencia.py [chave ...] [--json SAIDA.json]
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import pickle
import re
import sys
import tempfile
import warnings
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao  # noqa: E402

FONTES = ROOT / "adaptadores/fontes.json"
CACHE = Path.home() / ".cache/oscr_minimal/conferencia"
VERSAO_CACHE = b"2"                           # muda quando a extração muda
ANCORA = {"intellivision": "intv"}            # chave da pasta -> âncora do plano, quando diferem
# fora do alcance da conferência automática (só o slot SNES e numerações regulares): conferidos à mão ou por fazer; chave, ou chave/versão
A_MAO = {"supercan": "slot NES de 72 pinos, conferido à mão na D276",
         "loopy/v1.0": "entra nos headers do OSCR HW5, não num slot; para as placas daqui há a v1.1 (D274, D304)",
         "cps3": "slot Mega Drive: tools/check_adaptador_cps3.py --gerbers (D304)",
         "gg": "slots Mega Drive e Master System: tools/check_adaptador_sega.py --gerbers (D302)",
         "sms": "slot Mega Drive: tools/check_adaptador_sega.py --gerbers (D302)"}
# cartucho de 3,3 V: o VCC do conector não pode estar na rede de 5 V do slot (pinos 27 e 58)
TRES_V3 = {"ngp", "supervision", "pokemini", "vsmile", "ws", "jammerpro", "leapster"}
# pino 57 do slot (CLK1 do Si5351): o que pode estar ligado a ele, por adaptador; nos outros, nada
PINO57_OK = {"msx": {"42"},        # CLOCK do MSX, que o firmware gera ali (D230)
             "a7800": {"32"},      # CLK de 2 MHz que o núcleo Atari7800.cpp liga no CLK1 (cartOn)
             "a8bit": {"S"},       # PHI2 do 6502, que a costura gera no CLK1 (D213)
             "c64": {"E"},         # PHI2 de 1 MHz que o núcleo Commodore64.cpp liga no CLK1 (cartOn)
             "vectrex": {"12"},    # /OE: o firmware para o CLK1 em nível baixo (D289)
             "trs80": {"6"}}       # E: o firmware para o CLK1 em nível alto (D289)
# v1.0 que reprovam e já têm solução: pacote (caminho a partir de adaptadores/) -> (falhas esperadas, o que fazer)
SO_3V3 = ({"vcc33"}, "v1.1 com regulador de 3,3 V (H1)")
CONHECIDAS = {
    "a7800/v1.0/pedido/7800.zip": ({"tabela:HALT"}, "pedir a v0.2, que liga o HALT"),
    "jaguar/v1.0/pedido/SNS2Jag.zip": ({"tabela:SER do 74HC595 (fork, D281)"}, "fio do SER ao dedo 4 (M1, README do v1.0)"),
    "ti99/v1.0/pedido/ti99.zip": ({"tabela:GRC", "pino57"}, "corte e fio do GRC ao dedo 48 (F4, README do v1.0)"),
    "jammerpro/v1.0/pedido/littlejammerpro.zip": ({"tabela:SCLK", "pino57", "vcc33"}, "v1.1 com regulador e SCLK no dedo 28 (H1)"),
    "leapster/v1.0/pedido/leap.zip": ({"tabela:EEP_SCL", "pino57", "vcc33"}, "v1.1 com regulador e SCL no dedo 2 (H1)"),
    "ws/v1.0/pedido/wonderswan_adapter_v2.zip": ({"tabela:CLK", "vcc33"}, "v1.1 com regulador e CLK direto no dedo 33 (H1)"),
    "ngp/v1.0/ngp_adapter.zip": SO_3V3,
    "supervision/v1.0/pedido/watara.zip": SO_3V3,
    "pokemini/v1.0/pedido/pokemini.zip": SO_3V3,
    "vsmile/v1.0/pedido/vsmile.zip": SO_3V3,
}
LETRAS = [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c not in "GIOQ"]   # letras de conector de borda (sem G, I, O, Q)
# posições k do molde do slot SNES (passo de 2,5 mm) -> pino da face 1–31
MOLDE_SNES = {k: k + 1 for k in range(0, 4)} | {k: k - 1 for k in range(6, 29)} | {k: k - 3 for k in range(31, 35)}


# ---------------------------------------------------------------- cobre -> ligações

def _arco(x1, y1, x2, y2, cx, cy, horario):
    r = math.hypot(x1 - cx, y1 - cy)
    a1, a2 = math.atan2(y1 - cy, x1 - cx), math.atan2(y2 - cy, x2 - cx)
    if horario:
        while a2 >= a1:
            a2 -= 2 * math.pi
    else:
        while a2 <= a1:
            a2 += 2 * math.pi
    n = max(4, int(abs(a2 - a1) / 0.2))
    return [(cx + r * math.cos(a1 + (a2 - a1) * i / n), cy + r * math.sin(a1 + (a2 - a1) * i / n)) for i in range(n + 1)]


def _geom(p):
    from gerbonara import graphic_primitives as gp
    from shapely import affinity
    from shapely.geometry import LineString, Point, Polygon, box
    if isinstance(p, gp.Circle):
        return Point(p.x, p.y).buffer(p.r, 16)
    if isinstance(p, gp.Rectangle):
        g = box(p.x - p.w / 2, p.y - p.h / 2, p.x + p.w / 2, p.y + p.h / 2)
        return affinity.rotate(g, p.rotation, origin=(p.x, p.y), use_radians=True) if p.rotation else g
    if isinstance(p, gp.Line):
        return LineString([(p.x1, p.y1), (p.x2, p.y2)]).buffer(max(p.width, 1e-3) / 2, 8)
    if isinstance(p, gp.Arc):
        return LineString(_arco(p.x1, p.y1, p.x2, p.y2, p.cx, p.cy, p.clockwise)).buffer(max(p.width, 1e-3) / 2, 8)
    if isinstance(p, gp.ArcPoly):
        pts, out = [], list(p.outline)
        for i, (x, y) in enumerate(out):
            pts.append((x, y))
            ac = p.arc_centers[i] if i < len(p.arc_centers) else None
            if ac and ac[1] is not None:
                horario, (cx, cy) = ac
                x2, y2 = out[(i + 1) % len(out)]
                pts += _arco(x, y, x2, y2, cx, cy, horario)[1:-1]
        if len(pts) < 3:
            return None
        g = Polygon(pts)
        return g if g.is_valid else g.buffer(0)
    return None


def _pad_tracado(o, b) -> bool:
    """O EAGLE 7 desenha pad SMD arredondado como um traço curto e grosso (Atari 2600: abertura de 1,5 mm, 3,5 mm de
    comprimento), não como flash. Trilha de sinal é bem mais fina; as fileiras regulares filtram o resto."""
    from gerbonara.utils import MM
    w = o.aperture.equivalent_width(MM) if hasattr(o.aperture, "equivalent_width") else 0
    comp = max(b[2] - b[0], b[3] - b[1])
    return w >= 1.2 and comp <= 10


def _camada(gf):
    """-> (ilhas de cobre, pads [(x, y, w, h)]); os objetos claros (polaridade negativa) cortam o que veio antes."""
    import gerbonara
    from gerbonara.utils import MM
    from shapely.ops import unary_union
    feito, escuros, pads = None, [], []
    for o in gf.objects:
        gs = [g for g in (_geom(p) for p in o.to_primitives(MM)) if g is not None and not g.is_empty]
        if not gs:
            continue
        g = unary_union(gs)
        if getattr(o, "polarity_dark", True):
            escuros.append(g)
            b = g.bounds
            if isinstance(o, gerbonara.graphic_objects.Flash):
                pads.append(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]))
            elif isinstance(o, gerbonara.graphic_objects.Line) and _pad_tracado(o, b):
                pads.append(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]))
        else:
            feito = unary_union(([feito] if feito is not None else []) + escuros).difference(g)
            escuros = []
    feito = unary_union(([feito] if feito is not None else []) + escuros)
    return (list(feito.geoms) if hasattr(feito, "geoms") else [feito]), pads


def ligacoes(pacote: Path) -> dict:
    """Lê o zip de gerbers e devolve {pads: [(face, x, y, w, h, rede)], furos: [(x, y, r)], contorno: (x0, y0, x1, y1)}."""
    h = hashlib.sha256(pacote.read_bytes() + VERSAO_CACHE).hexdigest()
    cache = CACHE / f"{h}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    import gerbonara
    from gerbonara import graphic_primitives as gp
    from gerbonara.utils import MM
    from shapely.geometry import Point
    from shapely.strtree import STRtree
    warnings.filterwarnings("ignore")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(pacote) as z:
            for info in z.infolist():
                nome = info.filename.rsplit("/", 1)[-1]
                if info.is_dir() or nome.startswith("._") or "__MACOSX" in info.filename:
                    continue
                dados = z.read(info)
                if nome.lower().endswith(".drl"):          # furo oblongo do KiCad (XaYaG85XbYb): o gerbonara só lê a forma fresada
                    dados = re.sub(rb"(?m)^(X\S+?Y\S+?)G85(X\S+)", rb"G00\1\nM15\nG01\2\nM16\nG05", dados)
                (Path(tmp) / nome).write_bytes(dados)
        st = gerbonara.LayerStack.open(tmp)
        furos = []
        for df in st.drill_layers:
            for o in df.objects:
                for p in o.to_primitives(MM):
                    if isinstance(p, gp.Circle):
                        furos.append((p.x, p.y, p.r))
                    elif isinstance(p, gp.Line):
                        furos.append(((p.x1 + p.x2) / 2, (p.y1 + p.y2) / 2, p.width / 2))
        faces = {"T": _camada(st["top copper"]), "B": _camada(st["bottom copper"])}
        bb = st.outline.bounding_box(MM) if st.outline else None
    ilhas = [(f, g) for f in "TB" for g in faces[f][0]]
    pai = list(range(len(ilhas)))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i
    arv, base = {}, 0
    for f in "TB":
        arv[f] = (STRtree(faces[f][0]), base)
        base += len(faces[f][0])

    def em(f, g):
        t, b = arv[f]
        return [b + int(i) for i in t.query(g, predicate="intersects")]
    for x, y, r in furos:
        g = Point(x, y).buffer(r * 0.9 + 0.05)
        toc = em("T", g) + em("B", g)
        for a in toc[1:]:
            pai[raiz(a)] = raiz(toc[0])
    pads = []
    for f in "TB":
        for x, y, w, hh in faces[f][1]:
            toc = em(f, Point(x, y).buffer(0.01))
            pads.append((f, x, y, w, hh, raiz(toc[0]) if toc else None))
    res = {"pads": pads, "furos": furos, "contorno": (bb[0][0], bb[0][1], bb[1][0], bb[1][1]) if bb else None}
    CACHE.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(pickle.dumps(res))
    return res


# ---------------------------------------------------------------- dedos do slot

def dedos(lig: dict, passo: float = 2.5) -> list[tuple[str, float, float, int, int]]:
    """Fileira de dedos de borda: pads retangulares iguais, passo `passo`, a mais perto da borda.
    -> [(face, x, y, k, rede)] com k a posição no molde (0..34)."""
    grupos = defaultdict(list)
    for f, x, y, w, h, rede in lig["pads"]:
        if abs(w - h) > 0.3 and h > w:                                     # dedo em pé (borda de baixo ou de cima)
            grupos[(f, round(y))].append((x, y, rede, w, h))
    cands = []
    for (f, _), ps in grupos.items():
        xs = sorted(p[0] for p in ps)
        if len(xs) < 10:
            continue
        passos = [(b - a) / passo for a, b in zip(xs, xs[1:])]
        rel = sorted({round((x - xs[0]) / passo) for x in xs})
        cabe = any(all(r + off in MOLDE_SNES for r in rel) for off in range(35))   # fileira contínua não é o slot
        if cabe and all(abs(p - round(p)) < 0.03 and round(p) >= 1 for p in passos):
            w = Counter(round(p[3], 1) for p in ps).most_common(1)[0][0]
            h = max(p[4] for p in ps)
            cands.append((f, w, h, [p[:3] for p in ps]))
    if not cands:
        return []
    c0 = lig["contorno"]

    def dist_borda(ps):
        y = sum(p[1] for p in ps) / len(ps)
        return min(abs(y - c0[1]), abs(y - c0[3])) if c0 else 0
    dmin = min(dist_borda(c[3]) for c in cands)
    out = []
    for f, w, h, ps in cands:
        if dist_borda(ps) > dmin + 1:
            continue
        # dedo de outro tamanho na mesma fileira (Lynx: o de GND é mais comprido) entra se cair na grade do passo
        ya, yb = min(p[1] for p in ps) - h / 2, max(p[1] for p in ps) + h / 2
        ja = {(round(p[0], 2), round(p[1], 2)) for p in ps}
        xa = min(p[0] for p in ps)
        for f2, x, y, w2, h2, rede in lig["pads"]:
            k = (x - xa) / passo
            if (f2 == f and h2 > w2 and ya <= y <= yb and abs(k - round(k)) < 0.03 and abs(w2 - w) < 0.5
                    and (round(x, 2), round(y, 2)) not in ja and all(abs(x - p[0]) > 1 for p in ps)):
                ps = ps + [(x, y, rede)]
        x0 = min(p[0] for p in ps)
        rel = sorted({round((p[0] - x0) / passo) for p in ps})
        for off in range(0, 35):
            if all((r + off) in MOLDE_SNES for r in rel):
                break
        else:
            off = None
        for x, y, rede in ps:
            k = round((x - x0) / passo) + off if off is not None else None
            out.append((f, x, y, k, rede))
    return out


def pinos_dos_dedos(ds, orient: tuple[str, int]) -> dict[int, int]:
    """orient = (face que é 1–31, sentido): sentido 1 = k cresce com o pino; -1 = espelhado (k -> 34 - k)."""
    face1, sent = orient
    out = {}
    for f, x, y, k, rede in ds:
        if k is None:
            continue
        kk = k if sent == 1 else 34 - k
        if kk not in MOLDE_SNES:
            continue
        pino = MOLDE_SNES[kk] + (0 if f == face1 else 31)
        out[pino] = rede
    return out


# ---------------------------------------------------------------- conector

VIA_MAX = 0.9                                # mm; pad com furo menor que isto é via, não pino de conector


def conector(lig: dict, ds) -> list[list[tuple]]:  # noqa: C901
    """Fileiras do conector: os pads que não são dedos nem vias, agrupados por face e linha. Pad com furo no centro e
    a mesma posição nas duas faces é um só (THT)."""
    dedo = {(f, round(x, 2), round(y, 2)) for f, x, y, k, r in ds}
    redes_dedos = {r for *_, r in ds if r is not None}
    furos = lig["furos"]
    chaves = {}
    for f, x, y, w, h, rede in lig["pads"]:
        if (f, round(x, 2), round(y, 2)) in dedo:
            continue
        tht = any(abs(x - fx) < 0.15 and abs(y - fy) < 0.15 for fx, fy, fr in furos)
        chaves.setdefault(("TH" if tht else f, round(x, 2), round(y, 2)), []).append((f, w, h, rede))
    ligados = {c for c, lst in chaves.items() if any(r is not None and r in redes_dedos for *_, r in lst)}
    melhor = None
    for eixo in (2, 1):                      # fileiras horizontais (mesmo y) ou verticais (mesmo x)
        porte = defaultdict(list)            # mesma face (ou THT) e mesmo tamanho de pad
        for c, lst in chaves.items():
            if c[0] == "TH" and max(lst[0][1], lst[0][2]) < VIA_MAX:
                continue                     # via: uma fileira de vias de costura pode ser maior que a do conector (Loopy v1.1)
            porte[(c[0], round(lst[0][1], 2), round(lst[0][2], 2))].append(c)
        fileiras = []
        for cs in porte.values():
            cs = sorted(cs, key=lambda c: c[eixo])
            grupos, atual = [], [cs[0]]
            for c in cs[1:]:
                if abs(c[eixo] - atual[0][eixo]) <= 0.5:
                    atual.append(c)
                else:
                    grupos.append(atual)
                    atual = [c]
            grupos.append(atual)
            for g in grupos:
                g = sorted(g, key=lambda c: c[3 - eixo])
                if len(g) < 4 or not set(g) & ligados:
                    continue
                d = [b[3 - eixo] - a[3 - eixo] for a, b in zip(g, g[1:])]
                p = min(d)
                if p < 0.5 or not all(abs(x / p - round(x / p)) < 0.08 for x in d):
                    continue
                fileiras.append(g)
        fileiras = sorted(fileiras, key=len, reverse=True)[:4]
        fileiras = [f for f in fileiras if len(f) * 2 >= len(fileiras[0])] if fileiras else []   # fileira de vias, fixação
        fileiras.sort(key=lambda f: (f[0][0], f[0][eixo]))
        nota = sum(len(f) for f in fileiras)
        if melhor is None or nota > melhor[0]:
            melhor = (nota, fileiras)
    return melhor[1], chaves


ALFABETOS = {"sem G, I, O, Q": LETRAS, "sem I, O, Q": [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c not in "IOQ"]}


def _cortes(fileiras, ligados=frozenset()):
    """Corta até 2 pads de cada ponta de cada fileira (pads de fixação ou posições sem pino no começo da contagem);
    só com até 2 fileiras. O primeiro é sempre sem corte."""
    if len(fileiras) > 2:
        yield "", fileiras
        return
    ops = [(a, b) for a in range(3) for b in range(3)]
    for cs in itertools.product(ops, repeat=len(fileiras)):
        nome = "" if not any(a or b for a, b in cs) else ", cortes " + " ".join(f"{a}+{b}" for a, b in cs)
        fora = [c for f, (a, b) in zip(fileiras, cs) for c in f[:a] + f[len(f) - b:]]
        if not set(fora) & ligados:                    # só se corta pad que não vai a nenhum dedo
            yield nome, [f[a:len(f) - b] for f, (a, b) in zip(fileiras, cs)]
    # vão simétrico dentro da fileira: posição sem pino de cada lado do miolo (Atari 7800: cartucho de 32 pinos num
    # conector de 36, com os 2 pinos de cada ponta depois de um vão)
    for v in range(1, 4):
        if all(len(f) > 2 * v + 2 and not {f[v], f[len(f) - 1 - v]} & ligados for f in fileiras):
            yield f", vão na posição {v + 1} de cada ponta", [[c for i, c in enumerate(f) if i not in (v, len(f) - 1 - v)]
                                                         for f in fileiras]
    # um vão só, na mesma posição de todas as fileiras (V.Smile: chave do conector de 2 × 25 na posição 11)
    if len({len(f) for f in fileiras}) == 1:
        for v in range(1, len(fileiras[0]) - 1):
            if {f[v] for f in fileiras} & ligados:
                continue
            yield f", vão na posição {v + 1}", [[c for i, c in enumerate(f) if i != v] for f in fileiras]


def numeracoes(fileiras, ligados=frozenset()):
    """Gera (nome, {chave: rótulo}) com as numerações usuais de conector."""
    for corte, fil in _cortes(fileiras, ligados):
        R = len(fil)
        for perm in itertools.permutations(range(R)):
            for sent in itertools.product((1, -1), repeat=R):
                rr = [fil[i][::sent[j]] for j, i in enumerate(perm)]
                nome = f"fileiras {perm} sentidos {sent}{corte}"
                lab, n = {}, 1
                for r in rr:
                    for c in r:
                        lab[c] = ("N", n)
                        n += 1
                yield "sequencial, " + nome, lab
                if R == 4 and len(set(sent)) == 1 and [len(r) for r in rr] == [15] * 4:
                    # Leapster: 2 × 30 posições, cada face em 2 fileiras desencontradas, que trocam de par na chave
                    # (1, 3 a 9 e 12, 14 a 30 numa; 2, 4 a 10 e 11, 13 a 29 na outra)
                    impar, par = [*range(1, 10, 2), *range(12, 31, 2)], [*range(2, 11, 2), *range(11, 30, 2)]
                    lab = {}
                    for t, r, ns in (("A", rr[0], impar), ("A", rr[1], par), ("B", rr[2], impar), ("B", rr[3], par)):
                        lab |= {c: (t, n) for c, n in zip(r, ns)}
                    yield "A e B em 4 fileiras desencontradas, " + nome, lab
                if R == 4 and len(set(sent)) == 1 and [len(r) for r in rr] == [23, 22, 23, 22]:
                    # Casio Loopy: 90 posições em 4 fileiras desencontradas (ímpares e pares de 1 a 45; pares e ímpares de 46 a 90)
                    lab = {}
                    for r, ini in zip(rr, (1, 2, 46, 47)):
                        lab |= {c: ("N", ini + 2 * i) for i, c in enumerate(r)}
                    yield "1 a 45 e 46 a 90 em 4 fileiras desencontradas, " + nome, lab
                if R == 2 and len(rr[0]) == len(rr[1]):
                    lab = {}
                    for i, (a, b) in enumerate(zip(*rr)):
                        lab[a], lab[b] = ("N", 2 * i + 1), ("N", 2 * i + 2)
                    yield "zigue-zague, " + nome, lab
                if R == 2:
                    for an, alf in ALFABETOS.items():
                        if len(rr[1]) <= len(alf):
                            lab = {c: ("N", i + 1) for i, c in enumerate(rr[0])} | {c: ("L", alf[i]) for i, c in enumerate(rr[1])}
                            yield f"números e letras ({an}), " + nome, lab
                    lab = {c: ("A", i + 1) for i, c in enumerate(rr[0])} | {c: ("B", i + 1) for i, c in enumerate(rr[1])}
                    yield "A e B, " + nome, lab
                if R == 1:
                    yield "uma fileira, " + nome, {c: ("C", i + 1) for i, c in enumerate(rr[0])}
                    yield "uma fileira numerada, " + nome, {c: ("N", i + 1) for i, c in enumerate(rr[0])}
                    for ta, tb in (("A", "B"), ("B", "A")):     # uma fileira com as duas faces do cartucho alternadas
                        for pula in range(len(rr[0]) + 1):     # posição sem número (o "--" do Pokémon Mini), ou nenhuma
                            if pula < len(rr[0]) and rr[0][pula] in ligados:
                                continue
                            lab = {}
                            for i, c in enumerate(rr[0]):
                                t, n = (ta, i // 2 + 1) if i % 2 == 0 else (tb, i // 2 + 1)
                                if i == pula:
                                    continue
                                if i > pula and t == (ta if pula % 2 == 0 else tb):
                                    n -= 1
                                lab[c] = (t, n)
                            extra = "" if pula == len(rr[0]) else f", posição {pula + 1} sem número"
                            yield f"uma fileira, {ta} e {tb} alternados{extra}, " + nome, lab


def rotulos(celula: str) -> set:
    out = set()
    for t in re.split(r"\s*(?:,|\be\b)\s*", celula):
        t = t.strip()
        if not t or t == "-":
            continue
        if re.fullmatch(r"\d+", t):
            out.add(("N", int(t)))
        elif m := re.fullmatch(r"([A-Z])(\d+)", t):
            out.add((m.group(1), int(m.group(2))))
        elif m := re.fullmatch(r"(\d+)([A-Z])", t):
            out.add((m.group(2), int(m.group(1))))
        elif re.fullmatch(r"[A-Z]", t):
            out.add(("L", t))
        else:
            out.add(("?", t))
    return out


def texto(r) -> str:
    if r is None:
        return "?"
    t, i = r
    return str(i) if t == "N" else i if t == "L" else f"{t}{i}"


def _ordem(t: str):
    m = re.fullmatch(r"([A-Z]?)(\d*)([A-Z]?)", t)
    return (m.group(1) + m.group(3), int(m.group(2) or 0)) if m else (t, 0)


def tabela(chave: str) -> list[tuple[str, list[int], str, set]]:
    hdr, linhas = None, []
    for line in secao(chave).splitlines():
        if line.startswith("| Sinal |"):
            hdr = [c.strip() for c in line.strip().strip("|").split("|")]
            continue
        if hdr and line.startswith("|") and not line.startswith("|---"):
            cel = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cel) == len(hdr):
                d = dict(zip(hdr, cel))
                col_slot = next(h for h in hdr if "slot" in h.lower())
                col_con = hdr[-1] if "conector" in hdr[-1].lower() or "cartucho" in hdr[-1].lower() else None
                pinos = [int(p) for p in re.findall(r"\d+", d[col_slot])]
                linhas.append((d["Sinal"], pinos, d[col_con] if col_con else "", rotulos(d[col_con]) if col_con else set()))
        elif hdr and linhas and not line.startswith("|"):
            break
    return linhas


# ---------------------------------------------------------------- conferência

def conferir(chave: str, pacote: Path) -> dict:
    lig = ligacoes(pacote)
    ds = dedos(lig)
    rep = {"pacote": str(pacote.relative_to(ROOT)), "dedos": len(ds)}
    if not ds:
        rep["erro"] = "dedos do slot SNES não encontrados (passo de 2,5 mm)"
        return rep
    fileiras, chaves = conector(lig, ds)
    rede_chaves = defaultdict(set)
    for c, lst in chaves.items():
        for f, w, h, rede in lst:
            if rede is not None:
                rede_chaves[rede].add(c)
    redes_dedos = {r for *_, r in ds if r is not None}
    ligados = frozenset(c for c, lst in chaves.items() if any(r in redes_dedos for *_, r in lst))
    tab = tabela(ANCORA.get(chave, chave))
    melhor = None
    for orient in (("T", 1), ("B", 1), ("T", -1), ("B", -1)):
        p2r = pinos_dos_dedos(ds, orient)
        conj = lambda pinos: set().union(*[rede_chaves.get(p2r.get(p), set()) for p in pinos]) if pinos else set()
        alvo = [(s, pinos, cel, labs, conj(pinos)) for s, pinos, cel, labs in tab]
        if not fileiras or not any(labs for *_, labs, _ in alvo):
            nota = sum(1 for s, pinos, cel, labs, cs in alvo if cs)        # tabela sem coluna de conector: só ligado/solto
            cand = [(nota, "sem numeração", {})]
        else:
            cand = []
            # subconjuntos das fileiras, os de menos pads primeiro (no empate fica o menor: fileira a mais é outra peça)
            subs = [list(sub) for n in range(1, len(fileiras) + 1) for sub in itertools.combinations(fileiras, n)]
            for sub in sorted(subs, key=lambda sb: sum(len(f) for f in sb)):
                for nome, lab in numeracoes(sub, ligados):
                    nota = sum(1 for s, pinos, cel, labs, cs in alvo if labs and labs <= {lab.get(c) for c in cs})
                    cand.append((nota, nome, lab))
        nota = max(c[0] for c in cand)
        empate = [c for c in cand if c[0] == nota]
        if chave in TRES_V3 and len(empate) > 1:           # v1.1: o VCC não chega a dedo nenhum; desempata pela rede do regulador
            labs_vcc = next((labs for s, _, _, labs, _ in alvo if s == "VCC"), set())
            empate.sort(key=lambda c: not (labs_vcc and c[2] and vcc_do_regulador(labs_vcc, c[2], rede_chaves, redes_dedos)))
        nota, nome, lab = empate[0]
        if melhor is None or nota > melhor[0]:
            melhor = (nota, orient, nome, lab, p2r, alvo)
    nota, orient, nome, lab, p2r, alvo = melhor
    rep |= {"orientacao": f"face {'de cima' if orient[0] == 'T' else 'de baixo'} = 1–31, "
                          f"{'sentido do molde' if orient[1] == 1 else 'espelhado'}",
            "numeracao": nome, "fileiras": [len(f) for f in fileiras], "acertos": nota, "linhas": len(alvo)}
    rep["divergencias"], rep["sinais"] = [], []
    usados = set()
    for s, pinos, cel, labs, cs in alvo:
        usados |= set(pinos)
        achou = sorted({texto(lab[c]) for c in cs if c in lab}, key=_ordem) if lab else (["ligado"] if cs else [])
        ok = (labs <= {lab.get(c) for c in cs}) if (labs and lab) else bool(cs)
        if not ok and s == "VCC" and chave in TRES_V3 and lab and not achou:
            ok = rep["vcc_regulado"] = vcc_do_regulador(labs, lab, rede_chaves, redes_dedos)
            rep["acertos"] += ok
        if not ok:
            rep["sinais"].append(s)
            rep["divergencias"].append(f"{s}: plano slot {'/'.join(map(str, pinos))} -> conector {cel or '?'}; "
                                       f"no PCB -> {', '.join(achou) or 'nada'}")
    fora = {}
    for p in sorted(p2r):
        if p in usados or p in (5, 36, 27, 58):
            continue
        cs = rede_chaves.get(p2r[p], set())
        rot = sorted({texto(lab[c]) for c in cs if c in lab}, key=_ordem) if lab else (["ligado"] if cs else [])
        if rot:
            fora[p] = rot
    rep["fora_da_tabela"] = fora
    for nome_rede, ps in (("gnd", (5, 36)), ("vcc", (27, 58))):
        cs = set().union(*[rede_chaves.get(p2r.get(p), set()) for p in ps if p in p2r]) if any(p in p2r for p in ps) else set()
        rep[nome_rede] = sorted({texto(lab[c]) for c in cs if c in lab}, key=_ordem) if lab else (["ligado"] if cs else [])
    em57 = rede_chaves.get(p2r.get(57), set())
    rep["pino57"] = sorted({texto(lab[c]) for c in em57 if c in lab}, key=_ordem) or (["pad fora do conector"] if em57 else [])
    rep["gnd_vcc_curto"] = bool({p2r.get(5), p2r.get(36)} & {p2r.get(27), p2r.get(58)} - {None})
    return rep


def vcc_do_regulador(labs: set, lab: dict, redes: dict, redes_dedos: set) -> bool:
    """O VCC do cartucho está numa rede própria, a do regulador da v1.1 (bloco H1)? `redes`: rede -> pads fora dos dedos.
    A rede não toca nenhum dedo do slot e tem, além do conector, a saída do LDO, dois capacitores e o grampo."""
    do_vcc = [(r, cs) for r, cs in redes.items() if any(lab.get(c) in labs for c in cs)]
    if len(do_vcc) != 1 or not labs <= {lab.get(c) for c in do_vcc[0][1]}:
        return False
    rede, cs = do_vcc[0]
    return rede not in redes_dedos and sum(1 for c in cs if c[0] == "TH" and c not in lab) >= 4


def regras(chave: str, rep: dict) -> dict[str, str]:
    """Falhas de um pacote já conferido: {código: explicação}; vazio = aprovado."""
    if "erro" in rep:
        return {"erro": rep["erro"]}
    f = {f"tabela:{s}": d for s, d in zip(rep["sinais"], rep["divergencias"])}
    if rep["gnd_vcc_curto"]:
        f["curto"] = "GND e VCC do slot na mesma rede"
    if chave in TRES_V3 and rep["vcc"]:
        f["vcc33"] = f"cartucho de 3,3 V com o VCC ({', '.join(rep['vcc'])}) no 5 V do slot"
    if sobra := set(rep["pino57"]) - PINO57_OK.get(chave, set()):
        f["pino57"] = f"pino 57 do slot (CLK1 do Si5351) ligado a {', '.join(sorted(sobra, key=_ordem))}"
    return f


def veredito(pacote: str, falhas: dict[str, str]) -> tuple[bool, str]:
    """(está como se espera?, texto); `pacote` é o caminho a partir de adaptadores/."""
    esperadas, fazer = CONHECIDAS.get(pacote, (set(), ""))
    if sumiu := esperadas - set(falhas):
        return False, f"REVER CONHECIDAS: não falha mais em {', '.join(sorted(sumiu))}"
    if novas := set(falhas) - esperadas:
        return False, f"REPROVADO: {', '.join(sorted(novas))}"
    return True, f"reprovado, como se espera ({', '.join(sorted(falhas))}): {fazer}" if falhas else "aprovado"


def pacotes() -> list[tuple[str, Path]]:
    d = json.loads(FONTES.read_text(encoding="utf-8"))
    out = []
    for e in d["adaptadores"]:
        base = ROOT / "adaptadores" / e["chave"] / e["versao"]
        itens = e.get("pedido") or []
        if itens:
            out += [(e["chave"], base / i["arquivo"]) for i in itens]
        else:
            out.append((e["chave"], base / e["arquivo"]))
    out += [(e["chave"], ROOT / "adaptadores" / e["chave"] / e["versao"] / e["arquivo"]) for e in d.get("proprios", [])]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("chaves", nargs="*")
    ap.add_argument("--json")
    a = ap.parse_args()
    res, ruins = [], []
    for chave, pac in pacotes():
        if a.chaves and chave not in a.chaves:
            continue
        versao = pac.relative_to(ROOT / "adaptadores").parts[1]
        if mao := A_MAO.get(chave) or A_MAO.get(f"{chave}/{versao}"):
            res.append({"chave": chave, "pacote": str(pac.relative_to(ROOT)), "a_mao": mao})
            print(f"{chave} ({pac.relative_to(ROOT)}):\n   à mão: {mao}", flush=True)
            continue
        try:
            r = conferir(chave, pac)
        except ImportError as e:
            print(f"falta o pacote Python '{e.name}': pip install gerbonara shapely", file=sys.stderr)
            return 2
        except KeyError as e:
            r = {"pacote": str(pac.relative_to(ROOT)), "erro": f"sem tabela no plano ({e})"}
        except Exception as e:                                       # noqa: BLE001 (relatório, não para no primeiro)
            r = {"pacote": str(pac.relative_to(ROOT)), "erro": f"{type(e).__name__}: {e}"}
        r["chave"] = chave
        res.append(r)
        r["falhas"] = regras(chave, r)
        bom, frase = veredito(str(pac.relative_to(ROOT / "adaptadores")), r["falhas"])
        if not bom:
            ruins.append(r["pacote"])
        print(f"{chave} ({r['pacote']}):", flush=True)
        if "erro" in r:
            print(f"   ERRO {r['erro']}\n   {frase}")
            continue
        print(f"   {r['acertos']}/{r['linhas']} linhas; {r['orientacao']}; {r['numeracao']}; fileiras {r['fileiras']}")
        for x in r["divergencias"]:
            print(f"   DIVERGE {x}")
        for p, l in r["fora_da_tabela"].items():
            print(f"   fora da tabela: slot {p} -> {', '.join(l)}")
        print(f"   GND (slot 5/36) -> {', '.join(r['gnd']) or 'nada'}; VCC (slot 27/58) -> {', '.join(r['vcc']) or 'nada'}"
              + ("; VCC do cartucho na rede do regulador de 3,3 V" if r.get("vcc_regulado") else "")
              + ("; CURTO GND-VCC" if r["gnd_vcc_curto"] else ""))
        for cod, x in r["falhas"].items():
            if not cod.startswith("tabela:"):
                print(f"   REGRA {x}")
        print(f"   {frase}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(res)} pacotes; " + (f"fora do esperado: {', '.join(ruins)}" if ruins else "tudo como se espera"))
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
