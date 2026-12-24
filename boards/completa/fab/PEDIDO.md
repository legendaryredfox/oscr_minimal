# Pedido da placa completa (JLCPCB)

Envie `dumper-v1.1-jlcpcb.zip` (a versão mais nova; gerbers em `gerbers-v1.1/`) ou `dumper-v1.0-jlcpcb.zip` (a mínima, só com o fusível). **Nada encomendado.** Use só zips com a data **2026-12-19** no silk: nos anteriores o módulo Si5351 ficava sob a carcaça do cartucho (D316). O layout foi roteado por autoroteador e **ainda não foi revisado à mão no KiCad**: revise antes de pagar.

Conteúdo do zip (9 arquivos): `dumper-F_Cu.gtl`, `B_Cu.gbl`, `F_Mask.gts`, `B_Mask.gbs`, `F_Silkscreen.gto`, `B_Silkscreen.gbo`, `Edge_Cuts.gm1`, `PTH.drl`, `NPTH.drl`.

| Item | Valor esperado |
|---|---|
| Camadas | 2 |
| Dimensões | v1.1 e v1.0: 144,1 × 151,1 mm (acima de 100 × 100 mm: faixa de preço maior) |
| Espessura / acabamento | 1,6 mm, HASL |
| Quantidade | 5 |
| Furos não metalizados | 4 (M3 de canto, 3,2 mm) |
| Furo mínimo | 0,3 mm (vias) |
| Demais | trilha/espaço mín. 0,2 mm; sem montagem; sem stencil |

Se a pré-visualização mostrar outra coisa, **não pague**.

## SHA-256

Mudam a cada exportação; confira com `sha256sum`.

| Versão | Arquivo | SHA-256 |
|---|---|---|
| v1.0 | `dumper-v1.0-jlcpcb.zip` | `71b2e50d55cc3f7d28c595ea365e62fbaadad6502b0575e06a9c183c0c8012e2` |
| v1.1 | `dumper-v1.1-jlcpcb.zip` | `43f0c1dee2c40550e3f52d2796cec12ce9fd88d7482cecfceab22429d63a7f71` |

Verificação: `python3 tools/check_netlist.py --board completa` (v1.1) e `python3 tools/check_netlist.py --board completa boards/completa/hardware-v1.0/dumper.kicad_sch` (v1.0); ERC e DRC com `kicad-cli` (ver `README.md` da placa).
