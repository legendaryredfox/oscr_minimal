# Commodore 64: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** pronto para pedir: conferido contra os gerbers (D259).

## `Commodore.64.Adapter.zip`

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/12571081/Commodore.64.Adapter.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada; permissão do autor: "Everyone is free to use the designs as they see fit" (sakman55, 2023-02-06, https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961) |
| SHA-256 | `964fe4ca55c1d2f21c86552c7baa49ca50167945935e1073c7e1158e379aea4f` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/c64.zip` | `Commodore 64 Adapter/c64.zip` (sem mudança) | 100,0 × 40,8 | 2 | 1,2 mm | `4a5e43e4b35a0c55…` |

**Conector do cartucho:** 44 pinos (2 × 22), passo de 0,100" (2,54 mm); os protótipos usaram o EDAC 395-044-521-201 (nota do autor). O PCB é passivo: só o conector.

**Conferência (D259):** as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 33 linhas da tabela de `docs/planos/adaptadores.md#adaptador-c64`; o /EXROM usa o pull-up de 1 kΩ do pino 18 (/IRQ) que todas as placas com slot SNES têm, então não precisa de resistor no adaptador.

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
