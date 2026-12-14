# BOM — placa n64 (só N64) v1.0

> **v0.9 (D299):** a mesma lista da v1.0 (só a posição de algumas peças muda). Placa de 99,8 × 60,5 mm, só os 4 furos de canto. Arquivos: `fab/dumper-v0.9-jlcpcb.zip`, `fab/bom-v0.9.csv`.

> **Capacitores (D294, 2026-12-11):** v1.0: entram **C5** (10 µF / 16 V, depois do fusível, junto do U2), **C6** (100 nF, pino 42 do slot N64). Os de 100 nF são cerâmicos de passo 5 mm; o de 10 µF é eletrolítico radial de Ø5 mm, passo 2 mm (o `+` está no silkscreen).

Montagem **manual**. Lista gerada de `boards/n64/fab/bom-v1.0.csv` mais as peças sem símbolo (pinos e espaçadores).

> **Pendências antes de comprar:** medidas reais do slot N64 (50 pinos, 2,5 mm; o contorno do footprint é estimativa, D17/D120), do módulo Si5351 (D17, D23) e direção da etiqueta (D27).

## Placa (JLCPCB)

| Item | Valor |
|---|---|
| Arquivo | `boards/n64/fab/dumper-v1.0-jlcpcb.zip` |
| Camadas | 2 |
| Dimensões | 110,1 × 60,6 mm (acima de 100 mm de largura: faixa de preço maior) |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos | metalizados (inclui as vias de costura do GND) e 10 não metalizados de 3,2 mm (4 de canto e 6 do Mega) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

## Componentes

| Ref. | Qtd | Valor | Footprint | Observação |
|---|---|---|---|---|
| A1 | 1 | Arduino Mega 2560 R3 (do usuário, USB-C) | `Mega2560_R3_Shield` | Não vai na compra da placa. |
| N64_1 | 1 | Slot de cartucho N64, 50 pinos, passo 2,5 mm, duas fileiras de 25 | `N64_Slot` | Footprint do OSCR (`N64 Slot`). **3,3 V.** |
| U1 | 1 | Módulo Si5351 (CJMCU-5351, 25 MHz) + header fêmea 1x7 | `PinSocket_1x07_P2.54mm_Vertical` | Pinos: VIN, GND, SDA, SCL, 2, 1, 0. Só o `CLK1` vai ao slot (EEPROM_CLK, pino 19). |
| U2 | 1 | MCP1700-3302E/TO (3,3 V, 250 mA, TO-92) | `TO-92` | Só para o slot N64. |
| D1 | 1 | LED 3 mm | `LED_D3.0mm` | Ativo em nível baixo (cátodo em D38). |
| R1 | 1 | 220 Ω 1/4 W | `R_Axial_DIN0207...P10.16mm` | Resistor do LED. |
| R2 | 1 | 1 kΩ 1/4 W | idem | Pull-up do D7 (EEPROM_DATA, pino 21) **ao 3,3 V**. |
| C1 | 1 | 470 µF / 16 V, radial Ø8 mm, passo 3,5 mm | `CP_Radial_D8.0mm_P3.50mm` | Entrada de 5V. |
| C2, C3 | 2 | 1 µF cerâmico X7R, passo 5 mm | `C_Disc_D5.0mm_W2.5mm_P5.00mm` | Entrada e saída do U2. |
| C4 | 1 | 100 nF cerâmico, passo 5 mm | idem | VCC do slot (pinos 9 e 34). |

Sem PIC (o dumper não usa o CIC do N64) e sem pontos de teste.

## Pinos e mecânica

| Item | Qtd | Observação |
|---|---|---|
| Pinos macho 2,54 mm, **cauda longa** (≥ 10 mm abaixo, ≥ 5 mm acima) | **85 posições** | Todos os pads do shield, inclusive os sem sinal (2 tiras 1x40 e 1 tira 2x20, corte em 2x18). |
| Espaçador M3 + pé de borracha | 4 (cantos) | Só apoio. |
| Espaçador M3 | 6 (furos do Mega) | Seguram o shield no Mega. |
| Cabo USB-C | 1 | Interface com o PC. |

## F1, J1 e seletor de tensão (D138)

<!-- d138 -->

Peças opcionais a comprar a mais por placa:

| Ref. | Peça | Qtd | Onde |
|---|---|---|---|
| F1 | suporte de clipes para fusível 5×20 mm (Littelfuse série 100, 2 clipes) e fusível de vidro 5×20 mm de 500 mA, ação rápida | 1 + 1 (compre fusíveis de reserva) | todas as versões (v1.0) |

**F1**: fusível de vidro **5×20 mm, 500 mA, ação rápida**, em suporte de clipes de furo passante (Littelfuse série 100 ou equivalente): o fusível queimado se troca **sem solda**. Fica em série com o 5 V que a placa recebe do Mega. Queda de 0,1 a 0,2 V a 200 mA. Vale para as versões v1.0 (exceção declarada à regra "a v1.0 é a mais barata que funciona", D138). **Sem o fusível no suporte, a placa fica sem 5 V**: use um fusível de 500 mA (ou um pedaço de fio na falta) e confira o valor ao trocar.

## Componentes que podem ser retirados e o que se perde

Tabela a partir de `pinmap.md` e de `firmware/oscr/src/cores/N64.cpp`; vale a mesma ressalva das outras placas: **nada testado em hardware**.

| Peça | Retirar? | O que deixa de funcionar | Jogos afetados |
|---|---|---|---|
| Regulador 3,3 V (MCP1700) + 2 capacitores de 1 µF | **Não** | O slot N64 não tem outra fonte; sem ele, nada lê | Todos |
| Si5351 (`CLK1` = clock de 2 MHz da EEPROM, pino 19) | **Não**: parte fixa da placa (D231) | Sem o clock, o firmware põe a linha em nível alto e **a EEPROM não é lida nem gravada** (`N64.cpp`, ramo sem `ENABLE_CLOCKGEN`) | Jogos com save em **EEPROM**: p. ex. Super Mario 64 (4K), Mario Kart 64 (4K) e Banjo-Kazooie (16K). Jogos com SRAM, FlashRAM ou Controller Pak não dependem; a ROM de todos lê |
| Pull-up de 1 kΩ no D7 (`EEPROM_DATA`) | Não, se houver Si5351 | EEPROM instável ou ilegível | Os mesmos de EEPROM |
| LED de status, capacitores de 100 nF, 470 µF | LED sim; capacitores não recomendado | LED: indicação. Capacitores: leitura errada possível | — |

Chips de segurança do N64 (CIC) ficam no cartucho e na própria placa do console; o dumper não os usa (pinos 18 e 43 sem ligação).

#### F1, J1 e seletor de tensão (D138)

<!-- d138 -->

| Peça | Opcional? | O que se perde sem ela |
|---|---|---|
| F1 (suporte e fusível 5×20 mm, 500 mA) | **Sim**, mas sem o fusível no suporte a placa não tem 5 V (um fio no lugar dele também serve) | só a proteção contra curto no cartucho (placa, Mega e USB) |

**F1**: fusível de vidro **5×20 mm, 500 mA, ação rápida**, em suporte de clipes de furo passante (Littelfuse série 100 ou equivalente): o fusível queimado se troca **sem solda**. Fica em série com o 5 V que a placa recebe do Mega. Queda de 0,1 a 0,2 V a 200 mA. Vale para as versões v1.0 (exceção declarada à regra "a v1.0 é a mais barata que funciona", D138). **Sem o fusível no suporte, a placa fica sem 5 V**: use um fusível de 500 mA (ou um pedaço de fio na falta) e confira o valor ao trocar.
