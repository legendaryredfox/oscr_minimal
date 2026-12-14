# Bandai WonderSwan: adaptador v1.0

Arquivos da comunidade **sem mudança**, como foram baixados. **Para pedir:** mande à JLCPCB o zip da tabela "Pedido" (só gerbers e furação; igual ao que o autor publicou, conferido pelo `tools/check_adaptador_fontes.py`).

**Situação nas placas daqui:** **não ligue um cartucho neste v1.0 sem 3,3 V externo**: o VDD do cartucho vai ao 5 V do slot (pinos 27 e 58; o cartucho do WonderSwan é de 3,3 V). Pede a v1.1 com regulador de 3,3 V no adaptador (H1, D290). Até lá, só para teste com 3,3 V externo (opção 3 da D203), e com o jumper do CLK fechado do lado certo (M2, abaixo).

## `ws_adapter_v2.zip`

| Campo | Valor |
|---|---|
| Autor | splash5 (quem postou o arquivo; conferido no texto da discussão) |
| Origem | <https://github.com/sanni/cartreader/files/8146787/ws_adapter_v2.zip> (página: <https://github.com/sanni/cartreader/pull/337>) |
| Licença | nenhuma declarada e nenhuma permissão escrita; entra por decisão do usuário (D287: sem licença conta como utilizável), com crédito, e sai a pedido do autor |
| SHA-256 | `a54383b88cbe69c26b8a07fdafac78c98bb3fb779f4173bf72e711f5cefd85c0` |
| Baixado em | 2026-12-07 |

**Pedido:**

| Arquivo | Tirado de | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|---|
| `pedido/wonderswan_adapter_v2.zip` | `wonderswan_adapter_v2.zip` (sem mudança) | 90,3 × 35,4 | 2 | 1,2 mm | `7da998d6e3e01786…` |

## Jumper do CLK (M2, D290)

O `CLK` do cartucho (pino 47 do conector) passa por um jumper de solda de 3 pads: num lado o dedo 1 do slot (CLK0 do Si5351), no outro o dedo 33 (PE5). O firmware daqui gera o relógio no PE5 (D268, como o `OPTION_WS_ADAPTER_V2` do OSCR HW5).

1. Feche o jumper com solda entre o pad do meio e o pad do lado do **dedo 33**. Nunca do lado do dedo 1.
2. Confira com o multímetro: pino 47 do conector com continuidade ao dedo 33 e sem continuidade com o dedo 1.

Conector, peças e montagem: as notas do autor dentro do zip original. **Nunca rodou em hardware** com as placas daqui.
