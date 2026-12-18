#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gera adaptadores/_lib/ (símbolos e footprints das v1.1 dos adaptadores, F-21 etapa 4).

- SNES_Borda_46 e SNES_Borda_62: a borda que entra no slot SNES. Medidas tiradas dos gerbers dos v1.0 (ngp do OSCR para
  os 46 dedos; wonderswan_adapter_v2, leapster e vsmile para os 62): passo de 2,5 mm, dedo de 1,75 x 7,15 mm com o centro
  a 4,0 mm da borda, língua de 10,5 mm, recortes de 2,75 mm, cantos de 0,75 mm. Origem no meio da borda de baixo.
  Face de cima = pinos 1 a 31 (5 a 27 na de 46), face de baixo = 32 a 62, o pino n em frente ao n + 31.
- NGP_36: conector do cartucho do Neo Geo Pocket, com os furos do ngp_adapter do OSCR (CC BY 4.0): 36 furos de 0,65 mm em
  duas fileiras, 2 furos de 2,5 mm e 2 janelas de 2 x 2 mm. Origem no meio da fileira ímpar. O anel é maior que o do
  original (1,2 mm em vez de 0,975 mm).
- SUPERVISION_40, VSMILE_50, POKEMINI_33, JAMMERPRO_48, LEAPSTER_60 e WS_48: conectores das outras v1.1, com os pads e os
  furos dos gerbers dos v1.0 (sakman55; o WS_48 é de splash5). Origem no meio da fileira de pads (no Leapster, da de baixo).
- MD_Borda_64: a borda que entra no slot Mega Drive, com as medidas dos gerbers do gg-JLCPCB_rev2_ (CC BY 4.0): passo de
  2,54 mm, dedo de 1,68 x 8 mm com o centro a 5,29 mm da borda, língua de 83,5 mm. Face de cima = B1 a B32, de baixo = A1 a A32.
- LOOPY_90: conector do Casio Loopy, com os furos do loopy_adapter do OSCR (CC BY 4.0). Origem no centro do conector.

Uso: python3 tools/adaptadores/build_lib.py"""
import math
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "adaptadores/_lib"
PRETTY = LIB / "adaptadores.pretty"
NS = uuid.UUID("6f3c1d52-6c0f-4b53-9a3e-0f5f5b6a7c11")      # uuids estáveis: rodar de novo não muda os arquivos
_n = 0


def uid():
    global _n
    _n += 1
    return str(uuid.uuid5(NS, str(_n)))


def f(v):
    return ("%.4f" % v).rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"


def linha(a, b, camada, w):
    return (f'\t(fp_line (start {f(a[0])} {f(a[1])}) (end {f(b[0])} {f(b[1])}) (stroke (width {w}) (type solid)) '
            f'(layer "{camada}") (uuid "{uid()}"))')


def arco(a, m, b, camada, w):
    return (f'\t(fp_arc (start {f(a[0])} {f(a[1])}) (mid {f(m[0])} {f(m[1])}) (end {f(b[0])} {f(b[1])}) '
            f'(stroke (width {w}) (type solid)) (layer "{camada}") (uuid "{uid()}"))')


def texto(t, x, y, camada, h=1.0):
    esp = " (justify mirror)" if camada.startswith("B.") else ""
    return (f'\t(fp_text user "{t}" (at {f(x)} {f(y)} 0) (layer "{camada}") (uuid "{uid()}") '
            f'(effects (font (size {h} {h}) (thickness {f(h * 0.15)})){esp}))')


def ret(x0, y0, x1, y1, camada, w=0.12):
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [linha(a, b, camada, w) for a, b in zip(p, p[1:] + p[:1])]


def cabeca(nome, descr, attr, y_ref):
    return [f'(footprint "{nome}"', '\t(version 20260206)', '\t(generator "build_lib")', '\t(layer "F.Cu")',
            f'\t(descr "{descr}")',
            f'\t(property "Reference" "REF**" (at 0 {f(y_ref)} 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 1 1) (thickness 0.15))))',
            f'\t(property "Value" "{nome}" (at 0 {f(y_ref - 1.6)} 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 1 1) (thickness 0.15))))',
            f'\t(attr {attr})']


# ---------------------------------------------------------------- borda do slot SNES
R = 0.75            # raio dos cantos da língua
LINGUA = 10.5       # da borda de baixo ao ombro
PASSO = 2.5


def lingua(x0, x1):
    """Contorno de um trecho da língua, do ombro esquerdo ao direito (Y negativo = para cima), em Edge.Cuts."""
    k = R * (1 - math.sqrt(0.5))
    return [linha((x0, -LINGUA), (x0, -R), "Edge.Cuts", 0.1),
            arco((x0, -R), (x0 + k, -k), (x0 + R, 0), "Edge.Cuts", 0.1),
            linha((x0 + R, 0), (x1 - R, 0), "Edge.Cuts", 0.1),
            arco((x1 - R, 0), (x1 - k, -k), (x1, -R), "Edge.Cuts", 0.1),
            linha((x1, -R), (x1, -LINGUA), "Edge.Cuts", 0.1)]


def mascara(x0, x1, camada):
    p = " ".join(f"(xy {f(x)} {f(y)})" for x, y in ((x0, 0.2), (x1, 0.2), (x1, -7.0), (x0, -7.0)))
    return f'\t(fp_poly (pts {p}) (stroke (width 0) (type solid)) (fill yes) (layer "{camada}") (uuid "{uid()}"))'


def borda(n):
    trechos = [(-29.75, 29.75)]
    pos = {p: (p - 16) * PASSO for p in range(5, 28)}                              # pino 5 em -27,5; 27 em +27,5
    if n == 62:
        trechos = [(-45.0, -32.5), *trechos, (32.5, 45.0)]
        pos |= {p: (p - 18) * PASSO for p in range(1, 5)} | {p: (p - 14) * PASSO for p in range(28, 32)}
    s = cabeca(f"SNES_Borda_{n}", f"Borda de {n} dedos para o slot SNES (passo de 2,5 mm, PCB de 1,2 mm); geometria dos adaptadores v1.0 da comunidade",
               "exclude_from_pos_files exclude_from_bom allow_soldermask_bridges", -13)
    for p in sorted(pos):
        for num, cu in ((p, "F"), (p + 31, "B")):
            s.append(f'\t(pad "{num}" connect rect (at {f(pos[p])} -4) (size 1.75 7.15) (layers "{cu}.Cu" "{cu}.Mask") (uuid "{uid()}"))')
    for x0, x1 in trechos:
        s += lingua(x0, x1) + [mascara(x0, x1, "F.Mask"), mascara(x0, x1, "B.Mask")]
    for (_, a), (b, _) in zip(trechos, trechos[1:]):                               # fundo dos recortes
        s.append(linha((a, -LINGUA), (b, -LINGUA), "Edge.Cuts", 0.1))
    x = trechos[-1][1]
    pts = " ".join(f"(xy {f(a)} {f(b)})" for a, b in ((-x, 0), (x, 0), (x, -LINGUA), (-x, -LINGUA)))
    s.append(f'\t(zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{uid()}") (name "lingua") (hatch edge 0.5) (connect_pads (clearance 0)) '
             f'(min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) '
             f'(footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pts})))')
    s += ret(-x - 0.25, -LINGUA, x + 0.25, 0.25, "F.CrtYd", 0.05) + ret(-x - 0.25, -LINGUA, x + 0.25, 0.25, "B.CrtYd", 0.05)
    for p, cu in ((min(pos), "F"), (max(pos), "F"), (min(pos) + 31, "B"), (max(pos) + 31, "B")):
        s.append(texto(str(p), pos[p if p < 32 else p - 31], -8.9, f"{cu}.SilkS"))
    (PRETTY / f"SNES_Borda_{n}.kicad_mod").write_text("\n".join(s) + "\n)\n", encoding="utf-8")


def borda_md():
    s = cabeca("MD_Borda_64", "Borda de 64 dedos para o slot Mega Drive (passo de 2,54 mm, PCB de 1,2 mm); geometria do gg-JLCPCB_rev2_ da comunidade",
               "exclude_from_pos_files exclude_from_bom allow_soldermask_bridges", -13)
    xs = [(i - 15.5) * 2.54 for i in range(32)]
    for i, x in enumerate(xs, 1):
        for lado, cu in (("B", "F"), ("A", "B")):
            s.append(f'\t(pad "{lado}{i}" connect rect (at {f(x)} -5.29) (size 1.68 8) (layers "{cu}.Cu" "{cu}.Mask") (uuid "{uid()}"))')
    m = 41.75
    s += lingua(-m, m) + [mascara(-m, m, "F.Mask"), mascara(-m, m, "B.Mask")]
    pts = " ".join(f"(xy {f(a)} {f(b)})" for a, b in ((-m, 0), (m, 0), (m, -LINGUA), (-m, -LINGUA)))
    s.append(f'\t(zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{uid()}") (name "lingua") (hatch edge 0.5) (connect_pads (clearance 0)) '
             f'(min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) '
             f'(footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pts})))')
    # pente: nenhuma trilha por baixo dos dedos nem entre eles, onde o cobre fica sem máscara e os contatos do slot raspam
    pente = [(-m, 0), (-m, -8.9)]
    for x in xs:
        pente += [(x - 0.84, -8.9), (x - 0.84, -1.24), (x + 0.84, -1.24), (x + 0.84, -8.9)]
    pts = " ".join(f"(xy {f(a)} {f(b)})" for a, b in [*pente, (m, -8.9), (m, 0)])
    s.append(f'\t(zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{uid()}") (name "pente dos dedos") (hatch edge 0.5) (connect_pads (clearance 0)) '
             f'(min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) '
             f'(footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pts})))')
    for cam in ("F.CrtYd", "B.CrtYd"):
        s += ret(-m - 0.25, -LINGUA, m + 0.25, 0.25, cam, 0.05)
    for lado, cu in (("B", "F"), ("A", "B")):
        s += [texto(f"{lado}{n}", xs[n - 1], -11.3, f"{cu}.SilkS") for n in (1, 32)]
    (PRETTY / "MD_Borda_64.kicad_mod").write_text("\n".join(s) + "\n)\n", encoding="utf-8")


# ---------------------------------------------------------------- conector do Neo Geo Pocket
def ngp():
    s = cabeca("NGP_36", "Conector do cartucho do Neo Geo Pocket, furos do ngp_adapter do OSCR (sanni, CC BY 4.0); cartucho entra por cima, deitado sobre esta face",
               "through_hole", -8)
    for p in range(1, 37):
        x = 23.495 - 1.27 * (p - 1 if p <= 18 else p + 1)                          # 2 posições vazias entre o 18 e o 19
        s.append(f'\t(pad "{p}" thru_hole {"rect" if p == 1 else "circle"} (at {f(x)} {f(0 if p % 2 else -2.0)}) (size 1.2 1.2) (drill 0.65) '
                 f'(layers "*.Cu" "*.Mask") (uuid "{uid()}"))')
    for sx in (-1, 1):
        s.append(f'\t(pad "" np_thru_hole circle (at {f(25.5 * sx)} -4.675) (size 2.5 2.5) (drill 2.5) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))')
        a, b = sorted((24.25 * sx, 26.25 * sx))
        s += ret(a, 2.325, b, 4.325, "Edge.Cuts", 0.1)
    s += ret(-27.5, -6.7, 27.5, 4.35, "F.Fab", 0.1) + ret(-27.75, -6.95, 27.75, 4.9, "F.CrtYd", 0.05)
    s += ret(-27.5, -6.7, 27.5, 4.65, "F.SilkS", 0.15)
    for x in (-27.5, 27.5):                                                        # para onde o cartucho sai
        s.append(linha((x, -6.7), (x, -14.6), "F.SilkS", 0.15))
    s += [texto("1", 25.2, 0, "F.SilkS"), texto("2", 24.0, -2.0, "F.SilkS"), texto("35", -25.6, 0, "F.SilkS"), texto("36", -25.6, -2.0, "F.SilkS")]
    (PRETTY / "NGP_36.kicad_mod").write_text("\n".join(s) + "\n)\n", encoding="utf-8")


# ---------------------------------------------------------------- conectores das outras v1.1 (etapa 5), com as medidas dos gerbers dos v1.0
def poli(pts, camada, w=0.15):
    return [linha(a, b, camada, w) for a, b in zip(pts, pts[1:])]


def conector(nome, descr, attr, y_ref, pads, furos=(), extra=()):
    """pads: (número, x, y, w, h, camada "F"/"B" ou "TH", broca); furos sem metal: (x, y, diâmetro); y positivo para baixo."""
    s = cabeca(nome, descr, attr, y_ref)
    for num, x, y, w, h, cam, broca in pads:
        if cam == "TH":
            d = f"oval {broca[0]} {broca[1]}" if isinstance(broca, tuple) else f"{broca}"
            forma = "oval" if isinstance(broca, tuple) else "circle"
            s.append(f'\t(pad "{num}" thru_hole {forma} (at {f(x)} {f(y)}) (size {w} {h}) (drill {d}) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))')
        else:
            s.append(f'\t(pad "{num}" smd rect (at {f(x)} {f(y)}) (size {w} {h}) (layers "{cam}.Cu" "{cam}.Paste" "{cam}.Mask") (uuid "{uid()}"))')
    for x, y, d in furos:
        s.append(f'\t(pad "" np_thru_hole circle (at {f(x)} {f(y)}) (size {d} {d}) (drill {d}) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))')
    (PRETTY / f"{nome}.kicad_mod").write_text("\n".join([*s, *extra]) + "\n)\n", encoding="utf-8")


def de_borda(nome, descr, n, passo, vao, cima, baixo):
    """Conector de borda soldado nas duas faces (o PCB entra entre as duas fileiras); cima e baixo: números da esquerda para a direita."""
    pads = []
    for cam, nums in (("F", cima), ("B", baixo)):
        nums = list(nums)
        if vao is not None:
            nums.insert(vao, "")                                  # posição da chave: pad sem ligação
        assert len(nums) == n
        pads += [(q, (i - (n - 1) / 2) * passo, 0, 1.75, 7.15, cam, None) for i, q in enumerate(nums)]
    x = (n - 1) / 2 * passo
    extra = ret(-x - 1.2, -5.0, x + 1.2, 3.85, "F.CrtYd", 0.05) + ret(-x - 1.2, -5.0, x + 1.2, 3.85, "B.CrtYd", 0.05)
    extra += [texto(str(nums[k]), sx * x, 4.7, f"{cam}.SilkS") for cam, nums in (("F", cima), ("B", baixo)) for k, sx in ((0, -1), (-1, 1))]
    conector(nome, descr, "smd", -8, pads, extra=extra)


def console_48(nome, descr, larg_pad, fixa, guia):
    """Conector tirado de um WonderSwan: 48 pads a 1,25 mm, pino 1 à esquerda; fixa e guia: (x, y, diâmetro) dos furos."""
    pads = [(f"C{i + 1}" if nome.startswith("WS") else i + 1, (i - 23.5) * 1.25, 0, larg_pad, 3.0, "F", None) for i in range(48)]
    furos = [(sx * x, y, d) for x, y, d in (fixa, guia) for sx in (-1, 1)]
    s = []
    for sx in (-1, 1):
        s += poli([(sx * 30.4, -0.5), (sx * 35, -0.5), (sx * 35, -7.5), (sx * 43.65, -7.5), (sx * 43.65, -13.6)], "F.SilkS")
    s += [linha((-43.65, -13.6), (43.65, -13.6), "F.SilkS", 0.15), texto("1", -29.375, 2.6, "F.SilkS"), texto("48", 29.375, 2.6, "F.SilkS")]
    s += ret(-43.9, -13.85, 43.9, 1.75, "F.CrtYd", 0.05)
    conector(nome, descr, "smd", -16, pads, furos, s)


def pokemini():
    """33 pads a 0,8 mm do conector tirado do console: da direita para a esquerda B1, A1, B2, A2...; a 16ª posição não tem número."""
    pads = []
    for i in range(33):
        num = f"B{i // 2 + 1}" if i % 2 == 0 else "" if i == 15 else f"A{i // 2 + (1 if i < 15 else 0)}"
        pads.append((num, (16 - i) * 0.8, 0, 0.5, 2.8, "F", None))
    for sx in (-1, 1):
        pads += [("", sx * 10, -17.55, 5.5, 2.0, "F", None), ("", sx * 16.5, -19.6, 2.25, 4.5, "TH", (1.5, 4.0))]
    s = [linha((-17.25, -1.7), (17.25, -1.7), "F.SilkS", 0.15)]
    for sx in (-1, 1):                                             # lados do corpo, interrompidos nos oblongos da blindagem
        s += [linha((sx * 17.25, a), (sx * 17.25, c), "F.SilkS", 0.15) for a, c in ((-1.7, -17.0), (-22.2, -24.85))]
    s += [texto("B1", 14.6, 0, "F.SilkS"), texto("B17", -15.2, 0, "F.SilkS")]
    s += ret(-18.0, -25.1, 18.0, 1.65, "F.CrtYd", 0.05)
    conector("POKEMINI_33", "Conector do cartucho e blindagem tirados de um Pokemon Mini, medidas do adaptador de sakman55", "smd", -28,
             pads, [(-12, -4.6, 1.2), (12, -4.6, 1.2)], s)


def leapster():
    """60 furos em 4 fileiras desencontradas; o corpo fica na face de baixo. Posição 1 à esquerda vista de cima; a chave fica depois da 10."""
    impar, par = [*range(1, 10, 2), *range(12, 31, 2)], [*range(2, 11, 2), *range(11, 30, 2)]
    x_par = [-17.78 + 2.54 * k for k in range(15)]
    x_impar = [-19.05 + 2.54 * k for k in range(5)] + [-3.81 + 2.54 * k for k in range(10)]
    pads = []
    for lado, nums, xs, y in (("A", par, x_par, 0), ("A", impar, x_impar, -1.83), ("B", par, x_par, -3.67), ("B", impar, x_impar, -5.5)):
        pads += [(f"{lado}{q}", x, y, 1.2, 1.2, "TH", 0.8) for q, x in zip(nums, xs)]
    pads.append(("", 21.25, 1.75, 1.5, 1.5, "TH", 1.0))            # pino da tira de metal, sem ligação como no v1.0
    s = []
    for cam in ("F.SilkS", "B.SilkS"):
        s += poli([(-27.88, -5.0), (-27.88, 2.7), (27.88, 2.7), (27.88, -5.0)], cam)
        s += [linha((sx * 27.88, -5.0), (sx * 22.4, -5.0), cam, 0.15) for sx in (-1, 1)]
        s += [linha((sx * 22.4, -5.0), (sx * 22.4, -8.2), cam, 0.15) for sx in (-1, 1)]
        s += [texto("1A", -21.2, -0.9, cam, 0.9), texto("1B", -20.9, -6.2, cam, 0.9), texto("30B", 21.1, -6.4, cam, 0.8)]
    s += ret(-28.1, -8.3, 28.1, 2.95, "F.CrtYd", 0.05) + ret(-28.1, -8.3, 28.1, 2.95, "B.CrtYd", 0.05)
    conector("LEAPSTER_60", "Conector tirado de um Leapster ou Leapster2, soldado pela face de baixo, medidas do adaptador de sakman55", "through_hole",
             -10, pads, [(sx * 24.75, y, d) for sx in (-1, 1) for y, d in ((-3.75, 1.5), (-0.75, 3.0))], s)


def loopy():
    """90 furos em 4 fileiras desencontradas, 2,1 mm entre vizinhos: 1 a 45 nas duas de cima e 46 a 90 nas duas de baixo, o 1 e o 46 à direita."""
    pads = [(n, 46.2 - 2.1 * ((n - 1) % 45), (-1.55 if n % 2 else -4.7) if n <= 45 else (1.6 if n % 2 else 4.75), 1.8, 1.8, "TH", 1.0)
            for n in range(1, 91)]
    s = ret(-60.0, -7.0, 60.0, 7.0, "F.SilkS", 0.15) + ret(-60.25, -7.25, 60.25, 7.25, "F.CrtYd", 0.05)
    s += [texto(t, x, y, "F.SilkS") for t, x, y in (("1", 48.4, -1.55), ("45", -48.8, -1.55), ("46", 48.8, 4.75), ("90", -48.8, 4.75))]
    conector("LOOPY_90", "Conector de cartucho do Casio Loopy, 90 posicoes de 2,1 mm, furos do loopy_adapter do OSCR (sanni, CC BY 4.0)", "through_hole", -9,
             pads, [(sx * x, 0, d) for sx in (-1, 1) for x, d in ((55.2, 7.0), (49.2, 2.0))], s)


def conectores():
    de_borda("SUPERVISION_40", "Conector de borda 2 x 20 de 2,54 mm (AMP 5-5530843-4) com os pads a 2,5 mm do adaptador de sakman55", 20, 2.5, None,
             range(40, 20, -1), range(1, 21))
    de_borda("VSMILE_50", "Conector de borda 2 x 25 de 2,54 mm (AMP 5530843-5, EBC25DCWN), medidas do adaptador de sakman55", 25, 2.54, 10,
             range(48, 24, -1), range(24, 0, -1))
    pokemini()
    console_48("JAMMERPRO_48", "Conector de cartucho tirado de um WonderSwan, medidas do adaptador do Little Jammer Pro de sakman55", 0.6,
               (40.5, -10.5, 3.0), (36, -10.5, 1.6))
    leapster()
    console_48("WS_48", "Conector de cartucho tirado de um WonderSwan, medidas do WS ADAPTER V2 de splash5", 0.7, (40.75, -10.65, 4.5), (35.75, -10.65, 2.0))
    loopy()


# ---------------------------------------------------------------- símbolos
def simbolo(nome, ref, descr, fp, esq, dir_, larg=12.7):
    """esq e dir_: [(número, nome, tipo)] ou None para pular uma linha; passo de 2,54 mm."""
    n = max(len(esq), len(dir_))
    topo = (n - 1) // 2 * 2.54
    ef = "(effects (font (size 1.27 1.27)))"
    s = [f'\t(symbol "{nome}" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'\t\t(property "Reference" "{ref}" (at 0 {f(topo + 5.08)} 0) {ef})',
         f'\t\t(property "Value" "{nome}" (at 0 {f(topo + 3.3)} 0) {ef})',
         f'\t\t(property "Footprint" "{fp}" (at 0 0 0) (hide yes) {ef})',
         f'\t\t(property "Datasheet" "" (at 0 0 0) (hide yes) {ef})',
         f'\t\t(property "Description" "{descr}" (at 0 0 0) (hide yes) {ef})',
         f'\t\t(symbol "{nome}_0_1" (rectangle (start {f(-larg)} {f(topo + 1.9)}) (end {f(larg)} {f(topo - (n - 1) * 2.54 - 1.9)}) '
         '(stroke (width 0.254) (type default)) (fill (type background))))', f'\t\t(symbol "{nome}_1_1"']
    for pinos, x, ang in ((esq, -larg - 2.54, 0), (dir_, larg + 2.54, 180)):
        for i, p in enumerate(pinos):
            if p:
                s.append(f'\t\t\t(pin {p[2]} line (at {f(x)} {f(topo - i * 2.54)} {ang}) (length 2.54) (name "{p[1]}" {ef}) (number "{p[0]}" {ef}))')
    return "\n".join(s + ["\t\t)", "\t)"])


def nomes_snes():
    t = (ROOT / "boards/_lib/dumper.kicad_sym").read_text(encoding="utf-8")
    i = t.index('(symbol "SNES_Slot"')
    fim = t.find('\n\t(symbol "', i + 10)
    bloco = t[i:fim if fim > 0 else len(t)]
    pinos = {int(n): nome for nome, n in re.findall(r'\(name "([^"]*)".*?\(number "(\d+)"', bloco, re.S) if int(n) <= 62}
    assert len(pinos) == 62, sorted(pinos)
    return pinos


def nomes_md():
    t = (ROOT / "boards/megadrive/docs/pinmap.md").read_text(encoding="utf-8")
    nm = dict(re.findall(r"^\| ([AB]\d+) \| ([^| ]+)_[AB]\d+ \|", t, re.M))
    assert len(nm) == 64, sorted(nm)
    return nm


def simbolos():
    nm, md = nomes_snes(), nomes_md()
    s = ['(kicad_symbol_lib', '\t(version 20251024)', '\t(generator "build_lib")']
    for n, faixa in ((46, range(5, 28)), (62, range(1, 32))):
        s.append(simbolo(f"SNES_Borda_{n}", "J", "Borda do adaptador que entra no slot SNES", f"adaptadores:SNES_Borda_{n}",
                         [(p, nm[p], "passive") for p in faixa], [(p + 31, nm[p + 31], "passive") for p in faixa]))
    s.append(simbolo("MD_Borda_64", "J", "Borda do adaptador que entra no slot Mega Drive", "adaptadores:MD_Borda_64",
                     [(f"B{p}", md[f"B{p}"], "passive") for p in range(1, 33)], [(f"A{p}", md[f"A{p}"], "passive") for p in range(1, 33)]))
    s.append(simbolo("Conector_36", "J", "Conector de cartucho de 36 posicoes, duas fileiras", "adaptadores:NGP_36",
                     [(p, "~", "passive") for p in range(1, 37, 2)], [(p, "~", "passive") for p in range(2, 37, 2)], 5.08))
    for nome, descr, fp, esq, dir_ in (
            ("Conector_40", "Conector de borda de 2 x 20 posicoes", "SUPERVISION_40", range(1, 21), range(40, 20, -1)),
            ("Conector_48", "Conector de cartucho de 48 posicoes", "JAMMERPRO_48", range(1, 25), range(48, 24, -1)),
            ("Conector_48C", "Conector de cartucho de 48 posicoes, C1 a C48", "WS_48", [f"C{i}" for i in range(1, 25)], [f"C{i}" for i in range(48, 24, -1)]),
            ("Conector_A15B17", "Conector do Pokemon Mini, A1 a A15 e B1 a B17", "POKEMINI_33", [f"A{i}" for i in range(1, 16)], [f"B{i}" for i in range(1, 18)]),
            ("Conector_A30B30", "Conector de 2 x 30 posicoes, A1 a A30 e B1 a B30", "LEAPSTER_60", [f"A{i}" for i in range(1, 31)], [f"B{i}" for i in range(1, 31)]),
            ("Conector_90", "Conector de cartucho de 90 posicoes", "LOOPY_90", range(1, 46), range(46, 91))):
        s.append(simbolo(nome, "J", descr, f"adaptadores:{fp}", [(p, "~", "passive") for p in esq], [(p, "~", "passive") for p in dir_], 5.08))
    s.append(simbolo("MCP1700_TO92", "U", "LDO de 3,3 V, 250 mA, TO-92: 1 GND, 2 VIN, 3 VOUT", "Package_TO_SOT_THT:TO-92",
                     [(2, "VIN", "power_in"), (1, "GND", "power_in")], [(3, "VOUT", "power_out")], 7.62))
    (LIB / "adaptadores.kicad_sym").write_text("\n".join(s) + "\n)\n", encoding="utf-8")


if __name__ == "__main__":
    PRETTY.mkdir(parents=True, exist_ok=True)
    borda(46)
    borda(62)
    ngp()
    conectores()
    borda_md()
    simbolos()
    print("adaptadores/_lib: 11 footprints, 11 símbolos")
