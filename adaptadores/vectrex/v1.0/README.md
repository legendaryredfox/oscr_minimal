# Vectrex: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** pronto para pedir. O PCB liga o /OE (pino 12 do conector) ao pino 57 do slot (D288), e o firmware deixa o CLK1 do Si5351 desligado e parado em nível baixo durante a leitura (D289): a leitura precisa do Si5351. Plano B, se a bancada reprovar: cortar a trilha do dedo 57 e ligar o pino 12 ao GND com um fio.

## `Vectrex.Adapter.v0.2.zip`

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/13757714/Vectrex.Adapter.v0.2.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada; permissão do autor: "Everyone is free to use the designs as they see fit" (sakman55, 2023-02-06, https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961) |
| SHA-256 | `20d20c8f85f5e52a17c5fad6a4fe343357cb8713b3165a71f6598361a8f2e895` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `Vectrex.Adapter.v0.2.zip` | o próprio arquivo baixado | 100,0 × 40,8 | 2 | 1,2 mm | `20d20c8f85f5e52a…` |

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
