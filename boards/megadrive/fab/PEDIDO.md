# Pedido da placa megadrive (JLCPCB)

Envie `dumper-v1.1-jlcpcb.zip` (a versão mais nova; gerbers em `gerbers-v1.1/`). **Nada encomendado.** O layout foi roteado por autoroteador e **ainda não foi revisado à mão no KiCad**: revise antes de pagar.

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
| v0.9 | `dumper-v0.9-jlcpcb.zip` (até 100 × 100 mm, lote mais barato; D299) | 99,9 × 63,6 mm | `d2d2775c610df7d51f8a665f3cf4c2956027326ba16a893f9f2517867c5f84cf` |
| v1.0 | `dumper-v1.0-jlcpcb.zip` | 107,1 × 63,6 mm | `b74e601f7d33aeb99f5e28081fe99e5107b0d405e3588aa6f15fd2c7597f1526` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 107,1 × 63,6 mm | `1ec7e73ea334228d7c63df6ea5a8773ef55503261157c18928578c162a025758` |

Verificação: `python3 tools/check_netlist.py --board megadrive` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh megadrive v1.1`.
