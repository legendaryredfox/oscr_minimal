#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere a tabela do adaptador do Casio Loopy (docs/planos/adaptadores.md#adaptador-loopy, D274) contra
1. o quadro "Cartridge Pinout" (90 pinos) no começo de firmware/oscr/src/cores/CasioLoopy.cpp;
2. o código do mesmo núcleo: `setAddress` (A0 a A21), `getWord` (D0 a D15), os pinos de controle e o remapeamento do fork (D5 no PL5, D7 no PL4);
3. o pinmap do slot SNES (pino do slot -> net e porta AVR);
4. o esquemático do adaptador oficial do OSCR (vendor/oscr/legacy/hardware/loopy_adapter, que encaixa nos headers J1/J2 da HW5), pela netlist
   exportada com o kicad-cli: cada pino do cartucho tem que cair na mesma porta AVR, menos D5 e D7 (D40/PG1 e D41/PG0 lá).
`--tabela` imprime as linhas da tabela. Sai com 1 se algo divergir."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao_doc  # noqa: E402
from check_adaptador_ngp import snes_pins  # noqa: E402

DOC = secao_doc("loopy")
CORE = ROOT / "firmware/oscr/src/cores/CasioLoopy.cpp"
OFICIAL = ROOT / "vendor/oscr/legacy/hardware/loopy_adapter/loopy_adapter.kicad_sch"
REMAP = {"D5": ("PG1", "PL5"), "D7": ("PG0", "PL4")}      # sinal: (porta do upstream, porta do fork)
POWER = {"+5V": {1, 14, 29, 57, 89}, "GND": {13, 45, 47, 75}}


def core_pinout(text: str) -> dict[int, str]:
    out: dict[int, str] = {}
    for line in text.splitlines():
        m = re.match(r"\s*//\s+(\S*)\s*-\|\s*(\d+)\s+(\d+)\s*\|-\s*(\S*)\s*$", line)
        if m:
            out[int(m.group(2))] = m.group(1)
            out[int(m.group(3))] = m.group(4)
    return out


def core_ports(text: str, net_port: dict[str, str]) -> dict[str, str]:
    """Sinal do cartucho -> porta AVR, lido do código do núcleo (com o remapeamento do fork)."""
    out: dict[str, str] = {}
    body = text[text.index("void setAddress(uint32_t A)"):text.index("uint16_t getWord()")]
    for reg in ("PORTK", "PORTA", "PORTC"):
        blk = body[body.index(reg + " ="):]
        blk = blk[:blk.index(";")]
        for m in re.finditer(r"bitRead\(A, (\d+)\)\)?(?:\s*<<\s*(\d+))?", blk):
            out[f"A{m.group(1)}"] = f"P{reg[-1]}{m.group(2) or 0}"
    for m in re.finditer(r"digitalWrite\((\d+), bitRead\(A, (\d+)\)\)", body):
        out[f"A{m.group(2)}"] = net_port[f"D{m.group(1)}"]
    word = text[text.index("uint16_t getWord()"):text.index("uint8_t getByte()")]
    for m in re.finditer(r"bitRead\(PIN([A-L]), (\d+)\)\)?(?:\s*<<\s*(\d+))?", word):
        out[f"D{m.group(3) or 0}"] = f"P{m.group(1)}{m.group(2)}"
    fork = text[text.index("# if OSCR_DUMPER   // fork oscr_minimal (D274): o PG1"):]
    fork = fork[:fork.index("# else")]
    for sig, bit in (("D5", 5), ("D7", 7)):
        assert f"LOOPY_{sig}_IN << {bit}" in word
        m = re.search(rf"#\s+define LOOPY_{sig}_IN bitRead\(PIN([A-L]), (\d)\)", fork)
        out[sig] = f"P{m.group(1)}{m.group(2)}"
    for sig, name in (("ROMCE", "LOOPY_ROMCE"), ("OE", "LOOPY_OE"), ("RAMWE", "LOOPY_RAMWE"), ("RAMCS1", "LOOPY_RAMCS1"), ("RESET", "LOOPY_RESET")):
        m = re.search(rf"constexpr int const {name} = (A?\d+);", text)
        v = m.group(1)
        out[sig] = net_port[v if v.startswith("A") else f"D{v}"]
    return out


def expected_rows() -> tuple[list[tuple[str, int, str, int]], list[str]]:
    errs: list[str] = []
    text = CORE.read_text(encoding="utf-8")
    pins = snes_pins()
    net_port = {net: port for net, port in pins.values() if port.startswith("P")}
    port_slot = {port: slot for slot, (net, port) in pins.items() if port.startswith("P")}
    cp = core_pinout(text)
    if sorted(cp) != list(range(1, 91)):
        errs.append(f"quadro do núcleo com {len(cp)} pinos (esperado 90)")
    sig_pin = {s: p for p, s in cp.items() if s}
    ports = core_ports(text, net_port)
    rows = []
    for sig in [f"A{i}" for i in range(22)] + [f"D{i}" for i in range(16)] + ["ROMCE", "OE", "RAMWE", "RAMCS1", "RESET"]:
        if sig not in ports or sig not in sig_pin:
            errs.append(f"{sig}: sem porta no código ou sem pino no quadro do núcleo")
            continue
        port = ports[sig]
        if port not in port_slot:
            errs.append(f"{sig}: a porta {port} não chega ao slot SNES")
            continue
        rows.append((sig, port_slot[port], port, sig_pin[sig]))
    clk = [s for s, (net, _) in pins.items() if net.startswith("CLK2")]
    rows.append(("CLK", clk[0], "CLK2 (Si5351)", sig_pin["CLK"]))
    for name, want in POWER.items():
        got = {p for p, s in cp.items() if s == name}
        if got != want:
            errs.append(f"{name} no quadro do núcleo: {sorted(got)} (esperado {sorted(want)})")
    if len({r[1] for r in rows}) != len(rows):
        errs.append("dois sinais no mesmo pino do slot SNES")
    return rows, errs


def oficial(rows: list[tuple[str, int, str, int]]) -> list[str]:
    errs: list[str] = []
    cli = shutil.which("kicad-cli")
    if not cli:
        print("aviso: kicad-cli ausente, esquemático oficial não conferido")
        return errs
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "loopy.xml"
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", str(out), str(OFICIAL)], check=True, capture_output=True)
        root = ET.parse(out).getroot()
    nets = {}
    for n in root.iter("net"):
        for node in n.iter("node"):
            if node.get("ref") == "J3":
                nets[int(node.get("pin"))] = n.get("name")
    net_port = {net: port for net, port in snes_pins().values() if port.startswith("P")}
    net_port.update({"D40": "PG1", "D41": "PG0"})            # não chegam ao slot SNES (vão ao PIC); só o adaptador oficial os usa
    by_pin = {r[3]: r for r in rows}
    for pin, net in sorted(nets.items()):
        if net in ("+5V", "GND"):
            if pin not in POWER[net]:
                errs.append(f"oficial: {net} no pino {pin} do cartucho")
            continue
        if net.startswith("unconnected"):
            if pin in by_pin:
                errs.append(f"oficial: pino {pin} ({by_pin[pin][0]}) sem ligação lá")
            continue
        r = by_pin.get(pin)
        if r is None:
            errs.append(f"oficial: pino {pin} do cartucho ligado a {net} lá e sem linha aqui")
            continue
        if net.startswith("CLK"):
            if not r[2].startswith(net):
                errs.append(f"oficial: {r[0]} em {net} lá e {r[2]} aqui")
            continue
        want = net_port.get(net)
        if r[0] in REMAP:
            if want != REMAP[r[0]][0] or r[2] != REMAP[r[0]][1]:
                errs.append(f"oficial: {r[0]} em {want} lá e {r[2]} aqui (esperado {REMAP[r[0]]})")
        elif want != r[2]:
            errs.append(f"oficial: {r[0]} (pino {pin}) em {net}/{want} lá e {r[2]} aqui")
    if len([p for p, n in nets.items() if not n.startswith("unconnected") and n not in ("+5V", "GND")]) != len(rows):
        errs.append("oficial: número de sinais diferente da tabela")
    return errs


def main() -> int:
    rows, errs = expected_rows()
    if "--tabela" in sys.argv:
        for sig, slot, port, pin in rows:
            print(f"| {sig} | {slot} | {port} | {pin} |")
        return 0
    doc = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([A-Z0-9]+) \| (\d+) \| ([^|]+?) \| (\d+) \|$", line)
        if m:
            doc.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4))))
    if doc != rows:
        errs.append(f"tabela do documento ({len(doc)} linhas) diferente da esperada ({len(rows)}): {set(doc) ^ set(rows)}")
    errs += oficial(rows)
    for e in errs:
        print("ERRO", e)
    print("adaptador Casio Loopy:", "divergências" if errs else f"ok ({len(rows)} linhas; adaptador oficial conferido, D5 e D7 no PL5 e no PL4)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
