# Pedido da placa snes (JLCPCB)

Envie `dumper-v1.0-jlcpcb.zip` (a versão mais nova; gerbers em `gerbers-v1.0/`). **Nada encomendado.** O layout foi roteado por autoroteador e **ainda não foi revisado à mão no KiCad**: revise antes de pagar.

Conteúdo do zip (9 arquivos): `dumper-F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`.

| Item | Valor esperado |
|---|---|
| Camadas | 2 |
| Dimensões | 107,1 × 63,6 mm |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos não metalizados | 4 (M3 de canto, 3,2 mm) |
| Furo mínimo | 0,3 mm (vias) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

Se a pré-visualização mostrar outra coisa, **não pague**.

## F1, J1 e seletor de tensão (D138)

O suporte do fusível F1 está em todas as versões (opcional; troca sem solda). O seletor 3,3 V/5 V, o jumper J1 e os resistores em série estão nas placas com slot de 5 V que têm v1.1. O 5V dos slots **não é cortado por software** (D139): troque o cartucho com o USB desligado. Circuito: `docs/referencia/seletor-tensao.md`. Os SHA-256 mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | Tamanho | SHA-256 |
|---|---|---|---|
| v0.9 | `dumper-v0.9-jlcpcb.zip` (até 100 × 100 mm, lote mais barato; D299) | 99,9 × 63,6 mm | `9fe5a2837dcdf16d79accdf843684e0e41dace6a23e35779c473f6eb6e3c8e29` |
| v1.0 | `dumper-v1.0-jlcpcb.zip` | 107,1 × 63,6 mm | `398be1c0a11421781873d751a624cc68893546d3cda49f117107333d32e928dc` |

Verificação: `python3 tools/check_netlist.py --board snes` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh snes v1.0`.
