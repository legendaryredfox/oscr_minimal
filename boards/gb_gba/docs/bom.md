# BOM — placa gb_gba (GBA; GB e GBC por adaptador) v1.0

> **v0.9 (D299):** a mesma lista da v1.0 (só a posição de algumas peças muda). Placa de 99,8 × 87,1 mm, só os 4 furos de canto. Arquivos: `fab/dumper-v0.9-jlcpcb.zip`, `fab/bom-v0.9.csv`.

> **Capacitores (D294, 2026-12-11):** v1.0: entra **C5** (10 µF / 16 V, depois do fusível, junto do U1); C4 muda de lugar, para junto do slot GBA; C2 e C3 mudam de lugar, para junto do U1. Os de 100 nF são cerâmicos de passo 5 mm; o de 10 µF é eletrolítico radial de Ø5 mm, passo 2 mm (o `+` está no silkscreen).

Montagem **manual**. Lista gerada de `boards/gb_gba/fab/bom-v1.0.csv` mais as peças sem símbolo (pinos e espaçadores).

> **Pendências antes de comprar:** medidas reais do slot GBA; direção do cartucho (D28); adaptador de GB/GBC (D56).

## Placa (JLCPCB)

| Item | Valor |
|---|---|
| Arquivo | `boards/gb_gba/fab/dumper-v1.0-jlcpcb.zip` |
| Camadas | 2 |
| Dimensões | 138,1 × 70,6 mm (acima de 100 mm de largura: faixa de preço maior) |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos | metalizados (inclui as vias de costura do GND) e 4 não metalizados de 3,2 mm, nos cantos (D296); os 2 furos-guia do slot GBA são não metalizados de 2,2 mm |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

## Componentes

| Ref. | Qtd | Valor | Footprint | Observação |
|---|---|---|---|---|
| A1 | 1 | Arduino Mega 2560 R3 (do usuário, USB-C) | `Mega2560_R3_Shield` | Não vai na compra da placa. |
| GBA1 | 1 | Slot de cartucho GBA 32 pads, SMD, 1,5 mm | `GBA_Slot` | Igual ao do OSCR; única peça SMD. |
| U1 | 1 | MCP1700-3302E/TO, 3,3 V, TO-92 | `TO-92` | Só alimenta o slot GBA. |
| C2, C3 | 2 | 1 µF cerâmico, passo 5 mm | `C_Disc_D5.0mm_W2.5mm_P5.00mm` | Entrada e saída do U1. |
| C4 | 1 | 100 nF cerâmico, passo 5 mm | idem | VCC do slot. |
| D1 | 1 | LED 3 mm | `LED_D3.0mm` | Ativo em nível baixo (cátodo em D38). |
| R1 | 1 | 220 Ω 1/4 W | `R_Axial_DIN0207...P10.16mm` | Resistor do LED. |
| C1 | 1 | 470 µF / 16 V, radial Ø8 mm, passo 3,5 mm | `CP_Radial_D8.0mm_P3.50mm` | Entrada de 5V. |

Sem Si5351, PIC, R2 e pontos de teste.

## Pinos e mecânica

| Item | Qtd | Observação |
|---|---|---|
| Pinos macho 2,54 mm, **cauda longa** (≥ 10 mm abaixo, ≥ 5 mm acima) | **85 posições** | Todos os pads do shield, inclusive os sem sinal (2 tiras 1x40 e 1 tira 2x20, corte em 2x18). |
| Espaçador M3 + pé de borracha | 4 | Furos de canto; só apoio. |
| Cabo USB-C | 1 | Interface com o PC. |

## F1, J1 e seletor de tensão (D138)

<!-- d138 -->

Peças opcionais a comprar a mais por placa:

| Ref. | Peça | Qtd | Onde |
|---|---|---|---|
| F1 | suporte de clipes para fusível 5×20 mm (Littelfuse série 100, 2 clipes) e fusível de vidro 5×20 mm de 500 mA, ação rápida | 1 + 1 (compre fusíveis de reserva) | todas as versões (v1.0) |

**F1**: fusível de vidro **5×20 mm, 500 mA, ação rápida**, em suporte de clipes de furo passante (Littelfuse série 100 ou equivalente): o fusível queimado se troca **sem solda**. Fica em série com o 5 V que a placa recebe do Mega. Queda de 0,1 a 0,2 V a 200 mA. Vale para as versões v1.0 (exceção declarada à regra "a v1.0 é a mais barata que funciona", D138). **Sem o fusível no suporte, a placa fica sem 5 V**: use um fusível de 500 mA (ou um pedaço de fio na falta) e confira o valor ao trocar.

## Componentes que podem ser retirados e o que se perde

Placa só GBA (`boards/gb_gba/`); GB e GBC entram pelo mesmo slot, com adaptador. O VCC do slot é **3,3 V**, vindo do regulador. Sem Si5351, PIC nem R2.

> **Nada aqui foi testado em hardware.** Conclusões vêm de `pinmap.md`, do esquemático e de `docs/referencia/limites.md`.

| Peça | Retirar? | O que deixa de funcionar | Jogos afetados |
|---|---|---|---|
| **U1** MCP1700-3302E (regulador 3,3 V) | **Não** | O slot fica sem alimentação: nada lê. Nunca ligar o VCC do slot ao 5 V do GBA | **Todos**: GBA, GB e GBC |
| **C2** (entrada) e **C3** (saída) 1 µF | **Não** | O MCP1700 precisa de 1 µF ou mais em cada lado; sem eles pode oscilar e dar tensão instável | Todos |
| **C4** 100 nF (VCC do slot) | Não recomendado | Desacoplamento do cartucho; leituras podem sair erradas | GBA com Flash e saves; repros. Inferência |
| **D1** LED + **R1** 220 Ω | Sim | Some a indicação de atividade | Nenhum |
| **C1** 470 µF | Não recomendado | Reserva do 5 V | Todos |

#### Efeito de 3,3 V nos cartuchos antigos (não é peça, mas limita)

O OSCR lê GB a 5 V; aqui todos saem do regulador a 3,3 V. A maioria dos cartuchos GB lê bem, mas **alguns GB antigos podem falhar** (bits trocados, CRC diferente a cada tentativa). A saída prevista é um jumper de solda do VCC do slot ao 5 V (`docs/referencia/limites.md`, seção 2), que **só vale para GB/GBC**: nunca para GBA, que se danifica com 5 V.

#### F1, J1 e seletor de tensão (D138)

<!-- d138 -->

| Peça | Opcional? | O que se perde sem ela |
|---|---|---|
| F1 (suporte e fusível 5×20 mm, 500 mA) | **Sim**, mas sem o fusível no suporte a placa não tem 5 V (um fio no lugar dele também serve) | só a proteção contra curto no cartucho (placa, Mega e USB) |

**F1**: fusível de vidro **5×20 mm, 500 mA, ação rápida**, em suporte de clipes de furo passante (Littelfuse série 100 ou equivalente): o fusível queimado se troca **sem solda**. Fica em série com o 5 V que a placa recebe do Mega. Queda de 0,1 a 0,2 V a 200 mA. Vale para as versões v1.0 (exceção declarada à regra "a v1.0 é a mais barata que funciona", D138). **Sem o fusível no suporte, a placa fica sem 5 V**: use um fusível de 500 mA (ou um pedaço de fio na falta) e confira o valor ao trocar.
