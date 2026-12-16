# snes — só SNES / Super Famicom

![Render 3D da placa snes (KiCad, vista de cima)](render.png)

**README por versão** (renders de cima e de baixo, peças, diferenças): [v1.0](hardware-v1.0/README.md), [v1.1](hardware-v1.1/README.md).

**v1.0:** A v1.1 em **99,8 × 63,5 mm**, dentro dos 100 × 100 mm do lote mais barato da JLCPCB; o slot e o Mega não mudam de lugar; pads de furo passante fora do USB-B e do jack de energia do Mega (K-5): R1 e R2 mudaram de lugar (e os pontos de teste TP1 a TP5 desceram 3 mm); só os 4 furos de canto (D299). Projeto em `hardware-v1.0/`; fábrica em `fab/gerbers-v1.0/`, `fab/dumper-v1.0-jlcpcb.zip`, `fab/bom-v1.0.csv`; renders em `hardware-v1.0/`. Roteada pelo Freerouting: **revisar o layout no KiCad antes de encomendar**. Verificação: `python3 tools/check_netlist.py --board snes boards/snes/hardware-v1.0/dumper.kicad_sch`.

Versão mínima de uma função: um slot **SNES/SFC** (62p, 2,5 mm) em shield para Arduino Mega 2560 R3, 100% THT, só USB, **5 V** fixo. Um cartucho por vez. Pinagem idêntica ao OSCR HW5 (`docs/pinmap.md`, recorte da `16_bits`).

**CIC:** PIC12F629 em soquete (D89/D91). O RP2040-Zero (`docs/planos/placa-v1.3-rp2040.md`) só entra depois de validado.

**Estado:** v1.1, 107,1 × 63,6 mm. ERC 0 violações; DRC sem erros nem ligações abertas (só avisos de biblioteca e paridade, os mesmos da `16_bits`); netlist confere com `docs/pinmap.md`; gerbers em `fab/`. Roteada pelo Freerouting (MCP), com GND roteado junto e costurado com vias: **revisar o layout no KiCad antes de encomendar**. Nada encomendado nem montado. Montagem: `docs/montagem.md`. Trilhas de alimentação (`+5V`) alargadas até onde cabe, 0,8 mm na maior parte (`tools/historico/revisao/widen_power.py`, D96).

## Diferenças em relação à `16_bits`

| Item | 16_bits | snes |
|---|---|---|
| Slots | SNES, Mega Drive | só SNES |
| Mantido | Si5351 (U1), PIC (U2), R2 (pull-up do IRQ), C2, C4 (agora C3, D109), C1, LED | idem |
| Removido | | MD1, C3, C5, C6, TP3 (`/CE` do Mega Drive), `/CART` (D50 sem ligação). Referências renumeradas em D109 (C4 virou C3; TP4 a TP6 viraram TP3 a TP5) |
| Pontos de teste | `/UWR`, `/CE`, `5V`, `GND`, `/OE`, `/WE` | `/IRQ` (D7), `5V`, `GND`, `/RD` (D9), `/WR` (D8) |
| Placa | 108,1 × 86,1 mm | 107,1 × 63,6 mm |

O slot SNES fica no mesmo lugar (dentro da área do Mega); a placa encolheu porque o slot Mega Drive saiu.

## Como foi feita

Mesma receita da `megadrive/` (`boards/megadrive/README.md`), com `tools/boards/snes/place.py` no lugar de `tools/boards/megadrive/place.py`. Roteamento: `autoroute` do KiCad MCP **com o GND como trilha** (sem zonas), depois `add_zones.py`, `fix_nets.py` (D5, D16, D50), `stitch.py`. Roteando o GND como plano, dois pinos GND do Mega ficaram num grupo de cobre sem saída; roteando o GND junto, o Freerouting resolveu.

```
python3 tools/check_netlist.py --board snes
kicad-cli sch erc boards/snes/hardware-v1.1/dumper.kicad_sch
kicad-cli pcb drc boards/snes/hardware-v1.1/dumper.kicad_pcb
tools/export_fab.sh snes v1.1
```

**Peças opcionais:** o que se perde ao retirar cada componente, e que jogos são afetados, está em [`docs/bom.md`](docs/bom.md).

## Versões

**v1.1**, a maior (`hardware-v1.1/`; fábrica em `fab/gerbers-v1.1/`, `fab/dumper-v1.1-jlcpcb.zip`, `fab/bom-v1.1.csv`; renders em `hardware-v1.1/render-cima.png` e `render-baixo.png`). A v1.0, de até 100 × 100 mm, está descrita acima. As duas já levam o suporte do fusível F1 (D138). O 5V dos slots vai direto do Mega e **não é cortado por software** (o bloco de troca de cartucho, D126 a D128, foi retirado em D139): para trocar o cartucho, desligue o USB. Verificação: `python3 tools/check_netlist.py --board snes`.
