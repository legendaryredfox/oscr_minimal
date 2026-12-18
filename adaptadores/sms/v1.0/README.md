# Sega Mark III (cartucho no slot Mega Drive): adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** conferido pino a pino contra os gerbers (D302, [seção do plano](../../../docs/planos/adaptadores.md#adaptador-sms)). Cartucho de Mark III ou SG-1000 no slot Mega Drive, sempre com `--mapper 0` (o padrão). Nas placas com seletor de tensão, **5 V**.

**Montagem:** ponte de solda em **R3** e **R4**; R1, R2, R5 a R8 e os pads sem nome ficam vazios (indicação de SAVE-THE-HERO na discussão de origem; sem o R4 o cartucho não é selecionado). Conector citado lá: EDAC 396-044-520-201.

## `MARK3toMD_adapter_GERBER.zip`

| Campo | Valor |
|---|---|
| Autor | Ryurron (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/8242598/MARK3toMD_adapter_GERBER.zip> (página: <https://github.com/sanni/cartreader/discussions/345>) |
| Licença | nenhuma declarada e nenhuma permissão escrita; entra por decisão do usuário (D287: sem licença conta como utilizável), com crédito, e sai a pedido do autor |
| SHA-256 | `6bd2296dcab44a259c12464556e8277059ba1b957b018d658a8e77c857c9c8dd` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/MARK3toMD_adapter_GERBER-pedido.zip` | o original sem os arquivos que não são de fabricação | 83,5 × 55,0 | 2 | 1,2 mm | `2ed5336427442a16…` |

Os gerbers (Altium) trazem uma legenda fora do contorno em todas as camadas; a placa é só o que está dentro do contorno (83,5 × 55,0 mm).

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
