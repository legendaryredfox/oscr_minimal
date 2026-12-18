#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gera o projeto KiCad de um adaptador desenhado aqui (seção 4 de docs/planos/adaptadores-v1.1.md), para o slot SNES ou Mega Drive:
esquemático, regras e PCB com as peças no lugar, sem trilhas. As ligações saem da tabela do plano
(docs/planos/adaptadores.md, a mesma que a conferência usa); nada de pinagem é escrito aqui.

Bloco H1: MCP1700-3302E (TO-92) com a entrada nos pinos 27 e 58 do slot (5 V) e a saída só no VCC do cartucho, 1 uF na
entrada e na saída, 100 nF junto ao conector e 220 ohms do 3,3 V ao GND. O 220 é o grampo do seletor de tensão (D290): lá
o Q5 só serve para desligar a carga no modo 5 V, que aqui não existe, então o resistor fica direto no GND.
Cartucho de 5 V ("h1": False, o Loopy): sem o bloco; o VCC vem direto dos pinos 27 e 58, com 100 nF junto ao conector.
CPS3: placa de ligação do slot Mega Drive para as duas fileiras de pinos do CPS3-OSCR-Adapter de herzmx (D280).

Os arquivos chamam-se dumper.* como os das placas, para o tools/troca/route.py e os outros scripts servirem sem mudança.
Depois: tools/adaptadores/fecha.sh <chave> (roteia, confere e exporta).
Uso: /usr/bin/python3 tools/adaptadores/gera.py ngp"""
import json
import re
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/sch")]
from adaptador_conferencia import tabela, texto as rotulo  # noqa: E402
from adaptadores_doc import secao  # noqa: E402
from sexp import S, dump, find, parse, val  # noqa: E402

KICAD = Path("/usr/share/kicad")
LIB = ROOT / "adaptadores/_lib"
FP_C1U, FP_C100 = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
# x para a direita e y para cima, em mm, a partir do canto de baixo à esquerda da placa (o referencial dos gerbers do v1.0)
PLACAS = {
    "ngp": {
        "nome": "NEO GEO POCKET", "data": "2026-12-18", "borda": 46, "simbolo": "Conector_36", "conector": "NGP_36",
        "credito": ["Baseado no ngp_adapter do Open Source", "Cartridge Reader (sanni) - CC BY 4.0"],
        # o v1.0 tem 64,5 x 37,0 mm; o conector subiu 8 mm para abrir a faixa do regulador, fora da área do cartucho
        "placa": (64.5, 45.0), "borda_x": 32.25,
        "pecas": {"J2": (32.25, 28.098, 0), "C1": (61.4, 14.5, 90), "U1": (53.6, 17.0, 0), "C2": (49.8, 14.5, 90),
                  "R1": (46.0, 13.4, 90), "C3": (34.2, 16.2, 90)},
        "refs": {"C1": (58.6, 19.9), "U1": (54.9, 21.6), "C2": (49.8, 21.6), "R1": (46.0, 22.6), "C3": (37.2, 18.7)},
        "textos": [("F", "NEO GEO POCKET", 17.0, 21.5, 1.8), ("F", "ADAPTADOR SNES   v1.1   2026-12-18", 17.0, 18.9, 1.0),
                   ("F", "CARTUCHO EM 3,3 V", 17.0, 16.9, 1.0), ("F", "FRENTE: PINOS 5 A 27", 17.0, 14.9, 1.0),
                   ("F", "CARTUCHO ENTRA POR CIMA", 32.25, 41.0, 1.5)],
        "verso": [("NEO GEO POCKET   v1.1   2026-12-18", 43.0, 1.5), ("PCB DE 1,2 mm", 36.8, 1.0),
                  ("SEM CARTUCHO, CONFIRA 3,3 V EM C3 ANTES DE USAR", 35.1, 1.0)],
        "y_credito": 40.6,
    },
}
SAKMAN = ["Baseado no adaptador de sakman55", "para o Open Source Cartridge Reader (sanni)"]


def placa(nome, data, borda, simbolo, conector, alt, j2_y, c3, ref_c3, verso_y, credito=SAKMAN, frente=(), textos=(), **mais):
    """Adaptador com o bloco H1 no mesmo lugar do ngp em relação ao pino 27 do slot; o conector fica centrado na borda."""
    larg = 64.5 if borda == 46 else 90.0
    d = larg / 2 - 32.25                                          # deslocamento do meio da borda em relação ao ngp
    x = 17.0 if borda == 46 else 28.0                             # meio da coluna de textos, à esquerda do bloco
    base = PLACAS["ngp"]
    pecas = {r: (a + d, b, g) for r, (a, b, g) in base["pecas"].items() if r not in ("J2", "C3")}
    refs = {r: (a + d, b) for r, (a, b) in base["refs"].items() if r != "C3"}
    linhas = [(nome, 1.8), (f"ADAPTADOR SNES   v1.1   {data}", 1.0), ("CARTUCHO EM 3,3 V", 1.0),
              ("FRENTE: PINOS 5 A 27" if borda == 46 else "FRENTE: PINOS 1 A 31", 1.0)]
    return {"nome": nome, "data": data, "borda": borda, "simbolo": simbolo, "conector": conector, "credito": list(credito),
            "placa": (larg, alt), "borda_x": larg / 2, "pecas": {"J2": (larg / 2, j2_y, 0), **pecas, "C3": c3}, "refs": {**refs, "C3": ref_c3},
            "textos": [("F", t, x, y, h) for (t, h), y in zip(linhas, (21.5, 18.9, 16.9, 14.9))] + [("F", *t) for t in textos],
            "verso": [(f"{nome}   v1.1   {data}", verso_y, 1.5), ("PCB DE 1,2 mm", verso_y - 7.0, 1.0),
                      ("SEM CARTUCHO, CONFIRA 3,3 V EM C3 ANTES DE USAR", verso_y - 8.7, 1.0), *frente],
            "y_credito": verso_y - 2.7, **mais}


PLACAS |= {
    # o v1.0 tem 40,8 mm de altura: o conector sobe 8 mm para abrir a faixa do regulador
    "supervision": placa("SUPERVISION", "2026-12-18", 46, "Conector_40", "SUPERVISION_40", 48.8, 43.45, (3.6, 31.0, 90), (6.6, 33.5), 34.0,
                         textos=[("FRENTE DO CARTUCHO DESTE LADO", 34.0, 36.0, 1.2)]),
    "vsmile": placa("V.SMILE", "2026-12-18", 62, "Conector_48", "VSMILE_50", 48.8, 43.45, (80.5, 34.0, 90), (83.5, 36.5), 34.0,
                    textos=[("FRENTE DO CARTUCHO DESTE LADO", 45.0, 36.0, 1.2)]),
    # o v1.0 tem 65,0 mm; a faixa livre abaixo do conector já cabe o regulador, então a placa encolhe 5 mm. O pescoço é o do v1.0
    "pokemini": placa("POKEMON MINI", "2026-12-18", 46, "Conector_A15B17", "POKEMINI_33", 60.0, 33.9, (56.5, 27.0, 90), (59.5, 29.5), 33.0,
                      pescoco=(12.25, 52.25, 35.5), forca=0.3),
    # v1.0: 42,5 mm
    "jammerpro": placa("LITTLE JAMMER PRO", "2026-12-18", 62, "Conector_48", "JAMMERPRO_48", 48.5, 34.0, (42.5, 28.0, 0), (45.0, 25.6), 40.0,
                       textos=[("FRENTE DO CARTUCHO DESTE LADO", 45.0, 44.5, 1.2)]),
    # v1.0: 50,0 mm
    "leapster": placa("LEAPSTER", "2026-12-18", 62, "Conector_A30B30", "LEAPSTER_60", 60.0, 51.4, (21.0, 41.0, 90), (18.0, 43.5), 46.0,
                      textos=[("CONECTOR NA FACE DE TRÁS", 45.0, 26.5, 1.2), ("FRENTE DO CARTUCHO DESTE LADO", 45.0, 24.5, 1.0)]),
    # v1.0: 35,4 mm
    "ws": placa("WONDERSWAN", "2026-12-18", 62, "Conector_48C", "WS_48", 47.8, 33.0, (42.5, 27.0, 0), (45.0, 24.6), 40.0,
                credito=["Baseado no WS ADAPTER V2 de splash5", "para o Open Source Cartridge Reader (sanni)"],
                textos=[("FRENTE DO CARTUCHO DESTE LADO", 45.0, 43.5, 1.2)]),
}

PLACAS["loopy"] = {
    "nome": "CASIO LOOPY", "data": "2026-12-18", "borda": 62, "simbolo": "Conector_90", "conector": "LOOPY_90", "h1": False,
    "credito": ["Conector do loopy_adapter do Open Source", "Cartridge Reader (sanni) - CC BY 4.0"],
    # o corpo do conector tem 120 mm; o meio dele fica 31 mm acima do ombro: o cartucho, deitado, passa por cima dos slots vizinhos, e com 25 mm
    # o autoroteador deixava 2 ligações abertas
    "placa": (122.0, 52.0), "borda_x": 61.0,
    "pecas": {"J2": (61.0, 41.5, 0), "C1": (113.0, 19.0, 90)}, "refs": {"C1": (116.0, 21.5)},
    "textos": [("F", "CASIO LOOPY", 11.5, 24.5, 1.8), ("F", "ADAPTADOR SNES", 11.5, 21.9, 1.0), ("F", "v1.1   2026-12-18", 11.5, 19.9, 1.0),
               ("F", "CARTUCHO EM 5 V", 11.5, 17.9, 1.0), ("F", "FRENTE: PINOS 1 A 31", 11.5, 15.9, 1.0),
               ("F", "ETIQUETA DO CARTUCHO PARA BAIXO (PINOS 46 A 90)", 61.0, 32.6, 1.0)],
    "verso": [("CASIO LOOPY   v1.1   2026-12-18", 24.5, 1.5), ("PCB DE 1,2 mm", 17.6, 1.0)],
    "y_credito": 21.9,
}
# Placa de ligação (D280): as fileiras C (38 pinos) e B (36) ficam como os headers J1 e J2 do OSCR HW5 (22,86 mm entre elas, a B 2,54 mm para
# dentro; medidas do loopy_adapter do OSCR). O CPS3-OSCR-Adapter desce 45,8 mm abaixo da fileira B: com ela a 64 mm ele passa por cima do slot (a 61 mm o autoroteador deixava 1 ligação aberta).
PLACAS["cps3"] = {
    "nome": "CAPCOM CPS3", "data": "2026-12-18", "versao": "v1.0", "slot": "Mega Drive", "borda": "MD", "h1": False,
    "credito": ["Para o CPS3-OSCR-Adapter de herzmx. Baseado no", "Open Source Cartridge Reader (sanni) - CC BY 4.0"],
    "placa": (103.0, 92.0), "borda_x": 51.5,
    "pecas": {"J2": (4.51, 86.86, 90), "J3": (7.05, 64.0, 90), "C1": (97.5, 71.0, 90)}, "refs": {"C1": (94.5, 73.5)},
    "textos": [("F", "CAPCOM CPS3", 51.5, 79.5, 2.0), ("F", "ADAPTADOR MEGA DRIVE   v1.0   2026-12-18", 51.5, 76, 1.2),
               ("F", "SLOT EM 5 V", 51.5, 73.5, 1.2), ("F", "FRENTE: PINOS B1 A B32", 51.5, 71, 1.2),
               ("F", "FILEIRA C (DE CIMA)", 51.5, 83.6, 1.0), ("F", "FILEIRA B (DE BAIXO)", 51.5, 67.3, 1.0),
               ("F", "C1 = VCC", 8.5, 83.6, 1.0), ("F", "C38 = GND", 94.0, 83.6, 1.0), ("F", "B1 = GND", 9.5, 67.3, 1.0), ("F", "B36 = VCC", 91.5, 67.3, 1.0)],
    "verso": [("CAPCOM CPS3   v1.0   2026-12-18", 80, 1.5), ("PCB DE 1,2 mm   SLOT EM 5 V", 71.5, 1.0)],
    "y_credito": 76.5,
}


def uid():
    return str(uuid.uuid4())


def f(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


# ---------------------------------------------------------------- esquemático
class Esquema:
    def __init__(self):
        self.libs, self.pinos, self.out, self.folha, self.npwr = [], {}, [], uid(), 0

    def lib(self, arq, nome, como):
        t = parse(Path(arq).read_text(encoding="utf-8"))
        s = next(c for c in t[1:] if isinstance(c, list) and val(c[0]) == "symbol" and val(c[1]) == nome)
        s[1] = S(como)
        self.libs.append(s)
        self.pinos[como] = {}

        def anda(n):
            for k in n:
                if isinstance(k, list) and k:
                    if val(k[0]) == "pin":
                        at = find(k, "at")[0]
                        self.pinos[como][val(find(k, "number")[0][1])] = (float(at[1]), float(at[2]))
                    elif val(k[0]) == "symbol":
                        anda(k)
        anda(s)

    def prop(self, n, v, x, y, esconde=False, just=None):
        j = f" (justify {just})" if just else ""
        return f'\t\t(property "{n}" "{v}" (at {f(x)} {f(y)} 0){" (hide yes)" if esconde else ""} (effects (font (size 1.27 1.27)){j}))\n'

    def peca(self, lib, ref, valor, fp, x, y, descr, tref, bom=True):
        t = f'\t(symbol (lib_id "{lib}") (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom {"yes" if bom else "no"}) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        t += self.prop("Reference", ref, x + tref[0], y + tref[1], just="left") + self.prop("Value", valor, x + tref[0], y + tref[1] + 2.0, just="left")
        t += self.prop("Footprint", fp, x, y, True) + self.prop("Datasheet", "", x, y, True) + self.prop("Description", descr, x, y, True)
        t += "".join(f'\t\t(pin "{n}" (uuid "{uid()}"))\n' for n in self.pinos[lib])
        self.out.append(t + f'\t\t(instances (project "dumper" (path "/{self.folha}" (reference "{ref}") (unit 1)))))\n')
        return {n: (round(x + px, 4), round(y - py, 4)) for n, (px, py) in self.pinos[lib].items()}

    def fio(self, a, b):
        self.out.append(f'\t(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n')

    def rede(self, nome, a, dx):
        """fio de 5,08 mm a partir do pino, com rótulo (sinal) ou símbolo de alimentação na ponta"""
        b = (a[0] + dx * 5.08, a[1])
        self.fio(a, b)
        if nome in ("+5V", "+3V3", "GND"):
            self.forca(nome, b, dx)
            return
        self.out.append(f'\t(label "{nome}" (at {f(b[0])} {f(b[1])} {0 if dx > 0 else 180}) (effects (font (size 1.27 1.27)) '
                        f'(justify {"left" if dx > 0 else "right"} bottom)) (uuid "{uid()}"))\n')

    def forca(self, nome, a, dx=0):
        self.npwr += 1
        ref = f"#PWR{self.npwr:02d}" if nome != "PWR_FLAG" else f"#FLG{self.npwr:02d}"
        tx, ty, j = (a[0] + dx * 3.2, a[1], "left" if dx > 0 else "right") if dx else (a[0], a[1] + (4.4 if nome == "GND" else -4.0), None)
        # símbolo deitado quando sai de um pino lateral: GND aponta para baixo e +V para cima, girados para fora
        rot = 0 if not dx else {("GND", 1): 90, ("GND", -1): 270}.get((nome, dx), 270 if dx > 0 else 90)
        self.out.append(f'\t(symbol (lib_id "power:{nome}") (at {f(a[0])} {f(a[1])} {rot}) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid "{uid()}")\n'
                        + self.prop("Reference", ref, a[0], a[1], True) + self.prop("Value", nome, tx, ty, just=j)
                        + self.prop("Footprint", "", a[0], a[1], True) + self.prop("Datasheet", "", a[0], a[1], True)
                        + self.prop("Description", "", a[0], a[1], True)
                        + f'\t\t(pin "1" (uuid "{uid()}"))\n\t\t(instances (project "dumper" (path "/{self.folha}" (reference "{ref}") (unit 1)))))\n')

    def solto(self, a):
        self.out.append(f'\t(no_connect (at {f(a[0])} {f(a[1])}) (uuid "{uid()}"))\n')

    def nota(self, t, x, y, h=2.0):
        self.out.append(f'\t(text "{t}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {h} {h})) (justify left bottom)) (uuid "{uid()}"))\n')

    def grava(self, arq, titulo, data, comentarios, versao):
        c = "".join(f'\t\t(comment {i} "{t}")\n' for i, t in enumerate(comentarios, 1))
        libs = "\n".join("\t\t" + dump(s, 2) for s in self.libs)
        arq.write_text(f'(kicad_sch\n\t(version 20260101)\n\t(generator "eeschema")\n\t(generator_version "10.0")\n\t(uuid "{self.folha}")\n\t(paper "A3")\n'
                       f'\t(title_block\n\t\t(title "{titulo}")\n\t\t(date "{data}")\n\t\t(rev "{versao}")\n{c}\t)\n\t(lib_symbols\n{libs}\n\t)\n'
                       + "".join(self.out) + '\t(sheet_instances (path "/" (page "1")))\n)\n', encoding="utf-8")


def redes(chave):
    """-> ({pino do slot: rede}, {pino do conector: rede}) a partir da tabela do plano"""
    slot, con = {}, {}
    vcc = "+3V3" if PLACAS[chave].get("h1", True) else "+5V"
    for sinal, pinos, _, labs in tabela(chave):
        n = {"VCC": ("+5V", vcc), "GND": ("GND", "GND")}.get(sinal)
        if n is None:
            s = re.sub(r"[^A-Za-z0-9]", "", sinal.replace("-", "M")) + ("_N" if sinal.startswith("/") else "")      # A-1 do WonderSwan -> AM1
            assert s not in slot.values(), f"dois sinais com a mesma rede {s}"
            n = (s, s)
        for p in pinos:
            assert p not in slot, f"pino {p} do slot repetido na tabela"
            slot[p] = n[0]
        for r in labs:
            r = rotulo(r)
            assert r not in con, f"pino {r} do conector repetido na tabela"
            con[r] = n[1]
    return slot, con


def redes_cps3():
    """-> (pino do slot Mega Drive: rede), (fileira C: rede), (fileira B: rede), da tabela e da lista "Fora do slot" da seção cps3 (D280)"""
    slot, fil = {}, {"C": {}, "B": {}}
    for sinal, lado, pos, pino in re.findall(r"^\| ([A-Z][A-Z0-9_]*) \| [AD]\d+ \| P[A-L]\d \| ([CB])(\d+) \| ([AB]\d+) \|$", secao("cps3"), re.M):
        assert pino not in slot and pos not in fil[lado], f"{sinal}: pino repetido na tabela"
        slot[pino] = fil[lado][pos] = sinal
    assert len(slot) == 50, len(slot)
    slot |= {"A2": "+5V", "A31": "+5V", "A1": "GND", "A18": "GND", "A32": "GND"}
    for lado, pos, rede in (("C", "1", "+5V"), ("B", "36", "+5V"), ("C", "38", "GND"), ("B", "1", "GND"),
                            ("B", "27", "GND"), ("B", "8", "GND")):                   # os dois últimos: A23 e RST_CPUC
        assert pos not in fil[lado]
        fil[lado][pos] = rede
    return slot, fil["C"], fil["B"]


def pecas_j(chave):
    """-> (símbolo, biblioteca dele, ref, valor, footprint, x no esquema, {pino: rede}, descrição, entra na BOM?) da borda e dos conectores"""
    p, meu, ki = PLACAS[chave], LIB / "adaptadores.kicad_sym", KICAD / "symbols/Connector_Generic.kicad_sym"
    if chave == "cps3":
        slot, c, b = redes_cps3()
        soq = "Connector_PinSocket_2.54mm:PinSocket_1x{}_P2.54mm_Vertical"
        return [("adaptadores:MD_Borda_64", meu, "J1", "SLOT MEGA DRIVE", "adaptadores:MD_Borda_64", 88.9, slot, "Borda do PCB que entra no slot Mega Drive (nao e peca)", False),
                ("Connector_Generic:Conn_01x38", ki, "J2", "FILEIRA C", soq.format(38), 190.5, c, "Soquete de 38 pinos, fileira de cima do CPS3-OSCR-Adapter", True),
                ("Connector_Generic:Conn_01x36", ki, "J3", "FILEIRA B", soq.format(36), 238.76, b, "Soquete de 36 pinos, fileira de baixo do CPS3-OSCR-Adapter", True)]
    slot, con = redes(chave)
    b = f"adaptadores:SNES_Borda_{p['borda']}"
    return [(b, meu, "J1", "SLOT SNES", b, 88.9, {str(k): v for k, v in slot.items()}, "Borda do PCB que entra no slot SNES (nao e peca)", False),
            (f"adaptadores:{p['simbolo']}", meu, "J2", p["nome"], f"adaptadores:{p['conector']}", 210.82, con, "Conector do cartucho", True)]


def esquematico(chave, hw):
    p = PLACAS[chave]
    e = Esquema()
    js, ki = pecas_j(chave), KICAD / "symbols"
    for arq, n, como in (*((j[1], j[0].split(":")[1], j[0]) for j in js), (LIB / "adaptadores.kicad_sym", "MCP1700_TO92", "adaptadores:MCP1700_TO92"),
                         (ki / "Device.kicad_sym", "C", "Device:C"), (ki / "Device.kicad_sym", "R", "Device:R"),
                         *((ki / "power.kicad_sym", n, f"power:{n}") for n in ("+5V", "+3V3", "GND", "PWR_FLAG"))):
        e.lib(arq, n, como)
    meio = 127.0
    for lib, _, ref, valor, fp, x, mapa, descr, bom in js:
        topo = max(y for _, y in e.pinos[lib].values())
        pin = e.peca(lib, ref, valor, fp, x, meio, descr, (-5.08, -topo - (8.89 if ref == "J1" else 10.16)), bom)
        falta = set(mapa) - set(pin)
        assert not falta, f"{ref}: pinos da tabela que o símbolo não tem: {falta}"
        for n, a in pin.items():
            r = mapa.get(n)
            e.rede(r, a, -1 if a[0] < x else 1) if r else e.solto(a)
    h1 = p.get("h1", True)
    pecas = [("Device:C", "C1", "100n", FP_C100, 292.1, "+5V", "Desacoplamento junto ao conector")]
    if h1:
        pecas = bloco_h1(e)
    for lib, ref, v, fp, x, cima, descr in pecas:
        q = e.peca(lib, ref, v, fp, x, 114.3, descr, (2.5, -1.0))
        e.fio(q["1"], (q["1"][0], q["1"][1] - 2.54))
        e.forca(cima, (q["1"][0], q["1"][1] - 2.54))
        e.fio(q["2"], (q["2"][0], q["2"][1] + 2.54))
        e.forca("GND", (q["2"][0], q["2"][1] + 2.54))
    for i, n in enumerate(("+5V", "GND")):                    # o 5 V e o GND vêm do slot: o ERC precisa do marcador
        a = (292.1 + 25.4 * i, 146.05)
        e.fio(a, (a[0] + 7.62, a[1]))
        e.forca(n, a)
        e.forca("PWR_FLAG", (a[0] + 7.62, a[1]))
    if not h1:
        e.nota("Cartucho de 5 V: o VCC vem direto do slot", 284.48, 60.96)
    e.grava(hw / "dumper.kicad_sch", f"Adaptador {p['nome']} para o slot {p.get('slot', 'SNES')}", p["data"], [" ".join(p["credito"])], p.get("versao", "v1.1"))


def bloco_h1(e):
    """U1 no esquema e as notas do bloco de 3,3 V; devolve as outras peças: [(lib, ref, valor, footprint, x, rede de cima, descrição)]"""
    y = 76.2
    u = e.peca("adaptadores:MCP1700_TO92", "U1", "MCP1700-3302E/TO", "Package_TO_SOT_THT:TO-92", 317.5, y, "LDO de 3,3 V, 250 mA, TO-92", (-5.08, -8.0))
    e.rede("+5V", u["2"], -1)
    e.rede("GND", u["1"], -1)
    e.rede("+3V3", u["3"], 1)
    e.nota("Bloco de 3,3 V (H1): o cartucho nunca ve o 5 V do slot no VCC", 284.48, 60.96)
    e.nota("Os sinais do Mega continuam em 5 V, sem resistores em serie (D140, D290)", 284.48, 64.77, 1.5)
    return (("Device:C", "C1", "1u", FP_C1U, 292.1, "+5V", "Entrada do U1 (ceramico)"), ("Device:C", "C2", "1u", FP_C1U, 317.5, "+3V3", "Saida do U1 (ceramico)"),
            ("Device:C", "C3", "100n", FP_C100, 342.9, "+3V3", "Desacoplamento junto ao conector"),
            ("Device:R", "R1", "220R", FP_R, 368.3, "+3V3", "Grampo: absorve a corrente que os sinais de 5 V injetam no 3,3 V (D290)"))


# ---------------------------------------------------------------- PCB
def netlist(sch):
    with tempfile.TemporaryDirectory() as t:
        o = Path(t) / "n.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(o), str(sch)], check=True, capture_output=True)
        r = ET.parse(o).getroot()
    # nas redes de pino solto a barra do nome do pino vem crua no XML e o PCB a guarda como {slash}
    nome = lambda n: n.replace("/", "{slash}") if n.startswith("unconnected-(") else n  # noqa: E731
    nets = {(x.get("ref"), x.get("pin")): nome(n.get("name")) for n in r.find("nets") for x in n.findall("node")}
    comps = {c.get("ref"): (c.findtext("value"), c.findtext("footprint"), c.findtext("tstamps"), c.findtext("description") or "") for c in r.iter("comp")}
    return nets, comps


def pcb(chave, hw):
    import pcbnew
    p = PLACAS[chave]
    nets, comps = netlist(hw / "dumper.kicad_sch")
    arq = str(hw / "dumper.kicad_pcb")
    b = pcbnew.NewBoard(arq)
    ox, oy = 100.0, 150.0                                     # canto de baixo à esquerda da placa na folha

    def V(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(ox + x), pcbnew.FromMM(oy - y))
    b.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.2))
    tb = b.GetTitleBlock()
    tb.SetTitle(f"Adaptador {p['nome']} para o slot {p.get('slot', 'SNES')}")
    tb.SetRevision(p.get("versao", "v1.1"))
    tb.SetDate(p["data"])
    for n in sorted(set(nets.values())):
        b.Add(pcbnew.NETINFO_ITEM(b, n))
    lugar = {"J1": (p["borda_x"], 0, 0), **p["pecas"]}
    assert set(lugar) == set(comps), (set(lugar), set(comps))
    for ref, (valor, fpid, ts, descr) in comps.items():
        lib, nome = fpid.split(":")
        pasta = LIB / "adaptadores.pretty" if lib == "adaptadores" else KICAD / f"footprints/{lib}.pretty"
        fp = pcbnew.FootprintLoad(str(pasta), nome)
        fp.SetFPID(pcbnew.LIB_ID(lib, nome))
        fp.SetReference(ref)
        fp.SetValue(valor)
        fp.SetPath(pcbnew.KIID_PATH("/" + ts.strip("/")))
        for campo in fp.GetFields():
            if campo.GetName() == "Description":
                campo.SetText(descr)
        x, y, rot = lugar[ref]
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            if pad.GetNumber():
                pad.SetNet(b.FindNet(nets[(ref, pad.GetNumber())]))
        fp.Value().SetVisible(False)
        if ref in p["refs"]:
            r = fp.Reference()
            r.SetPosition(V(*p["refs"][ref]))
            r.SetTextAngleDegrees(0)
        else:
            fp.Reference().SetVisible(False)
        b.Add(fp)

    def seg(a, c):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(V(*a))
        s.SetEnd(V(*c))
        s.SetWidth(pcbnew.FromMM(0.1))
        b.Add(s)
    larg, alt = p["placa"]
    meia = {46: 29.75, 62: 45.0, "MD": 41.75}[p["borda"]]
    topo = [(0, alt), (larg, alt)]
    if "pescoco" in p:                                        # (x0, x1, y do ombro): a parte de cima mais estreita, para o cartucho
        x0, x1, yo = p["pescoco"]
        topo = [(0, yo), (x0, yo), (x0, alt), (x1, alt), (x1, yo), (larg, yo)]
    ombro = [(p["borda_x"] - meia, 10.5), (0, 10.5), *topo, (larg, 10.5), (p["borda_x"] + meia, 10.5)]
    for a, c in zip(ombro, ombro[1:]):
        if a != c:                                            # com 62 dedos a língua tem a largura da placa
            seg(a, c)

    def txt(t, x, y, h, verso=False):
        d = pcbnew.PCB_TEXT(b)
        d.SetText(t)
        d.SetLayer(pcbnew.B_SilkS if verso else pcbnew.F_SilkS)
        d.SetPosition(V(x, y))
        d.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h)))
        d.SetTextThickness(pcbnew.FromMM(h * 0.15))
        d.SetMirrored(verso)
        b.Add(d)
    for face, t, x, y, h in p["textos"]:
        txt(t, x, y, h, face == "B")
    for t, y, h in p["verso"]:
        txt(t, larg / 2, y, h, True)
    for i, t in enumerate(p["credito"]):
        txt(t, larg / 2, p["y_credito"] - 1.9 * i, 1.1, True)
    pcbnew.SaveBoard(arq, b)


def projeto(hw, forca=0.8):
    """As regras da JLCPCB são as das placas (boards/nes); aqui o GND também é da classe Power."""
    d = json.loads((ROOT / "boards/nes/hardware-v1.0/dumper.kicad_pro").read_text(encoding="utf-8"))
    d["board"]["design_settings"]["rules"]["min_copper_edge_clearance"] = 0.3      # os dedos ficam a 0,425 mm da borda, como no v1.0
    d["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": n} for n in ("+5V", "+3V3", "GND")]
    # passo de 0,8 mm (Pokémon Mini): 0,8 mm de trilha não sai do pad; roteia fino e o widen_power.py alarga até onde cabe
    next(c for c in d["net_settings"]["classes"] if c["name"] == "Power")["track_width"] = forca
    (hw / "dumper.kicad_pro").write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    for arq, tipo, ext, o in (("fp-lib-table", "fp_lib_table", "pretty", "Footprints"), ("sym-lib-table", "sym_lib_table", "kicad_sym", "Simbolos")):
        (hw / arq).write_text(f'({tipo}\n  (version 7)\n  (lib (name "adaptadores")(type "KiCad")(uri "${{KIPRJMOD}}/../../_lib/adaptadores.{ext}")(options "")'
                              f'(descr "{o} dos adaptadores (bordas do slot SNES e conectores)"))\n)\n', encoding="utf-8")


def main():
    chave = sys.argv[1]
    hw = ROOT / "adaptadores" / chave / PLACAS[chave].get("versao", "v1.1")
    hw.mkdir(parents=True, exist_ok=True)
    forca = PLACAS[chave].get("forca", 0.8)
    projeto(hw, forca)
    esquematico(chave, hw)
    pcb(chave, hw)
    projeto(hw, forca)                                               # o pcbnew regrava o .kicad_pro ao salvar
    print(hw.relative_to(ROOT))


if __name__ == "__main__":
    main()
