# Pedido da placa famicom_nes (JLCPCB)

**Versão a encomendar: v1.0** (decisão do usuário, 2026-11-28, D251): envie `dumper-v1.0-jlcpcb.zip` (gerbers em `gerbers-v1.0/`). A v1.1 (seletor 3,3 V/5 V) fica pronta ao lado, sem pedido. **Nada encomendado ainda.** Use só o zip da v1.0 com a data **2026-12-22** no silk: nos anteriores o fusível F1 ficava sob a ponta da carcaça do cartucho de Famicom (D328) e, antes de 2026-12-19, o módulo Si5351 sob a do NES (D315; na v1.1, D316). O layout foi roteado por autoroteador e não foi revisado à mão no KiCad; os footprints dos slots NES e Famicom são idênticos aos do OSCR (D251), e o usuário aceitou encomendar assim. Layout de 2026-12-22 (D328) e direção da etiqueta aprovados pelo usuário (D329): **liberada para encomenda**.

Conteúdo do zip (9 arquivos): `dumper-F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`.

| Item | Valor esperado |
|---|---|
| Camadas | 2 |
| Dimensões | 117,1 × 79,1 mm (v1.0, D266); 117,1 × 77,1 mm (v1.1, D296) |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos não metalizados | 4 (M3 de canto, 3,2 mm) |
| Furo mínimo | 0,3 mm (vias) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

Se a pré-visualização mostrar outra coisa, **não pague**.

## F1, J1 e seletor de tensão (D138)

O suporte do fusível F1 está em todas as versões (opcional; troca sem solda). O seletor 3,3 V/5 V e o jumper J1 estão só na v1.1 (sem resistores em série, D140). O 5V dos slots **não é cortado por software** (D139): troque o cartucho com o USB desligado. Circuito: `docs/referencia/seletor-tensao.md`. Os SHA-256 mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | Tamanho | SHA-256 |
|---|---|---|---|
| v1.0 | `dumper-v1.0-jlcpcb.zip` | 117,1 × 79,1 mm | `0bbe7cf07744649322370ce4e7448eb3fd5a1c52514d9282f15e7d91f8845e2c` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 117,1 × 77,1 mm | `17b86aad6c88c898923bfc32a5c619d3995ed2bdf1fd3e764c5f2f624097ed1a` |

Verificação: `python3 tools/check_netlist.py --board famicom_nes` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh famicom_nes v1.1`.
