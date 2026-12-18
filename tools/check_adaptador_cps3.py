#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Capcom CPS3 (docs/planos/adaptadores.md#adaptador-cps3, D280) contra
1. as portas que o núcleo firmware/oscr/src/cores/CPS3.cpp usa (comentários do `cartOn`, `enable64MSB`/`enable64LSB`, `busyCheck2x8`) e as de
   `Flash.cpp` (`readWord`, `writeWord`: PF, PK, PL, PC, PA, OE no PH1 e WE no PH4);
2. o pinmap do slot Mega Drive (pino do slot -> pino do Mega -> porta), em todas as placas que têm o slot;
3. as fileiras do adaptador da comunidade (herzmx/CPS3-OSCR-Adapter, esquemático lido uma vez; tabelas C e B abaixo).
Com --gerbers, também o pacote de pedido de adaptadores/cps3/v1.0/ (precisa do gerbonara e do shapely): cada dedo da borda chega só às posições das
fileiras que a tabela diz, A23 e RST_CPUC no GND, e os pinos "sem ligação" soltos.
Sai com 1 se algo divergir, com 2 se faltar biblioteca para o --gerbers."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402

DOC = secao_doc("cps3")
CORE = ROOT / "firmware/oscr/src/cores/CPS3.cpp"
FLASH = ROOT / "firmware/oscr/src/cores/Flash.cpp"

# Fileiras do herzmx (símbolos CART-SLOT-TOP-ROW e BOTOM-SLOT-ROW do CPS3-OSCR.kicad_sch, SHA-256 cc78457f…0bee61): pino do Mega -> posição.
TOP = {f"A{i}": i + 4 for i in range(16)} | {f"D{37 - i}": 20 + i for i in range(8)} | {"D17": 28, "D16": 29, "D6": 30, "D7": 31, "D8": 32, "D9": 33}
BOT = {"D5": 4, "D2": 5, "D40": 8, "D4": 9, "D15": 10, "D14": 11} | {f"D{22 + i}": 12 + i for i in range(8)} | {f"D{49 - i}": 20 + i for i in range(8)}
# Pino do Mega -> porta (ATmega2560).
MEGA = ({f"A{i}": f"PF{i}" for i in range(8)} | {f"A{i + 8}": f"PK{i}" for i in range(8)} | {f"D{49 - i}": f"PL{i}" for i in range(8)}
        | {f"D{37 - i}": f"PC{i}" for i in range(8)} | {f"D{22 + i}": f"PA{i}" for i in range(8)}
        | {"D17": "PH0", "D16": "PH1", "D6": "PH3", "D7": "PH4", "D8": "PH5", "D9": "PH6", "D5": "PE3", "D2": "PE4", "D4": "PG5", "D40": "PG1",
           "D15": "PJ0", "D14": "PJ1"})
CTRL = {"RST": "PH0", "OE": "PH1", "BYTE": "PH3", "WE": "PH4", "CKIO_CPU": "PH5", "CE_CART": "PH6", "CE64LSB": "PE3", "CE128": "PE4", "CE64MSB": "PG5"}


def expected_port(sig: str) -> str | None:
    if sig in CTRL:
        return CTRL[sig]
    m = re.fullmatch(r"([AD])(\d+)", sig)
    if not m:
        return None
    n = int(m.group(2))
    if m.group(1) == "D":
        return ("PC" if n < 8 else "PA") + str(n % 8) if n < 16 else None
    if n < 24:
        return ("PF", "PK", "PL")[n // 8] + str(n % 8)
    return {24: "PJ0", 25: "PJ1"}.get(n)


def md_slot(pinmap: Path) -> dict[str, tuple[str, str]]:
    """Porta -> (pino do slot, pino do Mega), da seção Mega Drive do pinmap."""
    text = pinmap.read_text(encoding="utf-8")
    i = text.index("## Mega Drive")
    j = text.find("\n## ", i + 5)
    out: dict[str, tuple[str, str]] = {}
    for m in re.finditer(r"^\| (\S+) \| \S+ \| (\S+) \| (P[A-L][0-7]) \|", text[i:j if j > 0 else len(text)], re.M):
        out[m.group(3)] = (m.group(1), m.group(2))
    return out


def confere_gerbers(rows) -> list[str]:
    import adaptador_conferencia as ac
    pads = ac.ligacoes(ROOT / "adaptadores/cps3/v1.0/pedido/cps3-v1.0-jlcpcb.zip")["pads"]
    dedos = {f: sorted((x, r) for g, x, y, w, h, r in pads if g == f and abs(w - 1.68) < .02 and abs(h - 8) < .05) for f in "TB"}
    rede = {f"{'B' if f == 'T' else 'A'}{i}": r for f in "TB" for i, (_, r) in enumerate(dedos[f], 1)}       # frente = B1 a B32
    furos = sorted({(round(y, 1), round(x, 2), r) for g, x, y, w, h, r in pads if g == "T" and abs(w - 1.7) < .02 and abs(h - 1.7) < .02})
    ys = sorted({y for y, _, _ in furos}, reverse=True)
    fil = {nome: {f"{nome}{i}": r for i, (_, _, r) in enumerate([p for p in furos if p[0] == y], 1)} for nome, y in zip("CB", ys)}
    if len(rede) != 64 or len(ys) != 2 or (len(fil["C"]), len(fil["B"])) != (38, 36) or abs(ys[0] - ys[1] - 22.86) > .1:
        return [f"gerber: {len(rede)} dedos e fileiras em {ys} (esperado 64 dedos e fileiras de 38 e 36 a 22,86 mm)"]
    # fileiras com prefixo "f": o B1 da fileira de baixo não é o B1 do slot
    quer = {frozenset({slot, f"f{row}{pos}"}) for _, _, _, row, pos, slot in rows}
    quer |= {frozenset({"A2", "A31", "fC1", "fB36"}), frozenset({"A1", "A18", "A32", "fC38", "fB1", "fB27", "fB8"})}
    tem: dict = {}
    for nome, r in [*rede.items(), *((f"f{k}", r) for d in fil.values() for k, r in d.items())]:
        tem.setdefault(r, set()).add(nome)
    tem = {frozenset(v) for v in tem.values() if len(v) > 1}
    txt = lambda c: ", ".join(sorted(c))  # noqa: E731
    return [f"gerber: falta a ligação {txt(c)}" for c in quer - tem] + [f"gerber: ligação a mais {txt(c)}" for c in tem - quer]


def main() -> int:
    errs: list[str] = []
    core = CORE.read_text(encoding="utf-8")
    flash = FLASH.read_text(encoding="utf-8")
    on = core[core.index("void cartOn()"):core.index("void cartOff()")]
    for want in ("//A0-A7\n    DDRF = 0xFF;", "//A8-A15\n    DDRK = 0xFF;", "//A16-A23\n    DDRL = 0xFF;", "//A24(PJ0), A25(PJ1)",
                 "// RST(PH0) OE(PH1) BYTE(PH3) WE(PH4) CKIO_CPU(PH5) CE/CER_CST(PH6)", "// CE64LSB(PE3) CE128(PE4)", "// RST_CPUC(PG1) CE64MSB(PG5)",
                 "// Setting RST_CPUC(PG1) LOW", "PORTE &= ~(1 << 4);", "PORTH &= ~(1 << 6);"):
        if want not in on:
            errs.append(f"o `cartOn` do núcleo não tem mais '{want}'")
    if core.count("PORTG |= (1 << 1)") != 0:
        errs.append("o núcleo agora sobe o RST_CPUC (PG1): o GND na placa de ligação não serve mais")
    for want in ("PORTF = myAddress & 0xFF;", "PORTK = (myAddress >> 8) & 0xFF;", "PORTL = (myAddress >> 16) & 0xFF;", "PORTA = (myData >> 8) & 0xFF;",
                 "// Setting OE(PH1) LOW", "// Switch WE(PH4) to LOW"):
        if want not in flash:
            errs.append(f"Flash.cpp não tem mais '{want}'")

    rows = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z][A-Z0-9_]*) \| ([AD]\d+) \| (P[A-L]\d) \| ([CB])(\d+) \| ([AB]\d+) \|$", line)
        if m:
            rows.append((m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5)), m.group(6)))
    if len(rows) != 50:
        errs.append(f"tabela com {len(rows)} linhas (esperado 50: A0 a A22, A24, A25, D0 a D15 e 9 de controle)")
    pinmaps = sorted(p for p in ROOT.glob("boards/*/docs/pinmap.md") if "## Mega Drive" in p.read_text(encoding="utf-8"))
    if not pinmaps:
        errs.append("nenhuma placa com slot Mega Drive")
    for sig, mega, port, row, pos, slot in rows:
        if expected_port(sig) != port:
            errs.append(f"{sig}: tabela diz {port}, o núcleo usa {expected_port(sig)}")
        if MEGA.get(mega) != port:
            errs.append(f"{sig}: o pino {mega} do Mega é {MEGA.get(mega)}, não {port}")
        if (TOP if row == "C" else BOT).get(mega) != pos:
            errs.append(f"{sig}: {mega} está na fileira {row} posição {(TOP if row == 'C' else BOT).get(mega)} do herzmx (tabela diz {pos})")
        for pm in pinmaps:
            got = md_slot(pm).get(port)
            if got != (slot, mega):
                errs.append(f"{sig}: {pm.relative_to(ROOT)} liga {port} a {got} (tabela diz {slot}, {mega})")
    if len({r[0] for r in rows}) != len(rows):
        errs.append("sinal repetido na tabela")
    for pm in pinmaps:
        md = md_slot(pm)
        for port in ("PL7", "PG1"):
            if port in md:
                errs.append(f"{pm.relative_to(ROOT)}: o slot Mega Drive agora tem {port}: ligar direto em vez de GND")
    text = DOC.read_text(encoding="utf-8")
    for want in ("`A23` (D42, PL7, fileira B 27): **GND**", "`RST_CPUC` (D40, PG1, fileira B 8): **GND**"):
        if want not in text:
            errs.append(f"o documento não diz mais '{want}'")
    if BOT.get("D42") != 27 or BOT.get("D40") != 8:
        errs.append("posições do A23 ou do RST_CPUC mudaram nas fileiras do herzmx")
    if "--gerbers" in sys.argv:
        try:
            errs += confere_gerbers(rows)
        except ImportError as e:
            print(f"falta biblioteca: {e} (pip install gerbonara shapely)", file=sys.stderr)
            return 2
    for e in errs:
        print("ERRO", e)
    print("adaptador CPS3:", "divergências" if errs else f"ok ({len(rows)} linhas em {len(pinmaps)} placas com slot Mega Drive; A23 e RST_CPUC no GND"
          f"{'; gerbers conferidos' if '--gerbers' in sys.argv else ''})")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
