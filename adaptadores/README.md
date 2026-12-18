# Adaptadores de outros sistemas (F-21)

Os sistemas da F-20 (Commodore 64, MSX, Atari, Intellivision e os outros) não têm slot próprio nas nossas placas: entram por um **adaptador** encaixado num slot que já existe (quase sempre o de SNES). Esta pasta guarda os PCBs desses adaptadores, publicados pela comunidade do OSCR, com o crédito de cada autor, e um **pacote de pedido** pronto para a JLCPCB para cada um. A pinagem de cada adaptador e a decisão que o fechou estão em `docs/planos/adaptadores.md` (âncora `#adaptador-<chave>`).

## Organização

```
adaptadores/
├── _lib/                  # biblioteca KiCad das v1.1 (bordas do slot SNES e conectores; tools/adaptadores/build_lib.py)
├── fontes.json            # origem de cada arquivo: URL, autor, licença, SHA-256, data, conferência e pacotes de pedido
└── <chave>/               # mesma chave do sistema no protocolo e na CLI (c64, msx, ...)
    ├── v1.0/              # o PCB original, sem mudança
    │   ├── <arquivo>.zip  # exatamente como foi baixado (gerbers, fotos, nota do conector)
    │   ├── pedido/        # o zip para o fabricante (só gerbers e furação), tirado do original sem mudar nenhum byte de gerber
    │   └── README.md
    └── v1.1/              # (quando houver) a adaptação necessária para as placas daqui
```

A mesma filosofia das placas (`boards/README.md`): **v1.0** é o original; **v1.1** traz a adaptação necessária (por exemplo, o regulador de 3,3 V que falta num adaptador feito para o slot com VSelect do HW5). Quando o original já é um pacote limpo de gerbers, ele mesmo é o pacote de pedido e a pasta `pedido/` não existe. `python3 tools/adaptador_pedido.py --gerar` refaz os pacotes a partir dos originais.

## Lista completa (D287)

"Conferência" é a decisão que conferiu os gerbers contra a tabela do plano, ou "pendente". A conferência pino a pino dos que entram no slot SNES é automática: `tools/adaptador_conferencia.py` lê o cobre dos pacotes de pedido, acha os dedos e a numeração do conector e compara com a tabela do plano (D288; precisa de `gerbonara` e `shapely`). Todos os pacotes abrem com cobre, máscara, serigrafia, contorno e furação (lidos com o gerbonara em 2026-12-07); tamanhos medidos no contorno.

| Chave | Sistema | Pasta | Autor | Licença | Pacote de pedido | Conferência | Situação nas placas daqui |
|---|---|---|---|---|---|---|---|
| `a2600` | Atari 2600 | [v1.0](a2600/v1.0/README.md) | sakman55 | permissão do autor | [`2600-sanni.zip`](a2600/v1.0/pedido/2600-sanni.zip) (100,0 × 66,3 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `a5200` | Atari 5200 | [v1.0](a5200/v1.0/README.md) | sakman55 | permissão do autor | [`5200.zip`](a5200/v1.0/pedido/5200.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm); [`5200+key.zip`](a5200/v1.0/pedido/5200+key.zip) (100,0 × 82,0 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288), as duas versões |
| `a7800` | Atari 7800 | [v1.0](a7800/v1.0/README.md) | sakman55 | permissão do autor | [`7800.zip`](a7800/v1.0/pedido/7800.zip) (100,0 × 46,8 mm, 2 cam., 1,2 mm); [`Atari.7800.Adapter.v0.2-pedido.zip`](a7800/v1.0/pedido/Atari.7800.Adapter.v0.2-pedido.zip) (100,0 × 46,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir a v0.2: conferida contra os gerbers (D288), liga o HALT ao pino 26 como o plano; o `7800.zip` não liga o HALT |
| `a8bit` | Atari 8 bits | [v1.0](a8bit/v1.0/README.md) | sakman55 | permissão do autor | [`8bit.zip`](a8bit/v1.0/pedido/8bit.zip) (100,0 × 63,3 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288); RD4 e RD5 vão ao PH0 e ao PH4, como no núcleo (entradas, sem efeito) |
| `jaguar` | Atari Jaguar | [v1.0](jaguar/v1.0/README.md) | Cephiros | sem licença | [`SNS2Jag.zip`](jaguar/v1.0/pedido/SNS2Jag.zip) (103,7 × 71,5 mm, 2 cam., 1,2 mm) | D288 | serve com um fio (M1, D290): o SER do 74HC595 vai ao pino 31 do slot (sem ligação nas placas daqui), não ao 4 (D281, D288); fio do pad "To MD" ao dedo 4, passo a passo no README; sem v1.1 (sem licença) |
| `lynx` | Atari Lynx | [v1.0](lynx/v1.0/README.md) | partlyhuman | CC BY 4.0 | [`LYNXSNES_ADAPTER_1.zip`](lynx/v1.0/LYNXSNES_ADAPTER_1.zip) (90,1 × 55,1 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288); resolveu A12 a A19 e AUDIN do plano; o SWVCC (34) fica sem ligação |
| `astrocade` | Bally Astrocade | [v1.0](astrocade/v1.0/README.md) | sakman55 | permissão do autor | [`bally.zip`](astrocade/v1.0/pedido/bally.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm); [`bally-spacer.zip`](astrocade/v1.0/pedido/bally-spacer.zip) (100,0 × 83,1 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288), as duas placas |
| `jammer` | Bandai Little Jammer | [v1.0](jammer/v1.0/README.md) | sakman55 | permissão do autor | [`littlejammer.zip`](jammer/v1.0/pedido/littlejammer.zip) (100,0 × 42,5 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `jammerpro` | Bandai Little Jammer Pro | [v1.0](jammerpro/v1.0/README.md) | sakman55 | permissão do autor | [`littlejammerpro.zip`](jammerpro/v1.0/pedido/littlejammerpro.zip) (100,0 × 42,5 mm, 2 cam., 1,2 mm) | D272 | pede v1.1: SCLK no pino 28 do slot, não no 57 (D272), e regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) |
| `ws` | Bandai WonderSwan | [v1.0](ws/v1.0/README.md) | splash5 | sem licença | [`wonderswan_adapter_v2.zip`](ws/v1.0/pedido/wonderswan_adapter_v2.zip) (90,3 × 35,4 mm, 2 cam., 1,2 mm) | D288 | pede v1.1 com regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) (D268, H1); conferido contra os gerbers (D288): fechar o jumper do CLK do lado do pino 33 (PE5), não do pino 1 (M2, passo a passo no README) |
| `pcw` | Benesse Pocket Challenge W | [v1.0](pcw/v1.0/README.md) | sakman55 | permissão do autor | [`pcw-snes.zip`](pcw/v1.0/pedido/pcw-snes.zip) (100,0 × 56,5 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `loopy` | Casio Loopy | [v1.0](loopy/v1.0/README.md) | partlyhuman | CC BY 4.0 | [`OSCR_CASIO_LOOPY_ADAPTER_V2_COMBINED.zip`](loopy/v1.0/OSCR_CASIO_LOOPY_ADAPTER_V2_COMBINED.zip) (111,1 × 85,6 mm, 2 cam., 1,6 mm) | pendente | pede adaptador novo: este entra direto nos headers do OSCR HW5, que as placas daqui não têm, e o D5 e o D7 mudaram para os pinos 46 e 45 do slot SNES (D274) |
| `pv1000` | Casio PV-1000 | [v1.0](pv1000/v1.0/README.md) | sakman55 | permissão do autor | [`pv1000.zip`](pv1000/v1.0/pedido/pv1000.zip) (100,0 × 70,3 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `coleco` | ColecoVision | [v1.0](coleco/v1.0/README.md) | sakman55 | permissão do autor | [`colecovision.zip`](coleco/v1.0/pedido/colecovision.zip) (100,0 × 40,5 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `c64` | Commodore 64 | [v1.0](c64/v1.0/README.md) | sakman55 | permissão do autor | [`c64.zip`](c64/v1.0/pedido/c64.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D259 | pronto para pedir: conferido contra os gerbers (D259) |
| `vic20` | Commodore VIC-20 | [v1.0](vic20/v1.0/README.md) | sakman55 | permissão do autor | [`vic20.zip`](vic20/v1.0/pedido/vic20.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `arcadia` | Emerson Arcadia 2001 | [v1.0](arcadia/v1.0/README.md) | sakman55 | permissão do autor | [`arcadia2001.zip`](arcadia/v1.0/pedido/arcadia2001.zip) (100,0 × 63,0 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `channelf` | Fairchild Channel F | [v1.0](channelf/v1.0/README.md) | sakman55 | permissão do autor | [`fairchild.zip`](channelf/v1.0/pedido/fairchild.zip) (100,0 × 40,5 mm, 2 cam., 1,2 mm) | D288 | conferido contra os gerbers (D288); precisa do módulo elevador de 12 V (nota do autor no zip) |
| `supercan` | Funtech Super A'can | [v1.0](supercan/v1.0/README.md) | splash5 | sem licença | [`SuperAcanAdapter.zip`](supercan/v1.0/SuperAcanAdapter.zip) (100,3 × 39,0 mm, 2 cam., 1,2 mm) | D276 | pronto para pedir: conferido contra os gerbers (D276); entra no slot de NES de 72 pinos |
| `leapster` | LeapFrog Leapster | [v1.0](leapster/v1.0/README.md) | sakman55 | permissão do autor | [`leap.zip`](leapster/v1.0/pedido/leap.zip) (100,0 × 50,0 mm, 2 cam., 1,2 mm) | D278 | pede v1.1: SCL da EEPROM no pino 2 do slot, não no 57 (D278), e regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) |
| `odyssey2` | Magnavox Odyssey 2 | [v1.0](odyssey2/v1.0/README.md) | sakman55 | permissão do autor | [`odyssey2.zip`](odyssey2/v1.0/pedido/odyssey2.zip) (100,0 × 40,5 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `intellivision` | Mattel Intellivision | [v1.0](intellivision/v1.0/README.md) | sakman55 | permissão do autor | [`intellivision.zip`](intellivision/v1.0/pedido/intellivision.zip) (100,0 × 40,5 mm, 2 cam., 1,2 mm) | D265 | pronto para pedir: conferido contra os gerbers (D265) |
| `msx` | MSX | [v1.0](msx/v1.0/README.md) | sakman55 | permissão do autor | [`msx.zip`](msx/v1.0/pedido/msx.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D261 | pronto para pedir: conferido contra os gerbers (D261) |
| `ngp` | Neo Geo Pocket | [v1.0](ngp/v1.0/README.md), [**v1.1**](ngp/v1.1/README.md) | sanni (OSCR); v1.1 daqui | CC BY 4.0 | [`ngp_adapter.zip`](ngp/v1.0/ngp_adapter.zip) (64,8 × 37,3 mm, 2 cam., 1,2 mm); v1.1: [`ngp-v1.1-jlcpcb.zip`](ngp/v1.1/pedido/ngp-v1.1-jlcpcb.zip) (64,5 × 45,0 mm, 2 cam., 1,2 mm) | D288; v1.1: D301 | **use a v1.1**, com regulador de 3,3 V (o slot SNES daqui é 5 V fixo, D203); conferida contra os gerbers (D301), falta a revisão visual antes de pedir. O v1.0 põe 5 V no cartucho |
| `vb` | Nintendo Virtual Boy | [v1.0](vb/v1.0/README.md) | sakman55 | permissão do autor | [`vboy-snes.zip`](vb/v1.0/pedido/vboy-snes.zip) (100,0 × 67,0 mm, 2 cam., 1,2 mm) | D264 | pronto para pedir: conferido contra os gerbers (D264) |
| `pce` | PC Engine / TurboGrafx-16 | [v1.0](pce/v1.0/README.md) | SAVE-THE-HERO | CC BY 4.0 | [`PCE_GERBER_220823-pedido.zip`](pce/v1.0/pedido/PCE_GERBER_220823-pedido.zip) (100,0 × 75,0 mm, 2 cam., 1,2 mm) | D267 | pronto para pedir: conferido contra os gerbers (D267); testado pelo autor |
| `pokemini` | Pokémon Mini | [v1.0](pokemini/v1.0/README.md) | sakman55 | permissão do autor | [`pokemini.zip`](pokemini/v1.0/pedido/pokemini.zip) (100,0 × 65,0 mm, 2 cam., 1,2 mm) | D288 | pede v1.1 com regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) (D227); o resto conferido contra os gerbers (D288) |
| `rca2` | RCA Studio II | [v1.0](rca2/v1.0/README.md) | sakman55 | permissão do autor | [`rca.zip`](rca2/v1.0/pedido/rca.zip) (100,0 × 44,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `gg` | Sega Game Gear | [v1.0](gg/v1.0/README.md) | SAVE-THE-HERO, StarshadeRETRO | CC BY 4.0, BSD-3-Clause | [`gg-JLCPCB_rev2_.zip`](gg/v1.0/gg-JLCPCB_rev2_.zip) (83,5 × 51,7 mm, 2 cam., 1,2 mm); [`SMS-to-GG-AdapterGerber.zip`](gg/v1.0/SMS-to-GG-AdapterGerber.zip) (93,6 × 51,7 mm, 4 cam., 1,6 mm) | D302 | conferido pino a pino (D302). **`gg-JLCPCB_rev2_`** (slot Mega Drive, `--mapper 1`): **isolar o dedo B17 antes de usar**, senão duas saídas do Mega ficam em curto. **`SMS-to-GG`** (slot Master System, `--mapper 0`): pronto para pedir |
| `sms` | Sega Mark III (cartucho no slot Mega Drive) | [v1.0](sms/v1.0/README.md) | Ryurron | sem licença | [`MARK3toMD_adapter_GERBER-pedido.zip`](sms/v1.0/pedido/MARK3toMD_adapter_GERBER-pedido.zip) (83,5 × 55,0 mm, 2 cam., 1,2 mm) | D302 | pronto para pedir: conferido pino a pino (D302). Mark III e SG-1000 no slot Mega Drive, `--mapper 0`; ponte de solda em R3 e R4, os outros abertos |
| `ti99` | Texas Instruments TI-99/4A | [v1.0](ti99/v1.0/README.md) | sakman55 | permissão do autor | [`ti99.zip`](ti99/v1.0/pedido/ti99.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D273 | serve com corte e fio: o PCB liga o GRC (pino 27 do conector) ao pino 57 do slot, e o firmware o pulsa no pino 48 (PL7, D290). Corte a trilha que chega ao dedo 57 e ligue com um fio o dedo 48 (sem ligação no PCB) à trilha do GRC; sem isso a CROM lê e os GROMs não. Enquanto o núcleo roda, o firmware solta o CLK1 do Si5351 (D291), para um v1.0 sem o corte não pôr as duas saídas uma contra a outra. Precisa do módulo de −5 V (pad no próprio PCB) |
| `pyuuta` | Tomy Pyuuta | [v1.0](pyuuta/v1.0/README.md) | sakman55 | permissão do autor | [`pyuuta.zip`](pyuuta/v1.0/pedido/pyuuta.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: conferido contra os gerbers (D288) |
| `trs80` | TRS-80 Color Computer | [v1.0](trs80/v1.0/README.md) | sakman55 | permissão do autor | [`trs80.zip`](trs80/v1.0/pedido/trs80.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: o E (pino 6) vai ao pino 57 do slot e o firmware deixa o CLK1 do Si5351 parado em nível alto (D288, D289) |
| `vectrex` | Vectrex | [v1.0](vectrex/v1.0/README.md) | sakman55 | permissão do autor | [`Vectrex.Adapter.v0.2.zip`](vectrex/v1.0/Vectrex.Adapter.v0.2.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pronto para pedir: o /OE (pino 12) vai ao pino 57 do slot e o firmware deixa o CLK1 do Si5351 parado em nível baixo (D205, D288, D289) |
| `vsmile` | VTech V.Smile | [v1.0](vsmile/v1.0/README.md) | sakman55 | permissão do autor | [`vsmile.zip`](vsmile/v1.0/pedido/vsmile.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pede v1.1 com regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) (D228); o resto conferido contra os gerbers (D288) |
| `supervision` | Watara Supervision | [v1.0](supervision/v1.0/README.md) | sakman55 | permissão do autor | [`watara.zip`](supervision/v1.0/pedido/watara.zip) (100,0 × 40,8 mm, 2 cam., 1,2 mm) | D288 | pede v1.1 com regulador de 3,3 V no adaptador (o slot SNES daqui é 5 V fixo) (D218); o resto conferido contra os gerbers (D288), com L0 a L3 nos pinos 42 a 45 |

### Fora da regra: recriar

| Chave | Sistema | Original | Por quê | O que fazer |
|---|---|---|---|---|
| `cps3` | Capcom CPS3 | [herzmx/CPS3-OSCR-Adapter](https://github.com/herzmx/CPS3-OSCR-Adapter) (herzmx) | CC BY-SA 4.0: licença com obrigação de compartilhar igual, não permissiva | Desenhar do zero a partir da tabela do plano (`#adaptador-cps3`, D280), sem copiar o desenho do herzmx; gerar gerbers e pacote de pedido |

### Só link (não entram)

| Sistema | Arquivo | Por quê |
|---|---|---|
| Vectrex | [Vectrex.Adapter.zip](https://github.com/sanni/cartreader/files/12571082/Vectrex.Adapter.zip) (v0.1, sakman55) | Substituído pela v0.2 (o autor riscou o link; a v0.2 liga o /HALT ao +5V para o Pole Position) |
| Game Gear | [gg_adapter.zip](https://github.com/sanni/cartreader/files/10682784/gg_adapter.zip) (SAVE-THE-HERO) | Substituído pela rev2 (furos corrigidos) |
| PC Engine | [PCE_adapter_GERBER.zip](https://github.com/sanni/cartreader/files/8242599/PCE_adapter_GERBER.zip) (Ryurron) | D0 a D7 invertidos (D267) |
| PC Engine | [PCE_adapter_GERBER_2.zip](https://github.com/sanni/cartreader/files/8596209/PCE_adapter_GERBER_2.zip) (higashis) | Mesmas ligações do de SAVE-THE-HERO, que é CC BY 4.0 e foi testado: fica como alternativa |
| ColecoVision, Intellivision, PC Engine (3 em 1) | [IPC2S_RC1.zip](https://github.com/sanni/cartreader/files/10460184/IPC2S_RC1.zip) e [ctvintv.zip](https://github.com/sanni/cartreader/files/10460200/ctvintv.zip) (Cephiros) | VCC e GND ligados errado (comentário de fev. de 2025); o `ctvintv.zip` é só o projeto KiCad, sem gerbers |
| Casio Loopy | [loopy_adapter](https://github.com/sanni/cartreader/tree/master/hardware/loopy_adapter) (oficial) e os pacotes `_TOP` e `_BOTTOM` de partlyhuman | O oficial entra nos headers do HW5 (D274); o pacote `_COMBINED` guardado já tem as duas placas |
| Master System, N64 | adaptadores oficiais do OSCR | As placas daqui já têm esses slots |
| N64 | [jgazeley/n64cartreader](https://github.com/jgazeley/n64cartreader), [wolfre/usb-cart-reader](https://gitlab.com/wolfre/usb-cart-reader) | Leitores completos, não adaptadores |

## Licença e crédito

Conferido em 2026-12-07 (D286) em todas as fontes da seção 3 de `docs/historico/pesquisa-comunidade.md`: o conteúdo de cada zip (nenhum traz arquivo ou texto de licença), a serigrafia de cada PCB (renderizada a partir dos gerbers), o texto das discussões [#354](https://github.com/sanni/cartreader/discussions/354), [#345](https://github.com/sanni/cartreader/discussions/345) e [#614](https://github.com/sanni/cartreader/discussions/614), os PRs [#715](https://github.com/sanni/cartreader/pull/715) e [#337](https://github.com/sanni/cartreader/pull/337) e o arquivo de licença de cada repositório. O autor é quem postou o anexo, conferido no texto.

| Adaptadores | Autor | Licença ou permissão | Consequência para nós |
|---|---|---|---|
| Atari 2600, 5200, 7800 (v0.1 e v0.2), 8-bit; Bally Astrocade; Casio PV-1000; Channel F; ColecoVision; Commodore 64 e VIC-20; Intellivision; Leapster; Little Jammer e Little Jammer Pro; Virtual Boy; Pokémon Mini; Odyssey 2; Pocket Challenge W; TI-99; Tomy Pyuuta; TRS-80 CoCo; Vectrex (v0.1 e v0.2); V.Smile; MSX; Arcadia 2001; RCA Studio II (anexos da #354) | sakman55 ("skaman" no fórum do Arduino) | Nenhuma licença declarada. **Permissão escrita do autor**, respondendo a quem perguntou se podia fabricar e vender: "I wouldn't know what license applies. Everyone is free to use the designs as they see fit." ([2023-02-06](https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961)); pede que quem lucrar retribua ao sanni | Versionar, fabricar e modificar (v1.1) com crédito. A permissão é de fevereiro de 2023 e fala "dos designs" em geral; os anexos de junho de 2023 em diante (a maioria) vieram depois dela. Leitura razoável: vale para todos, mas não é uma licença formal |
| Atari Jaguar; IPC2S 3 em 1 (PC Engine, ColecoVision, Intellivision) com o projeto KiCad `ctvintv` (anexos da #354) | Cephiros | Nenhuma licença nem permissão | Só versionar sem mudança, com crédito; modificar só com permissão do autor. O do Jaguar se baseia no dumper de Jaguar de sakman55 e traz na serigrafia o logotipo "JAGUAR" da Atari (marca registrada). O 3 em 1 tem o erro de VCC e GND relatado em fev. de 2025 |
| Super A'can (PR #715) e WonderSwan v2 (PR #337) | splash5 | Nenhuma licença nem permissão | Como o de Cephiros |
| PC Engine `PCE_adapter_GERBER.zip` e `PCE_adapter_GERBER_2.zip`, Mark III para Mega Drive `MARK3toMD_adapter_GERBER.zip` (#345) | Ryurron; higashis | Nenhuma licença nem permissão | Como o de Cephiros |
| PC Engine `PCE_GERBER_220823.zip` (#345) | SAVE-THE-HERO | **CC BY 4.0**, no post e na serigrafia de baixo ("Created by modifying [Open Source Cartridge Reader] … Licensed under CC BY 4.0"); testado pelo autor | Livre com atribuição |
| Game Gear `gg_adapter.zip` e `gg-JLCPCB_rev2_.zip` (#354) | SAVE-THE-HERO | **CC BY 4.0** na serigrafia de baixo (conferida nas duas) | Livre com atribuição; a serigrafia de cima traz o logotipo "GAME GEAR" da Sega (marca registrada) |
| Atari Lynx e Casio Loopy improvisado (branches do fork) | partlyhuman | **CC BY 4.0** (post na #354 e `hardware/LICENSE.txt` do branch) | Livre com atribuição |
| Adaptadores oficiais (`loopy_adapter`, `n64_adapter`, `mastersystem_adapter`, `ngp_adapter.zip` etc.) | sanni e OSCR | **CC BY 4.0** (README do OSCR: hardware CC BY 4.0) | Livre com atribuição (a mesma das nossas placas) |
| Capcom CPS3 ([herzmx/CPS3-OSCR-Adapter](https://github.com/herzmx/CPS3-OSCR-Adapter)) | herzmx | **CC BY-SA 4.0** (`LICENSE.md`) | Livre com atribuição; **uma versão modificada tem que sair também em CC BY-SA 4.0** |
| SMS para Game Gear ([StarshadeRETRO/KiCadFiles](https://github.com/StarshadeRETRO/KiCadFiles)) | StarshadeRETRO | **BSD-3-Clause**; o logotipo Starshade fica fora da licença (uso pessoal até 5 placas por revisão; tirar para vender) | Livre; manter o aviso de copyright (texto em `gg/v1.0/README.md`) |
| N64 ([jgazeley/n64cartreader](https://github.com/jgazeley/n64cartreader)) | jgazeley | Hardware **CC BY 4.0** (README de `hardware/board`); firmware GPL-3.0 e BSD-2-Clause | Livre com atribuição |
| USB cart reader de N64 ([wolfre/usb-cart-reader](https://gitlab.com/wolfre/usb-cart-reader)) | wolfre | **BSD-3-Clause** | Livre; manter o aviso de copyright |

Regras que seguimos: todo arquivo entra **sem mudança** e com crédito (D262), e quem não declarou licença **sai a pedido do autor**. Desde a D287 (decisão do usuário, 2026-12-07) entram os arquivos **sem licença**, os de **licença permissiva** (CC BY 4.0, BSD) e os que o autor **liberou por escrito**; a v1.1 que precisar mudar um desses PCBs também segue essa regra. Os que ficam fora dela são **recriados** do zero, sem copiar o desenho (hoje só o CPS3, CC BY-SA 4.0). Logotipos de marca na serigrafia (Jaguar, Game Gear, Starshade) não entram na conta e ficam como estão no original. Atenção: "sem licença" quer dizer que o autor não deu permissão por escrito (os de Cephiros, splash5, Ryurron e higashis); a decisão de usar é do usuário. O zip do Virtual Boy traz a folha de dados do conector Harwin M50-390 (PDF do fabricante). Créditos gerais: `CREDITOS.md`.

## Fabricação

Os PCBs que encaixam no slot de SNES, de NES ou de Mega Drive têm **1,2 mm** (aviso do primeiro post da #354); as exceções estão na coluna do pacote (o Loopy de partlyhuman e o SMS-to-GG de StarshadeRETRO, 1,6 mm). Nenhum destes adaptadores foi montado nem testado com as nossas placas: **nunca rodou em hardware**.

## Conferência

`python3 tools/check_adaptador_fontes.py` confere que cada arquivo listado em `fontes.json` existe, tem o SHA-256 registrado e abre como zip, que cada pacote de pedido tem o conteúdo que o `tools/adaptador_pedido.py` tira do original, que cada pasta tem `README.md` com o autor e a origem, que cada chave conferida tem seção em `docs/planos/adaptadores.md` e que nenhum arquivo da pasta ficou fora da lista.
