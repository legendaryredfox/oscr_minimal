# Pedido da placa megadrive (JLCPCB)

Envie `dumper-v1.2-jlcpcb.zip` (a versão mais nova; gerbers em `gerbers-v1.2/`). **Nada encomendado.** O layout foi roteado por autoroteador e **ainda não foi revisado à mão no KiCad**: revise antes de pagar.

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

O suporte do fusível F1 está em todas as versões (opcional; troca sem solda). O seletor 3,3 V/5 V, o jumper J1 e os resistores em série estão nas versões com seletor das placas com slot de 5 V. O 5V dos slots **não é cortado por software** (D139): troque o cartucho com o USB desligado. Circuito: `docs/referencia/seletor-tensao.md`. Os SHA-256 mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | Tamanho | SHA-256 |
|---|---|---|---|
| v1.0 | `dumper-v1.0-jlcpcb.zip` (até 100 × 100 mm, lote mais barato; D299) | 99,9 × 63,6 mm | `d63435c86ec25b5d216d04d9ff656ac8e93a82a798eed783ac6c75fea31bd60a` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 107,1 × 63,6 mm | `0660f5aec274de5122bdefec65161d1f416bebe4762bc277cd769cc6949a9bfd` |
| v1.2 | `dumper-v1.2-jlcpcb.zip` | 107,1 × 63,6 mm | `e407956d4d125a20cb1b030371706d41b2fa6a7d397cce4fa34a9c68068fc8ad` |

Verificação: `python3 tools/check_netlist.py --board megadrive` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh megadrive v1.2`.
