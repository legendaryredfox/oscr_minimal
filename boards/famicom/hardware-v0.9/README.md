# famicom v0.9

![famicom v0.9, vista de cima (render 3D do KiCad)](render-cima.png)

![famicom v0.9, vista de baixo (render 3D do KiCad)](render-baixo.png)

Versão **v0.9** da placa [`famicom`](../README.md): shield 100% THT para Arduino Mega 2560 R3, só USB. Versão anterior, mantida ao lado da mais nova.

| | |
|---|---|
| Slots | Famicom (60p, 2,54 mm), 5 V |
| Circuitos | Sem Si5351 e sem PIC. |
| Tamanho | 99,9 × 62,6 mm |
| Projeto KiCad | [`hardware-v0.9/`](.) (`dumper.kicad_pro`, `.kicad_sch`, `.kicad_pcb`) |
| Fábrica (JLCPCB) | `../fab/gerbers-v0.9/`, `../fab/dumper-v0.9-jlcpcb.zip` |
| Renders | `render-cima.png`, `render-baixo.png` |
| Estado | Nada montado nem testado com cartucho; revisar o layout no KiCad antes de encomendar |

## Troca de cartucho

O 5V dos slots vai direto do Mega e **não é cortado por software** (o desligamento por software foi retirado, D139). Para trocar o cartucho, **desligue a placa tirando o cabo USB** do Mega; nunca com a USB ligada.

## Proteção de corrente e tensão (D138)

**F1: fusível de vidro 5×20 mm de 500 mA (ação rápida) em suporte de clipes, opcional.** O suporte é de furo passante (Littelfuse série 100 ou equivalente) e o fusível queimado se troca **sem solda**; fica em série com o 5 V que a placa recebe do Mega Um curto no cartucho queima o fusível e protege a placa, o Mega e a porta USB. A queda é de 0,1 a 0,2 V a 200 mA (o SA-1 do SNES continua abaixo de ~5,2 V). **Sem o fusível no suporte a placa fica sem 5 V** (um fio no lugar dele também serve). Ele limita corrente e não protege contra tensão errada.

## Particularidades desta versão

A v1.0 dentro de **100 × 100 mm**, o lote mais barato da JLCPCB (D293). O R1 saiu de cima do USB-B do Mega (K-5) e o F1 do jack de energia. Capacitores depois do fusível: C2 (100 nF) no pino 30 e C3 (100 nF) no pino 31, os dois VCC do slot, em pontas opostas, e C4 (10 µF); o C1 (470 µF) fica antes do fusível. Só os 4 furos de canto, como a v1.0. Roteada pelo Freerouting: **revisar o layout no KiCad**.

## Lista de peças

| Referências | Valor | Footprint | Qtd |
|---|---|---|---|
| A1 | Mega2560_R3_Shield | `dumper:Mega2560_R3_Shield` | 1 |
| C1 | 470u/16V | `Capacitor_THT:CP_Radial_D8.0mm_P3.50mm` | 1 |
| C2,C3 | 100n | `Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm` | 2 |
| C4 | 10u/16V | `Capacitor_THT:CP_Radial_D5.0mm_P2.00mm` | 1 |
| D1 | LED 3mm | `LED_THT:LED_D3.0mm` | 1 |
| F1 | Fusivel 5x20 500mA | `Fuse:Fuseholder_Littelfuse_100_series_5x20mm` | 1 |
| FC1 | FC_Slot | `dumper:FC_Slot` | 1 |
| FLG1,FLG2 | PWR_FLAG | `` | 2 |
| R1 | 220R | `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal` | 1 |

Gerada do esquemático desta versão (`kicad-cli sch export bom`). Peças marcadas DNP ou opcionais: `docs/bom.md` da placa.

## Verificação e fábrica (da raiz do repositório)

```
python3 tools/check_netlist.py --board famicom boards/famicom/hardware-v0.9/dumper.kicad_sch
kicad-cli sch erc boards/famicom/hardware-v0.9/dumper.kicad_sch
kicad-cli pcb drc boards/famicom/hardware-v0.9/dumper.kicad_pcb
tools/export_fab.sh famicom v0.9
tools/render_board.sh famicom v0.9 v1.0 v1.1
```

Mais: [README da placa](../README.md), [`docs/`](../docs/).
