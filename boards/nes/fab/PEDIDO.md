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
| v1.0 | `dumper-v1.0-jlcpcb.zip` (até 100 × 100 mm, lote mais barato; D292) | 99,9 × 62,6 mm | `a397ccec5d5f88ca7cd61033f391533b1c59aaac3b9102a777e5e46135ae5036` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 110,1 × 61,1 mm | `22a7a844c66d1b37729a022c128c6f82f468d8b585dc9695e73432f8b8598a67` |
| v1.2 | `dumper-v1.2-jlcpcb.zip` | 110,1 × 72,1 mm | `9ccec43e4db68d21ec8924f28e03ad1092f53c67090f762a5d0145effa1066eb` |

Verificação: `python3 tools/check_netlist.py --board nes` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh nes v1.2`.
