# Pedido da placa nes (JLCPCB)

Envie `dumper-v1.2-jlcpcb.zip` (a versão mais nova; gerbers em `gerbers-v1.2/`). **Nada encomendado.** O layout foi roteado por autoroteador e **ainda não foi revisado à mão no KiCad**: revise antes de pagar.

Conteúdo do zip (9 arquivos): `dumper-F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`.

| Item | Valor esperado |
|---|---|
| Camadas | 2 |
| Dimensões | 110,1 × 72,1 mm |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos não metalizados | 4 (M3 de canto, 3,2 mm) |
| Furo mínimo | 0,3 mm (vias) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

Se a pré-visualização mostrar outra coisa, **não pague**.

## F1, J1 e seletor de tensão (D138)

O suporte do fusível F1 está em todas as versões (opcional; troca sem solda). O seletor 3,3 V/5 V, o jumper J1 e os resistores em série estão nas versões com seletor das placas com slot de 5 V. O 5V dos slots **não é cortado por software** (D139): troque o cartucho com o USB desligado. Circuito: `docs/referencia/seletor-tensao.md`. Os SHA-256 mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | Tamanho | SHA-256 |
|---|---|---|---|
| v1.0 | `dumper-v1.0-jlcpcb.zip` (até 100 × 100 mm, lote mais barato; D292) | 99,9 × 62,6 mm | `abccc1cc016d95727582e81caae984fd70c16dbd770cf9af3ba6c1befca10e07` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 110,1 × 61,1 mm | `7bdb8348eb15db35aedad6704a01d6d6de172ce7a8ebe82227f3b7fa52b1a6ab` |
| v1.2 | `dumper-v1.2-jlcpcb.zip` | 110,1 × 72,1 mm | `6e164287a660287a2e7782c01ee3a8d08a7c8ad81c5eaa2f1d3600174014e8ea` |

Verificação: `python3 tools/check_netlist.py --board nes` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh nes v1.2`.
