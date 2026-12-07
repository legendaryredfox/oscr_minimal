# MSX: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** pronto para pedir: conferido contra os gerbers (D261).

## `MSX.Adapter.zip`

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/11717120/MSX.Adapter.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada; permissão do autor: "Everyone is free to use the designs as they see fit" (sakman55, 2023-02-06, https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961) |
| SHA-256 | `326988900305d99fcb36f02745bd446ab941424e8d2aa805cbfdf752f6ffc740` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/msx.zip` | `MSX Adapter/msx.zip` (sem mudança) | 100,0 × 40,8 | 2 | 1,2 mm | `3731cc88fea143a8…` |

**Conector do cartucho:** 50 pinos (2 × 25), passo de 0,100" (2,54 mm); os protótipos usaram o AMP/TE 5530843-5, alternativa Sullins EBC25DCWN (nota do autor). O PCB é passivo: só o conector.

**Conferência (D261):** as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 32 linhas da tabela de `docs/planos/adaptadores.md#adaptador-msx`. /IORQ (11), /M1 (9) e /RFSH (6) ficam sem ligação, como no OSCR.

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
