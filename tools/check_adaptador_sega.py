#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere as tabelas dos adaptadores de Game Gear e de Mark III (docs/planos/adaptadores.md#adaptador-gg e #adaptador-sms, D302):
1. cada pino do slot cai na porta AVR que a tabela diz (boards/megadrive_sms/docs/pinmap.md, slots Mega Drive e Master System);
2. essa porta é a que o núcleo SMS.cpp usa no modo daquele adaptador (Retrode, ou Raphnet/Retron);
3. o pino do cartucho leva aquele sinal na pinagem publicada pelo SMS Power (smspower.org/Development/CartridgeSlot);
4. no modo Retrode do fork, o PH3 acompanha o PH6 (o gg-JLCPCB_rev2_ une os dois no /CE);
5. com --gerbers: as ligações dos gerbers em adaptadores/ são exatamente as das tabelas (precisa do gerbonara e do shapely).
Sai com 1 se algo divergir, com 2 se faltar biblioteca para o --gerbers."""
from __future__ import annotations

import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao  # noqa: E402

PINMAP = ROOT / "boards/megadrive_sms/docs/pinmap.md"
CORE = ROOT / "firmware/oscr/src/cores/SMS.cpp"
# Pinagem publicada pelo SMS Power, na ordem dos pinos
GG = ("+34V VCC /WR A12 A7 A6 A5 A4 A3 A2 A1 A0 D0 D1 D2 GND GND GND D3 D4 D5 D6 D7 /CE A10 /RD /M0-7 A15 A11 A9 A8 A13 A14 /M8-B VCC /M1 /IORQ /RFSH "
      "/RESET CLK GND GG /TV TVR TVL").split()
MK3_A = [f"A{i}" for i in range(14)] + [f"D{i}" for i in range(8)]                # pinos pares (lado A)
MK3_B = "VCC /CSCN4 /CSRAM /M8-B /RD /WR nc nc nc /MREQ CONT nc nc nc nc nc nc A14 A15 nc GND GND".split()   # pinos ímpares (lado B)
PINOS_GG = {i + 1: s for i, s in enumerate(GG)}
PINOS_MK3 = {2 * i + 2: s for i, s in enumerate(MK3_A)} | {2 * i + 1: s for i, s in enumerate(MK3_B)}

RETRODE = {f"A{i}": f"PF{i}" if i < 8 else f"PK{i - 8}" for i in range(16)} | {f"D{i}": f"PA{i}" for i in range(8)} | {"/WR": "PL5", "/RD": "PL6"}
RETRON = ({f"A{i}": f"PF{i}" if i < 8 else f"PK{i - 8}" for i in range(15)} | {f"D{i}": f"PC{i}" for i in range(8)}
          | {"A15": "PH3", "/M0-7": "PH3", "/WR": "PH5", "/RD": "PH6", "/CE": "PL1", "/MREQ": "PL1", "/RESET": "PH0"})

# nome, seção, pino do slot é do Mega Drive?, portas do modo, pinos do cartucho, linhas esperadas
TABELAS = (("gg-JLCPCB_rev2_", "gg", True, RETRODE, PINOS_GG, 43), ("SMS-to-GG", "gg", False, RETRON, PINOS_GG, 47),
           ("MARK3toMD", "sms", True, RETRON, PINOS_MK3, 35))


def pinmap() -> dict[str, str]:
    """Pino do slot (A1..B32 do Mega Drive, 1..50 do Master System) -> porta AVR, VCC, GND ou '-'."""
    out = {}
    for line in PINMAP.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([AB]?\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
        if m:
            net, porta = m[3].strip(), m[4].strip()
            out[m[1]] = porta if porta != "-" else "VCC" if net.startswith("5V") else net if net == "GND" else "-"
    return out


def linhas(chave: str, md: bool) -> list[tuple[str, str, str, int]]:
    """Linhas `| sinal | pino do slot | porta | pino do cartucho |` da seção, só as do slot pedido. Pinos separados por vírgula: todos com todos."""
    um = r"[AB]\d+" if md else r"\d+"
    return [(m[1], s, m[3], int(c)) for m in re.finditer(rf"^\| ([A-Z0-9/-]+) \| ({um}(?:, {um})*) \| ([A-Z]+\d?) \| (\d+(?:, \d+)*) \|$", secao(chave), re.M)
            for s in m[2].split(", ") for c in m[4].split(", ")]


def confere_tabela(nome: str, rows, portas, pinos, pm, n: int) -> list[str]:
    errs = []
    if len(rows) != n:
        errs.append(f"{nome}: {len(rows)} linhas na tabela (esperado {n})")
    for sinal, slot, porta, pino in rows:
        if pm.get(slot) != porta:
            errs.append(f"{nome}: {sinal} no pino {slot}: a tabela diz {porta}, o pinmap diz {pm.get(slot)}")
        if pinos.get(pino) != sinal:
            errs.append(f"{nome}: o pino {pino} do cartucho é {pinos.get(pino)}, a tabela diz {sinal}")
        if nome.startswith("gg-") and sinal == "/CE":
            ok = {"PH3", "PH6"}                                   # os dois dedos unidos na placa
        elif sinal == "/TV" or (nome.startswith("gg-") and sinal == "/RESET"):     # inativos, presos ao 5 V na placa
            ok = {"VCC"}
        else:
            ok = {portas.get(sinal, sinal)}
        if porta not in ok:
            errs.append(f"{nome}: {sinal} em {porta}, o núcleo usa {sorted(ok)}")
    falta = {f"A{i}" for i in range(16)} | {f"D{i}" for i in range(8)} | {"VCC", "GND", "/RD", "/WR"}
    falta |= {"/MREQ"} if nome.startswith("MARK3") else {"/CE"}
    falta -= {r[0] for r in rows}
    if falta:
        errs.append(f"{nome}: faltam {sorted(falta)} na tabela")
    return errs


def confere_nucleo(texto: str) -> list[str]:
    errs = []
    for trecho in ("constexpr uint8_t RETRODE_CE = (1 << 6) | (1 << 3);", "tempByte = (adapterMode == SMSMode::GGRetrode) ? PINA : PINC;",
                   "PORTK = (myAddress >> 8) & 0xFF;", "PORTH = (PORTH & 0b11110111) | ((myAddress >> 12) & 0b00001000);"):
        if trecho not in texto:
            errs.append(f"SMS.cpp: não achei `{trecho}`")
    for trecho, n in (("PORTH |= RETRODE_CE;", 3), ("PORTH &= ~RETRODE_CE;", 2)):
        if texto.count(trecho) != n:
            errs.append(f"SMS.cpp: `{trecho}` aparece {texto.count(trecho)} vezes (esperado {n}): o PH3 tem que acompanhar o PH6")
    return errs


def ligacoes_gerber(ac) -> dict[str, set[tuple[str, int]]]:
    """Adaptador -> {(pino do slot, pino do cartucho)} tirado dos gerbers."""
    base, out = ROOT / "adaptadores", {}

    def juntar(dedos, conn):
        por_rede: dict = {}
        for pino, r in conn:
            por_rede.setdefault(r, set()).add(pino)
        return {(d, p) for d, r in dedos if r is not None for p in por_rede.get(r, ())}

    def md(x, face, x0):
        return f"{'B' if face == 'T' else 'A'}{round((x - x0) / 2.54) + 1}"

    pads = ac.ligacoes(base / "gg/v1.0/gg-JLCPCB_rev2_.zip")["pads"]
    out["gg-JLCPCB_rev2_"] = juntar([(md(x, f, 94.51), r) for f, x, y, w, h, r in pads if abs(h - 8) < .1],
                                    [(round((x - 106) / 1.27) + 1, r) for f, x, y, w, h, r in pads if abs(w - 1.52) < .02])
    pads = ac.ligacoes(base / "sms/v1.0/pedido/MARK3toMD_adapter_GERBER-pedido.zip")["pads"]
    conn = [(2 * round((x - 8.41) / 3.175) + (1 if f == "T" else 2), r) for f, x, y, w, h, r in pads if abs(y - 51) < .3 and h > 6]
    # R4 em ponte (indicação do autor): liga o B6 ao pino 19
    r4 = {("baixo" if y < 23 else "cima"): r for f, x, y, w, h, r in pads if f == "T" and abs(x - 14.8) < .3 and abs(w - 1.6) < .05 and abs(h - .9) < .05}
    conn += [(p, r4["cima"]) for p, r in list(conn) if r == r4["baixo"]]
    out["MARK3toMD"] = juntar([(md(x, f, 2.38), r) for f, x, y, w, h, r in pads if abs(y - 4.5) < .3 and abs(h - 6.5) < .1], conn)
    out["SMS-to-GG"] = juntar(*sms_to_gg(ac, base / "gg/v1.0/SMS-to-GG-AdapterGerber.zip"))
    return out


def sms_to_gg(ac, pacote: Path):
    """A placa tem 4 camadas e o `ligacoes` só lê duas: une os polígonos das quatro pelos furos metalizados."""
    from gerbonara import ExcellonFile, GerberFile, graphic_primitives as gp
    from gerbonara.utils import MM
    from shapely.geometry import Point
    from shapely.strtree import STRtree
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(pacote) as z:
        for n in z.namelist():
            (Path(tmp) / Path(n).name).write_bytes(z.read(n))
        abre = lambda s: Path(tmp) / f"SMS-to-GG-{s}"  # noqa: E731
        cam = {n: ac._camada(GerberFile.open(abre(a))) for n, a in (("T", "F_Cu.gtl"), ("1", "In1_Cu.g2"), ("2", "In2_Cu.g3"), ("B", "B_Cu.gbl"))}
        furos = [(p.x, p.y, p.r) for o in ExcellonFile.open(abre("PTH.drl")).objects for p in o.to_primitives(MM) if isinstance(p, gp.Circle)]
    pai: list[int] = []
    base, arv = {}, {}
    for n, (ilhas, _) in cam.items():
        base[n] = len(pai)
        pai += range(len(pai), len(pai) + len(ilhas))
        arv[n] = STRtree(ilhas)

    def raiz(i):
        while pai[i] != i:
            i = pai[i]
        return i

    def em(n, g):
        return [base[n] + int(i) for i in arv[n].query(g, predicate="intersects")]
    for x, y, r in furos:
        toca = [i for n in cam for i in em(n, Point(x, y).buffer(r * .9 + .05))]
        for a in toca[1:]:
            pai[raiz(a)] = raiz(toca[0])
    dedos, conn = [], []
    for n in "TB":
        for x, y, w, h in cam[n][1]:
            t = em(n, Point(x, y).buffer(.01))
            r = raiz(t[0]) if t else None
            if h > 7:                                              # dedos: o contato 1 fica à direita, os ímpares na face de baixo
                dedos.append((str(2 * (24 - round((x - 120.25) / 2.54)) + (2 if n == "T" else 1)), r))
            elif abs(w - 1.7) < .05 and (abs(y + 106.3) < .3 or abs(y + 101.2) < .3):
                conn.append((round((x - 122.72) / 1.27) + 1, r))
    return dedos, conn


def main() -> int:
    pm, errs, rows = pinmap(), confere_nucleo(CORE.read_text(encoding="utf-8")), {}
    for nome, chave, md, portas, pinos, n in TABELAS:
        rows[nome] = linhas(chave, md)
        errs += confere_tabela(nome, rows[nome], portas, pinos, pm, n)
    if "--gerbers" in sys.argv:
        try:
            import gerbonara  # noqa: F401
            import shapely  # noqa: F401
            import adaptador_conferencia as ac
        except ImportError as e:
            print(f"falta biblioteca: {e} (pip install gerbonara shapely)", file=sys.stderr)
            return 2
        for nome, lig in ligacoes_gerber(ac).items():
            # ligações a pinos do slot que as placas não usam (NC) não entram na tabela
            lig = {(s, p) for s, p in lig if pm.get(s, "-") != "-"}
            doc = {(r[1], r[3]) for r in rows[nome]}
            errs += [f"{nome}: o gerber liga {s} ao pino {p} e a tabela não tem" for s, p in sorted(lig - doc)]
            errs += [f"{nome}: a tabela liga {s} ao pino {p} e o gerber não" for s, p in sorted(doc - lig)]
    for e in errs:
        print("ERRO", e)
    print("adaptadores Sega (Game Gear e Mark III):", "divergências" if errs else f"ok ({', '.join(f'{k} {len(v)} linhas' for k, v in rows.items())}"
          f"{'; gerbers conferidos' if '--gerbers' in sys.argv else ''})")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
