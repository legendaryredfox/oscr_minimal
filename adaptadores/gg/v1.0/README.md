# Sega Game Gear: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** conferir pino a pino antes de pedir; sem seção no plano ainda. O de SAVE-THE-HERO entra no slot Mega Drive (1,2 mm); o de StarshadeRETRO entra no slot Master System (4 camadas, 1,6 mm, rev. 4 verificada pelo autor).

## `gg-JLCPCB_rev2_.zip`

| Campo | Valor |
|---|---|
| Autor | SAVE-THE-HERO (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/12780190/gg-JLCPCB_rev2_.zip> (página: <https://github.com/sanni/cartreader/discussions/354>) |
| Licença | CC BY 4.0 (escrita na serigrafia de baixo do PCB) |
| SHA-256 | `62b283c29fd2b7b579bd173f200761e7c327e7c1d1857925b09b8f94fb47d0cd` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `gg-JLCPCB_rev2_.zip` | o próprio arquivo baixado | 83,5 × 51,7 | 2 | 1,2 mm | `62b283c29fd2b7b5…` |

## `SMS-to-GG-AdapterGerber.zip`

| Campo | Valor |
|---|---|
| Autor | StarshadeRETRO (repositório do autor) |
| Origem | <https://raw.githubusercontent.com/StarshadeRETRO/KiCadFiles/7a32c2b862c12c3798b1ed3ca9b136b2376b3c1c/GameSystems/Adapters/SMS-to-GG/Gerber/SMS-to-GG-AdapterGerber.zip> (página: <https://github.com/StarshadeRETRO/KiCadFiles/tree/7a32c2b862c12c3798b1ed3ca9b136b2376b3c1c/GameSystems/Adapters/SMS-to-GG>) |
| Licença | BSD-3-Clause, Copyright (c) 2022, StarshadeRETRO (texto completo no README da pasta); o logotipo Starshade fica fora da licença: pode ficar em até 5 placas por revisão para uso pessoal e tem que sair para vender |
| SHA-256 | `58cd09f5fb409448a8d5e17a4a31ceda3feceeb9c5add1cae50fb75e211ea82d` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `SMS-to-GG-AdapterGerber.zip` | o próprio arquivo baixado | 93,6 × 51,7 | 4 | 1,6 mm | `58cd09f5fb409448…` |

4 camadas, 1,6 mm (o autor recomenda 1,6 mm, ou 1,4 mm mais folgado). O logotipo Starshade na serigrafia não está sob a BSD: pode ficar em placas para uso pessoal (até 5 por revisão) e tem que sair antes de vender.

## Licença do `SMS-to-GG-AdapterGerber.zip` (BSD-3-Clause, texto do autor)

```
BSD 3-Clause License

Copyright (c) 2022, StarshadeRETRO

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
