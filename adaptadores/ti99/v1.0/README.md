# Texas Instruments TI-99/4A: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** serve com corte e fio: o PCB liga o GRC (pino 27 do conector) ao pino 57 do slot, e o firmware o pulsa no pino 48 (PL7, D290). Corte a trilha que chega ao dedo 57 e ligue com um fio o dedo 48 (sem ligação no PCB) à trilha do GRC; sem isso a CROM lê e os GROMs não. Enquanto o núcleo roda, o firmware solta o CLK1 do Si5351 (D291), para um v1.0 sem o corte não pôr as duas saídas uma contra a outra. Precisa do módulo de −5 V (pad no próprio PCB).

## `TI-99.Adapter.zip`

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/14234227/TI-99.Adapter.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada; permissão do autor: "Everyone is free to use the designs as they see fit" (sakman55, 2023-02-06, https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961) |
| SHA-256 | `13ffb8b5526426e952c0f33ffc0e37285300f5bea6bb26e8009e899a6c90aefd` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/ti99.zip` | `TI-99 Adapter/ti99.zip` (sem mudança) | 100,0 × 40,8 | 2 | 1,2 mm | `96c3c3cfcc41f23b…` |

## Corte e fio (D290)

1. Na face onde a trilha do GRC (pino 27 do conector) chega ao dedo 57, corte a trilha perto do dedo e confira com o multímetro que o pino 27 não tem mais continuidade com o dedo 57.
2. Ligue um fio fino do dedo 48 (sem ligação no PCB) à trilha do GRC, do lado do conector, longe da área que encosta no slot.
3. Confira: o pino 27 do conector com continuidade só com o dedo 48; o dedo 48 sem continuidade com os dedos vizinhos (47 e 49).

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
