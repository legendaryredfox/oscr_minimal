# Atari Jaguar: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** serve com um fio (M1, D290). O PCB liga o SER do primeiro 74HC595 ao dedo 31 do slot (entrada de áudio do SNES, o fio opcional das notas do autor) e ao header "To MD"; o fork lê o SER no pino 4 do slot (PJ0, D281), que o PCB não liga a nada (D288). Sem v1.1: o autor não deu licença nem permissão para modificar (D286). Passo a passo em "Fio do SER", abaixo.

## `Atari.Jaguar.Adaptor.zip`

| Campo | Valor |
|---|---|
| Autor | Cephiros (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/user-attachments/files/16446406/Atari.Jaguar.Adaptor.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | nenhuma declarada e nenhuma permissão escrita; entra por decisão do usuário (D287: sem licença conta como utilizável), com crédito, e sai a pedido do autor |
| SHA-256 | `1bbdee97ff4bd33e4ba5d6062b896dc0a814aea7efad5d4390eb1cf819c4e3a8` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/SNS2Jag.zip` | `SNS2Jag.zip` (sem mudança) | 103,7 × 71,5 | 2 | 1,2 mm | `8e08913effee0c72…` |

## Fio do SER (M1, D290)

O PCB é um painel de duas placas: a principal (slot SNES e conector do Jaguar) e a de expansão para o slot Mega Drive, que se destaca. Aqui só a principal é usada; a de expansão e o fio entre as duas, das notas do autor, não fazem falta.

1. Destaque e descarte a placa de expansão do Mega Drive (o header "To SNES" fica nela).
2. Monte a placa principal como nas notas do autor (74HC595, capacitores, conector do Jaguar).
3. Na face de cima (a dos 74HC595), ligue um fio fino do pad do header "To MD" (à direita, acima do dedo 31) ao **dedo 4**, o quarto a partir da ponta esquerda. Solde o fio no alto do dedo, longe da área que encosta no slot, e prenda o fio com fita ou cola para não forçar a solda.
4. Confira com o multímetro: pino 14 (SER) do primeiro 74HC595 com continuidade ao dedo 4; o dedo 4 sem continuidade com os dedos 3 e 5. A trilha até o dedo 31 pode ficar: o pino 31 do slot SNES não tem ligação nas placas daqui.

Não faça o fio opcional das notas do autor (PortE 3 ao dedo 31): nas placas daqui o fork lê o SER no pino 4.

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
