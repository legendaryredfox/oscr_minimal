# TRS-80 Color Computer: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** pronto para pedir. O PCB liga o E (pino 6 do conector) ao pino 57 do slot (D288), e o firmware deixa o CLK1 do Si5351 desligado e parado em nível alto durante a leitura (D289); os cartuchos de 64 e 128 KB (com troca de banco) precisam do Si5351. Plano B, se a bancada reprovar: cortar a trilha do dedo 57 e ligar o pino 6 ao +5V com um fio.

## `TRS-80.Color.Computer.Adapter.zip`

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/14234230/TRS-80.Color.Computer.Adapter.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada; permissão do autor: "Everyone is free to use the designs as they see fit" (sakman55, 2023-02-06, https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961) |
| SHA-256 | `ef23653f2b10285b99bf39a237fe2337e63a1d621a32ad36735e26509337869a` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/trs80.zip` | `TRS-80 Color Computer Adapter/trs80.zip` (sem mudança) | 100,0 × 40,8 | 2 | 1,2 mm | `8a5eefa3e52f7563…` |

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
