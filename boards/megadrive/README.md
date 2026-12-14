# megadrive — só Mega Drive / Genesis

![Render 3D da placa megadrive (KiCad, vista de cima)](render.png)

**README por versão** (renders de cima e de baixo, peças, diferenças): [v0.9](hardware-v0.9/README.md), [v1.0](hardware-v1.0/README.md), [v1.1](hardware-v1.1/README.md).

Versão mínima de uma função: um slot **Mega Drive** (64p, 2,54 mm) em shield para Arduino Mega 2560 R3, 100% THT, só USB, **5 V** fixo. Um cartucho por vez. Pinagem idêntica ao OSCR HW5 (`docs/pinmap.md`, recorte da `16_bits`).

**Estado:** v1.1, 107,1 × 63,6 mm. ERC 0 violações; DRC sem erros nem ligações abertas (os 2 `starved_thermal` da B.Cu, nos pads GND3 do Mega e A18 do slot, foram resolvidos ligando esses pads sem alívio térmico, D96); netlist confere com `docs/pinmap.md`; gerbers em `fab/`. Roteada pelo Freerouting (MCP) e costurada com vias de GND: **revisar o layout no KiCad antes de encomendar** (trilhas não foram conferidas à mão). Nada encomendado nem montado. Montagem: `docs/montagem.md`. Trilhas de alimentação (`+5V`) alargadas até onde cabe, 0,8 mm na maior parte (`tools/historico/revisao/widen_power.py`, D96).

## Diferenças em relação à `16_bits`

| Item | 16_bits | megadrive |
|---|---|---|
| Slots | SNES, Mega Drive | só Mega Drive |
| Si5351, PIC12F629 (CIC), R2 (pull-up do IRQ do SNES) | sim | **não** (o `MegaDrive.cpp` do OSCR não usa clock nem CIC) |
| Capacitores de 100 nF | C2 a C6 | C2, C3, C4 (slot Mega Drive; renumerados em D109, eram C3, C5, C6 na `16_bits`) |
| Slot dentro da área do Mega | não (SNES ocupava) | **sim**: o slot MD fica entre as fileiras de pinos do Mega |
| Placa | 108,1 × 86,1 mm | 107,1 × 63,6 mm |
| Mantido | `/CART` em D50, pontos de teste (`/UWR`, `/CE`, `5V`, `GND`, `/OE`, `/WE`), LED de status em D38, C1 470 µF | idem |

Ficam sem ligação no Mega: `D20`, `D21`, `D40`, `D41` (I²C do Si5351 e reset do PIC).

## Adaptadores de referência

O slot Mega Drive recebe os adaptadores de **Game Gear** (Retron 3in1, Retrode) e de **SG-1000** (Raphnet) que o núcleo `SMS.cpp` do OSCR conhece; **só os comerciais, sem arquivos abertos**. Lista de repositórios e links (`sanni/cartreader`, `oscartreader`, Raphnet, Retrode, RetroSix, smspower.org): [`README.md`](../../README.md#adaptadores-e-repositórios-de-referência). Modos de adaptador no protocolo: `docs/referencia/protocolo.md`.

## Como foi feita

Scripts em `tools/boards/megadrive/` (da raiz do repositório):

1. `strip_sch.py` tira do esquemático da `16_bits` SNES1, U1, U2, R2, C2, C4 e os rótulos dos pinos deles.
2. `place.py` (Python do venv do KiCad MCP) limpa as trilhas, remove as peças, move o slot, refaz contorno e zonas.
3. Roteamento: `autoroute` (Freerouting) do KiCad MCP (3 tentativas, 215 s).
4. `fix_nets.py` (pinos sem uso do Mega), `fill_zones.py`, `stitch.py` e `frag_vias.py` (vias de GND que ligam fragmentos do preenchimento), depois DRC e `check_netlist.py`.

Verificação:

```
python3 tools/check_netlist.py --board megadrive
kicad-cli sch erc boards/megadrive/hardware-v1.1/dumper.kicad_sch
kicad-cli pcb drc boards/megadrive/hardware-v1.1/dumper.kicad_pcb
tools/export_fab.sh megadrive v1.0
```

**Peças opcionais:** o que se perde ao retirar cada componente, e que jogos são afetados, está em [`docs/bom.md`](docs/bom.md).

## Versões

| Versão | O que tem | Projeto KiCad | Fábrica | Renders (cima e baixo) |
|---|---|---|---|---|
| v0.9 | A v1.0 em **99,8 × 63,5 mm**, dentro dos 100 × 100 mm do lote mais barato da JLCPCB; o slot e o Mega não mudam de lugar; pads de furo passante fora do USB-B e do jack de energia do Mega (K-5): R1, C4 e C5 mudaram de lugar (e os pontos de teste TP1 a TP6 desceram 3 mm); só os 4 furos de canto (D299). Roteada pelo Freerouting: revisar o layout no KiCad | `hardware-v0.9/` | `fab/gerbers-v0.9/`, `fab/dumper-v0.9-jlcpcb.zip`, `fab/bom-v0.9.csv` | `hardware-v0.9/render-cima.png`, `hardware-v0.9/render-baixo.png` |
| v1.0 | F1 (suporte de fusível); 5V direto nos slots | `hardware-v1.0/` | `fab/gerbers-v1.0/`, `fab/dumper-v1.0-jlcpcb.zip`, `fab/bom-v1.0.csv` | `hardware-v1.0/render-cima.png`, `hardware-v1.0/render-baixo.png` |
| v1.1 | v1.0 mais o seletor de tensão 3,3 V/5 V e o J1 (D138; sem resistores em série, D140) | `hardware-v1.1/` | `fab/gerbers-v1.1/`, `fab/dumper-v1.1-jlcpcb.zip`, `fab/bom-v1.1.csv` | `hardware-v1.1/render-cima.png`, `hardware-v1.1/render-baixo.png` (`render.png` = v1.1, de cima) |

O 5V dos slots **não é cortado por software** em nenhuma versão (o bloco de troca de cartucho, D126 a D128, foi retirado em D139): para trocar o cartucho, desligue o USB. Verificação: `python3 tools/check_netlist.py --board megadrive` (v1.1) e `python3 tools/check_netlist.py --board megadrive boards/megadrive/hardware-v1.0/dumper.kicad_sch` (v1.0).
