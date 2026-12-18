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


def simbolos():
    nm = nomes_snes()
    s = ['(kicad_symbol_lib', '\t(version 20251024)', '\t(generator "build_lib")']
    for n, faixa in ((46, range(5, 28)), (62, range(1, 32))):
        s.append(simbolo(f"SNES_Borda_{n}", "J", "Borda do adaptador que entra no slot SNES", f"adaptadores:SNES_Borda_{n}",
                         [(p, nm[p], "passive") for p in faixa], [(p + 31, nm[p + 31], "passive") for p in faixa]))
    s.append(simbolo("Conector_36", "J", "Conector de cartucho de 36 posicoes, duas fileiras", "adaptadores:NGP_36",
                     [(p, "~", "passive") for p in range(1, 37, 2)], [(p, "~", "passive") for p in range(2, 37, 2)], 5.08))
    s.append(simbolo("MCP1700_TO92", "U", "LDO de 3,3 V, 250 mA, TO-92: 1 GND, 2 VIN, 3 VOUT", "Package_TO_SOT_THT:TO-92",
                     [(2, "VIN", "power_in"), (1, "GND", "power_in")], [(3, "VOUT", "power_out")], 7.62))
    (LIB / "adaptadores.kicad_sym").write_text("\n".join(s) + "\n)\n", encoding="utf-8")


if __name__ == "__main__":
    PRETTY.mkdir(parents=True, exist_ok=True)
    borda(46)
    borda(62)
    ngp()
    simbolos()
    print("adaptadores/_lib: 3 footprints, 4 símbolos")
