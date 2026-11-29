# Pedido da placa famicom_nes (JLCPCB)

**Versão a encomendar: v1.0** (decisão do usuário, 2026-11-28, D251): envie `dumper-v1.0-jlcpcb.zip` (gerbers em `gerbers-v1.0/`). A v1.1 (seletor 3,3 V/5 V) fica pronta ao lado, sem pedido. **Nada encomendado ainda.** O layout foi roteado por autoroteador e não foi revisado à mão no KiCad; os footprints dos slots NES e Famicom são idênticos aos do OSCR (D251), e o usuário aceitou encomendar assim.

Conteúdo do zip (9 arquivos): `dumper-F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`.

| Item | Valor esperado |
|---|---|
| Camadas | 2 |
| Dimensões | 117,1 × 79,1 mm (v1.0, D266); 117,1 × 109,1 mm (v1.1) |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos não metalizados | v1.0: 4 (M3 de canto, 3,2 mm); v1.1: 10 (4 de canto e 6 do Mega, 3,2 mm) |
| Furo mínimo | 0,3 mm (vias) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

Se a pré-visualização mostrar outra coisa, **não pague**.

## F1, J1 e seletor de tensão (D138)

O suporte do fusível F1 está em todas as versões (opcional; troca sem solda). O seletor 3,3 V/5 V e o jumper J1 estão só na v1.1 (sem resistores em série, D140). O 5V dos slots **não é cortado por software** (D139): troque o cartucho com o USB desligado. Circuito: `docs/referencia/seletor-tensao.md`. Os SHA-256 mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | Tamanho | SHA-256 |
|---|---|---|---|
| v1.0 | `dumper-v1.0-jlcpcb.zip` | 117,1 × 79,1 mm | `d03f03bc931f8dc25142c72bbca9f84a44cd64b3b1451d9d0705a0f726816f29` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | 117,1 × 109,1 mm | `f4bfba2368771edc1e2338f6b3176a999f426e1cc8e0a872fdd26aed066aee35` |

Verificação: `python3 tools/check_netlist.py --board famicom_nes` (versão mais nova); ERC e DRC com `tools/troca/verifica.sh famicom_nes v1.1`.
