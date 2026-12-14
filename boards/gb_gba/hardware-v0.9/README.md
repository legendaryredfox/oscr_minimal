# gb_gba v0.9

![gb_gba v0.9, vista de cima (render 3D do KiCad)](render-cima.png)

![gb_gba v0.9, vista de baixo (render 3D do KiCad)](render-baixo.png)

Versão **v0.9** da placa [`gb_gba`](../README.md): shield 100% THT para Arduino Mega 2560 R3, só USB. Versão anterior, mantida ao lado da mais nova.

| | |
|---|---|
| Slots | GBA (32 pads SMD, 1,5 mm), 3,3 V; GB e GBC só com adaptador |
| Circuitos | Sem Si5351 e sem PIC. |
| Tamanho | 99,9 × 87,2 mm |
| Projeto KiCad | [`hardware-v0.9/`](.) (`dumper.kicad_pro`, `.kicad_sch`, `.kicad_pcb`) |
| Fábrica (JLCPCB) | `../fab/gerbers-v0.9/`, `../fab/dumper-v0.9-jlcpcb.zip` |
| Renders | `render-cima.png`, `render-baixo.png` |
| Estado | Nada montado nem testado com cartucho; revisar o layout no KiCad antes de encomendar |

## Troca de cartucho

O 5V dos slots vai direto do Mega e **não é cortado por software** (o desligamento por software foi retirado, D139). Para trocar o cartucho, **desligue a placa tirando o cabo USB** do Mega; nunca com a USB ligada.

## Proteção de corrente e tensão (D138)

**F1: fusível de vidro 5×20 mm de 500 mA (ação rápida) em suporte de clipes, opcional.** O suporte é de furo passante (Littelfuse série 100 ou equivalente) e o fusível queimado se troca **sem solda**; fica em série com o 5 V que a placa recebe do Mega Um curto no cartucho queima o fusível e protege a placa, o Mega e a porta USB. A queda é de 0,1 a 0,2 V a 200 mA (o SA-1 do SNES continua abaixo de ~5,2 V). **Sem o fusível no suporte a placa fica sem 5 V** (um fio no lugar dele também serve). Ele limita corrente e não protege contra tensão errada.

## Particularidades desta versão

A v1.0 dentro de **100 × 100 mm** (99,8 × 87,1 mm), o lote mais barato da JLCPCB (D299). **O slot GBA girou 90 graus e foi para baixo do Mega**, fora da área dele: o cartucho continua deitado, etiqueta para cima, e **entra pela borda de baixo**. O C4 (100 nF do pino 1) foi para a direita do slot. Só os 4 furos de canto. Roteada pelo Freerouting: **revisar o layout no KiCad**.

## Lista de peças

| Referências | Valor | Footprint | Qtd |
|---|---|---|---|
| A1 | Mega2560_R3_Shield | `dumper:Mega2560_R3_Shield` | 1 |
| C1 | 470u/16V | `Capacitor_THT:CP_Radial_D8.0mm_P3.50mm` | 1 |
| C2,C3 | 1u | `Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm` | 2 |
| C4 | 100n | `Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm` | 1 |
| C5 | 10u/16V | `Capacitor_THT:CP_Radial_D5.0mm_P2.00mm` | 1 |
| D1 | LED 3mm | `LED_THT:LED_D3.0mm` | 1 |
| F1 | Fusivel 5x20 500mA | `Fuse:Fuseholder_Littelfuse_100_series_5x20mm` | 1 |
| FLG1,FLG2 | PWR_FLAG | `` | 2 |
| GBA1 | GBA_Slot | `dumper:GBA_Slot` | 1 |
| R1 | 220R | `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal` | 1 |
| U1 | MCP1700-3302E/TO (3,3 V) | `Package_TO_SOT_THT:TO-92` | 1 |

Gerada do esquemático desta versão (`kicad-cli sch export bom`). Peças marcadas DNP ou opcionais: `docs/bom.md` da placa.

## Verificação e fábrica (da raiz do repositório)

```
python3 tools/check_netlist.py --board gb_gba boards/gb_gba/hardware-v0.9/dumper.kicad_sch
kicad-cli sch erc boards/gb_gba/hardware-v0.9/dumper.kicad_sch
kicad-cli pcb drc boards/gb_gba/hardware-v0.9/dumper.kicad_pcb
tools/export_fab.sh gb_gba v0.9
tools/render_board.sh gb_gba v0.9 v1.0
```

Mais: [README da placa](../README.md), [`docs/`](../docs/).
