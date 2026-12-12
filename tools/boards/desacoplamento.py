#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Capacitores de desacoplamento das placas (D294): aproxima do LD1117 os capacitores dele, põe 100 nF junto dos pinos de VCC dos slots que
estavam longe de um capacitor, 10 uF depois do fusível e a alimentação dos cartuchos na classe Power (0,8 mm).

Muda o projeto no lugar (esquemático, PCB, .kicad_pro e d138.json), apaga trilhas e zonas e para. A posição de cada capacitor é procurada: a mais
perto do pino-alvo que não encoste em peça, furo, texto do silk, borda ou na área do USB-B do Mega (K-5); o eletrolítico fica também a pelo
menos 5,5 mm dos slots. Roda uma vez só por versão. Depois:
  tools/boards/desacoplamento.sh <placa> <versão>      (Freerouting, zonas, costura de GND e verificação)
Uso: /usr/bin/python3 tools/boards/desacoplamento.py <placa> <versão>"""
import json
import math
import re
import sys
import uuid
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import check_usb_mega as usb  # noqa: E402

CAP = "/usr/share/kicad/footprints/Capacitor_THT.pretty"
DATA = "2026-12-11"
CERAMICO, ELETROLITICO = "C_Disc_D5.0mm_W2.5mm_P5.00mm", "CP_Radial_D5.0mm_P2.00mm"
VALOR = {"100n": CERAMICO, "10u/16V": ELETROLITICO}
B, E = "100n", "10u/16V"
# (novos, movidos): peça -> (valor, pino-alvo) e peça -> pino-alvo. A rede do capacitor é a do pino-alvo.
MUDANCAS = {
    ("16_and_8_bits", "v1.0"): ({"C10": (B, "FC1.31"), "C11": (B, "MD1.A31"), "C12": (E, "SNES1.27")}, {}),
    ("16_and_8_bits", "v1.1"): ({"C12": (B, "FC1.31"), "C13": (B, "MD1.A31"), "C14": (E, "SNES1.27")}, {"C11": "U4.2", "C10": "U4.3"}),
    ("16_bits", "v1.0"): ({"C7": (E, "SNES1.27")}, {}),
    ("16_bits", "v1.3"): ({"C9": (E, "SNES1.27")}, {"C8": "U3.2", "C7": "U3.3"}),
    ("8_bits", "v1.0"): ({"C5": (B, "FC1.31"), "C6": (B, "SMS1.35"), "C7": (E, "NES1.36")}, {}),
    ("8_bits", "v1.1"): ({"C7": (B, "FC1.31"), "C8": (B, "SMS1.35")}, {"C6": "U2.2", "C5": "U2.3"}),
    ("completa", "v1.0"): ({"C12": (B, "FC1.31"), "C13": (B, "MD1.A31"), "C14": (B, "SMS1.35"), "C15": (B, "N64_1.9"), "C16": (B, "N64_1.42"),
                            "C17": (E, "SNES1.27")}, {}),
    ("completa", "v1.1"): ({"C14": (B, "FC1.31"), "C15": (B, "MD1.A31"), "C16": (B, "SMS1.35"), "C17": (B, "N64_1.9"), "C18": (B, "N64_1.42"),
                            "C19": (E, "SNES1.27")}, {"C13": "U4.2", "C12": "U4.3"}),
    ("famicom", "v1.0"): ({"C3": (B, "FC1.31"), "C4": (E, "FC1.30")}, {}),
    ("famicom", "v1.1"): ({"C5": (B, "FC1.31")}, {"C4": "U1.2", "C3": "U1.3"}),
    ("famicom_nes", "v1.0"): ({"C4": (B, "FC1.31"), "C5": (E, "NES1.36")}, {}),
    ("famicom_nes", "v1.1"): ({"C6": (B, "FC1.31")}, {"C5": "U2.2", "C4": "U2.3"}),
    ("gb_gba", "v1.0"): ({"C5": (E, "U1.2")}, {"C4": "GBA1.1", "C3": "U1.3", "C2": "U1.2"}),
    ("megadrive", "v1.0"): ({"C5": (E, "MD1.A2")}, {}),
    ("megadrive", "v1.1"): ({}, {"C6": "U1.2", "C5": "U1.3"}),
    ("megadrive_sms", "v1.0"): ({"C6": (B, "SMS1.35"), "C7": (E, "MD1.A2")}, {}),
    ("megadrive_sms", "v1.1"): ({"C8": (B, "SMS1.35")}, {"C7": "U1.2", "C6": "U1.3"}),
    ("n64", "v1.0"): ({"C5": (E, "U2.2"), "C6": (B, "N64_1.42")}, {}),
    ("nes", "v1.0"): ({"C3": (E, "NES1.36")}, {}),
    ("nes", "v1.1"): ({}, {"C4": "U2.2", "C3": "U2.3"}),
    ("snes", "v1.0"): ({"C4": (E, "SNES1.27")}, {}),
}
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
PLACA = VER = HW = None


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def _uuid(nome):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"oscr_minimal/{PLACA}/{VER}/desacoplamento/{nome}"))


def caixa(bb, folga=0.0):
    return (tomm(bb.GetLeft()) - folga, tomm(bb.GetTop()) - folga, tomm(bb.GetRight()) + folga, tomm(bb.GetBottom()) + folga)


def toca(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ---------- esquemático ----------
def copia(bloco, x, y, de, para, troca=()):
    """Cópia de um símbolo do esquemático na posição (x, y), com referência e UUIDs novos."""
    x0, y0 = (float(v) for v in re.search(r"\(at ([\d.-]+) ([\d.-]+)", bloco).groups())
    b = re.sub(r"\(at ([\d.-]+) ([\d.-]+)", lambda m: f"(at {round(float(m[1]) + x - x0, 2):g} {round(float(m[2]) + y - y0, 2):g}", bloco)
    n = iter(range(1000))
    b = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{_uuid(para + "/" + str(next(n)))}")', b)
    for a, c in ((f'"{de}"', f'"{para}"'), *troca):
        assert a in b, (a, para)
        b = b.replace(a, c)
    return b


def esquematico(novos):
    """novos: ref -> (valor, rede)."""
    arq = HW / "dumper.kicad_sch"
    itens = re.split(r"(?m)^(?=\t\()", arq.read_text(encoding="utf-8"))
    simb, aliment = {}, {}
    pontos = []
    for i in itens:
        if i.startswith("\t(lib_symbols"):
            continue
        pontos += [(float(a), float(b)) for a, b in re.findall(r"\((?:at|xy) ([\d.-]+) ([\d.-]+)", i)]
        if i.startswith("\t(symbol") and (m := re.search(r'\(property "Reference" "([^"]+)"', i)):
            simb[m[1]] = i
            at = re.search(r"\(at [\d.-]+ [\d.-]+ (\d+)\)", i)
            if '(lib_id "power:' in i and at[1] == "0":
                aliment.setdefault(re.search(r'\(property "Value" "([^"]+)"', i)[1], m[1])
    ceramico = next(r for r, i in simb.items() if re.match(r"C\d", r) and '"100n"' in i and '"Device:C"' in i)
    x, y, acrescenta = 39.37, 360.68, []
    for k, (ref, (valor, rede)) in enumerate(novos.items()):
        while any(abs(px - x) < 11 and abs(py - y) < 10 for px, py in pontos):
            x += 15.24
        base, troca = (ceramico, []) if valor == B else ("C1", [('"470u/16V"', f'"{valor}"'), ("CP_Radial_D8.0mm_P3.50mm", ELETROLITICO)])
        acrescenta.append(copia(simb[base], x, y, base, ref, troca))
        for n, (net, yy) in enumerate(((rede, y - 3.81), ("GND", y + 3.81))):
            acrescenta.append(copia(simb[aliment[net]], x, yy, aliment[net], f"#PWR8{k}{n}"))
        x += 15.24
    fim = next(n for n, i in enumerate(itens) if i.startswith("\t(sheet_instances"))
    arq.write_text("".join(itens[:fim] + acrescenta + itens[fim:]), encoding="utf-8")


# ---------- PCB ----------
class Lugar:
    def __init__(self, b):
        self.b = b
        self.borda = caixa(b.GetBoardEdgesBoundingBox(), -0.6)
        a1 = b.FindFootprintByReference("A1")
        ox, oy = tomm(a1.GetX()), tomm(a1.GetY())
        x0, x1, y0, y1 = usb.USB_B
        self.usb = (ox + x0 - 1.2, oy - y1 - 1.2, ox + x1 + 1.2, oy - y0 + 1.2)

    def obstaculos(self, fora, textos=True):
        out = []
        for f in self.b.GetFootprints():
            if f.GetReference() in fora:
                continue
            c = f.GetCourtyard(pcbnew.F_CrtYd)
            if c.OutlineCount():
                out.append(caixa(c.BBox(), 0.1))
                out += [caixa(p.GetBoundingBox(), 0.3) for p in f.Pads()]
            else:
                out += [caixa(p.GetBoundingBox(), 0.4) for p in f.Pads()]
            if textos:
                out += [caixa(t.GetBoundingBox(), 0.1) for t in list(f.GetFields()) + list(f.GraphicalItems())
                        if t.GetClass() in ("PCB_FIELD", "PCB_TEXT") and t.IsOnLayer(pcbnew.F_SilkS) and t.IsVisible()]
        out += [caixa(d.GetBoundingBox(), 0.1) for d in self.b.GetDrawings() if d.IsOnLayer(pcbnew.F_SilkS) and d.GetClass() != "PCB_SHAPE"]
        return out

    def procura(self, f, alvo, fora):
        """Melhor posição de f: pad 1 junto do pino-alvo, pad 2 junto de um GND da mesma peça do alvo."""
        obst = self.obstaculos(fora | {f.GetReference()})
        peca = alvo.GetParentFootprint()
        ax, ay = tomm(alvo.GetX()), tomm(alvo.GetY())
        if f.GetValue() == E:              # 11 mm de altura: fora da faixa da carcaça do cartucho, que passa da largura do slot
            obst += [caixa(s.GetCourtyard(pcbnew.F_CrtYd).BBox(), 5.5) for s in self.b.GetFootprints()
                     if str(s.GetFPID().GetLibItemName()).endswith("_Slot") and s.GetReference() != "GBA1"]
        gnds = [(tomm(p.GetX()), tomm(p.GetY())) for p in peca.Pads() if p.GetNetname() in ("GND", "/GND")]
        melhor = None
        for rot in (0, 90, 180, 270):
            f.SetOrientationDegrees(rot)
            f.SetPosition(V(0, 0))
            f.BuildCourtyardCaches()
            cx = caixa(f.GetCourtyard(pcbnew.F_CrtYd).BBox())
            p1, p2 = ((tomm(f.FindPadByNumber(n).GetX()), tomm(f.FindPadByNumber(n).GetY())) for n in "12")
            for ix in range(-160, 161):
                for iy in range(-160, 161):
                    x, y = round((ax + ix * 0.25) * 4) / 4, round((ay + iy * 0.25) * 4) / 4
                    d1 = math.dist((x + p1[0], y + p1[1]), (ax, ay))
                    d2 = min((math.dist((x + p2[0], y + p2[1]), g) for g in gnds), default=0)
                    nota = d1 + 0.25 * d2
                    if melhor and nota >= melhor[0]:
                        continue
                    c = (cx[0] + x, cx[1] + y, cx[2] + x, cx[3] + y)
                    if c[0] < self.borda[0] or c[1] < self.borda[1] or c[2] > self.borda[2] or c[3] > self.borda[3]:
                        continue
                    if any(toca(c, o) for o in obst):
                        continue
                    if any(toca((px + x - .9, py + y - .9, px + x + .9, py + y + .9), self.usb) for px, py in (p1, p2)):
                        continue
                    melhor = (nota, x, y, rot, d1)
        if not melhor:
            raise SystemExit(f"{f.GetReference()}: não há lugar a 40 mm do alvo")
        _, x, y, rot, d1 = melhor
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(x, y))
        f.BuildCourtyardCaches()
        print(f"  {f.GetReference()} em ({x}; {y}) rot {rot}: {d1:.1f} mm de {peca.GetReference()}.{alvo.GetNumber()}")

    def referencia(self, f):
        """Texto da referência no silk: acima, abaixo ou ao lado do capacitor, sem encostar em nada."""
        t = f.Reference()
        t.SetVisible(True)
        t.SetTextAngleDegrees(0)
        t.SetKeepUpright(False)
        obst = self.obstaculos({f.GetReference()})
        c = caixa(f.GetCourtyard(pcbnew.F_CrtYd).BBox())
        mx, my = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        tb = caixa(t.GetBoundingBox())
        w, h = tb[2] - tb[0], tb[3] - tb[1]
        cand = []
        for passo in (0, 0.5, 1.0, 1.5):
            for dx in (0, 1.5, -1.5, 2.5, -2.5):
                cand += [(mx + dx, c[1] - h / 2 - 0.1 - passo), (mx + dx, c[3] + h / 2 + 0.1 + passo)]
            for dy in (0, 1, -1):
                cand += [(c[0] - w / 2 - 0.2 - passo, my + dy), (c[2] + w / 2 + 0.2 + passo, my + dy)]
        for x, y in cand:
            t.SetPosition(V(x, y))
            q = caixa(t.GetBoundingBox())
            if q[0] > self.borda[0] and q[1] > self.borda[1] and q[2] < self.borda[2] and q[3] < self.borda[3] and not any(toca(q, o) for o in obst):
                return
        print(f"  aviso: {f.GetReference()} sem lugar livre para a referência")


def placa(novos, movidos):
    arq = str(HW / "dumper.kicad_pcb")
    b = pcbnew.LoadBoard(arq)
    for t in list(b.GetTracks()):
        b.RemoveNative(t)
    for z in list(b.Zones()):
        b.RemoveNative(z)
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and re.search(r"v\.? ?\d\.\d\s+20\d\d-\d\d-\d\d", d.GetText()):
            d.SetText(re.sub(r"20\d\d-\d\d-\d\d", DATA, d.GetText()))
    sch = (HW / "dumper.kicad_sch").read_text(encoding="utf-8")
    lugar = Lugar(b)
    fora = set(movidos)                    # quem ainda vai sair do lugar não atrapalha

    def pino(nome):
        r, n = nome.split(".")
        return b.FindFootprintByReference(r).FindPadByNumber(n)

    feitos = []
    for ref, alvo in movidos.items():
        f = b.FindFootprintByReference(ref)
        assert f.FindPadByNumber("1").GetNetname() == pino(alvo).GetNetname(), (ref, alvo)
        lugar.procura(f, pino(alvo), fora)
        fora.discard(ref)
        feitos.append(f)
    for ref, (valor, alvo) in novos.items():
        f = pcbnew.FootprintLoad(CAP, VALOR[valor])
        f.SetFPIDAsString(f"Capacitor_THT:{VALOR[valor]}")
        f.SetReference(ref)
        f.SetValue(valor)
        f.Value().SetVisible(False)
        assert _uuid(ref + "/0") in sch
        f.SetPath(pcbnew.KIID_PATH("/" + _uuid(ref + "/0")))
        b.Add(f)
        f.FindPadByNumber("1").SetNet(pino(alvo).GetNet())
        f.FindPadByNumber("2").SetNet(b.FindNet("GND") or b.FindNet("/GND"))
        lugar.procura(f, pino(alvo), fora)
        feitos.append(f)
    for f in feitos:
        lugar.referencia(f)
    pcbnew.SaveBoard(arq, b)


def main():
    global PLACA, VER, HW
    PLACA, VER = sys.argv[1:3]
    HW = ROOT / f"boards/{PLACA}/hardware-{VER}"
    novos, movidos = MUDANCAS[PLACA, VER]
    if novos and any(f'"Reference" "{r}"' in (HW / "dumper.kicad_sch").read_text(encoding="utf-8") for r in novos):
        raise SystemExit(f"{HW}: já feito")
    b = pcbnew.LoadBoard(str(HW / "dumper.kicad_pcb"))
    redes = {r: (v, b.FindFootprintByReference(a.split(".")[0]).FindPadByNumber(a.split(".")[1]).GetNetname()) for r, (v, a) in novos.items()}
    print(PLACA, VER)
    if novos:
        esquematico(redes)
    placa(novos, movidos)
    pro = HW / "dumper.kicad_pro"
    proj = json.loads(pro.read_text())
    ns = proj["net_settings"]
    tem = {p["pattern"] for p in ns["netclass_patterns"]}
    ns["netclass_patterns"] += [{"netclass": "Power", "pattern": p} for p in ("+5V_CART", "VCC_CART") if p not in tem]
    next(c for c in ns["classes"] if c["name"] == "Power")["track_width"] = 0.8
    pro.write_text(json.dumps(proj, indent=2) + "\n")
    man = HW / "d138.json"
    if man.exists() and novos:
        d = json.loads(man.read_text())
        d["novos"] += sorted(novos)
        man.write_text(json.dumps(d, indent=1) + "\n")


if __name__ == "__main__":
    main()
