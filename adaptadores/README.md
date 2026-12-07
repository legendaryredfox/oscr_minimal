# Adaptadores de outros sistemas (F-21)

Os sistemas da F-20 (Commodore 64, MSX, Atari, Intellivision e os outros) não têm slot próprio nas nossas placas: entram por um **adaptador** encaixado num slot que já existe (quase sempre o de SNES). Esta pasta guarda os PCBs desses adaptadores, publicados pela comunidade do OSCR, com o crédito de cada autor. A pinagem de cada adaptador e a decisão que o fechou estão em `docs/planos/adaptadores.md` (âncora `#adaptador-<chave>`).

## Organização

```
adaptadores/
├── fontes.json            # origem de cada arquivo: URL, autor, licença, SHA-256, data, decisão que o conferiu
└── <chave>/               # mesma chave do sistema no protocolo e na CLI (c64, msx, ...)
    ├── v1.0/              # o mínimo que funciona com as nossas placas: o PCB original, sem mudança, quando a conferência pino a pino passa
    │   ├── <arquivo>.zip  # exatamente como foi baixado (gerbers, fotos, nota do conector)
    │   └── README.md
    └── v1.1/              # (quando houver) os opcionais ou a adaptação necessária
```

A mesma filosofia das placas (`boards/README.md`): **v1.0** é o mínimo que funciona; **v1.1** traz opcionais ou a adaptação necessária (por exemplo, um adaptador de 3,3 V no slot SNES de 5 V fixo).

## Licença e crédito

Conferido em 2026-12-07 (D286) em todas as fontes da seção 3 de `docs/historico/pesquisa-comunidade.md`: o conteúdo de cada zip (nenhum traz arquivo ou texto de licença), a serigrafia de cada PCB (renderizada a partir dos gerbers), o texto das discussões [#354](https://github.com/sanni/cartreader/discussions/354), [#345](https://github.com/sanni/cartreader/discussions/345) e [#614](https://github.com/sanni/cartreader/discussions/614), os PRs [#715](https://github.com/sanni/cartreader/pull/715) e [#337](https://github.com/sanni/cartreader/pull/337) e o arquivo de licença de cada repositório. O autor é quem postou o anexo, conferido no texto.

| Adaptadores | Autor | Licença ou permissão | Consequência para nós |
|---|---|---|---|
| Atari 2600, 5200, 7800 (v0.1 e v0.2), 8-bit; Bally Astrocade; Casio PV-1000; Channel F; ColecoVision; Commodore 64 e VIC-20; Intellivision; Leapster; Little Jammer e Little Jammer Pro; Virtual Boy; Pokémon Mini; Odyssey 2; Pocket Challenge W; TI-99; Tomy Pyuuta; TRS-80 CoCo; Vectrex (v0.1 e v0.2); V.Smile; MSX; Arcadia 2001 (anexos da #354) | sakman55 ("skaman" no fórum do Arduino) | Nenhuma licença declarada. **Permissão escrita do autor**, respondendo a quem perguntou se podia fabricar e vender: "I wouldn't know what license applies. Everyone is free to use the designs as they see fit." ([2023-02-06](https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961)); pede que quem lucrar retribua ao sanni | Versionar, fabricar e modificar (v1.1) com crédito. A permissão é de fevereiro de 2023 e fala "dos designs" em geral; os anexos de junho de 2023 em diante (a maioria) vieram depois dela. Leitura razoável: vale para todos, mas não é uma licença formal |
| Atari Jaguar; IPC2S 3 em 1 (PC Engine, ColecoVision, Intellivision) com o projeto KiCad `ctvintv` (anexos da #354) | Cephiros | Nenhuma licença nem permissão | Só versionar sem mudança, com crédito; modificar só com permissão do autor. O do Jaguar se baseia no dumper de Jaguar de sakman55 e traz na serigrafia o logotipo "JAGUAR" da Atari (marca registrada). O 3 em 1 tem o erro de VCC e GND relatado em fev. de 2025 |
| Super A'can (PR #715) e WonderSwan v2 (PR #337) | splash5 | Nenhuma licença nem permissão | Como o de Cephiros |
| PC Engine `PCE_adapter_GERBER.zip` e `PCE_adapter_GERBER_2.zip` (#345) | Ryurron; higashis | Nenhuma licença nem permissão | Como o de Cephiros |
| PC Engine `PCE_GERBER_220823.zip` (#345) | SAVE-THE-HERO | **CC BY 4.0**, no post e na serigrafia de baixo ("Created by modifying [Open Source Cartridge Reader] … Licensed under CC BY 4.0"); testado pelo autor | Livre com atribuição |
| Game Gear `gg_adapter.zip` (#354) | SAVE-THE-HERO | **CC BY 4.0** na serigrafia de baixo | Livre com atribuição; a serigrafia de cima traz o logotipo "GAME GEAR" da Sega (marca registrada) |
| Atari Lynx e Casio Loopy improvisado (branches do fork) | partlyhuman | **CC BY 4.0** (post na #354 e `hardware/LICENSE.txt` do branch) | Livre com atribuição |
| Adaptadores oficiais (`loopy_adapter`, `n64_adapter`, `mastersystem_adapter` etc.) | sanni e OSCR | **CC BY 4.0** (README do OSCR: hardware CC BY 4.0) | Livre com atribuição (a mesma das nossas placas) |
| Capcom CPS3 ([herzmx/CPS3-OSCR-Adapter](https://github.com/herzmx/CPS3-OSCR-Adapter)) | herzmx | **CC BY-SA 4.0** (`LICENSE.md`) | Livre com atribuição; **uma versão modificada tem que sair também em CC BY-SA 4.0** |
| SMS para Game Gear ([StarshadeRETRO/KiCadFiles](https://github.com/StarshadeRETRO/KiCadFiles)) | StarshadeRETRO | **BSD-3-Clause** | Livre; manter o aviso de copyright |
| N64 ([jgazeley/n64cartreader](https://github.com/jgazeley/n64cartreader)) | jgazeley | Hardware **CC BY 4.0** (README de `hardware/board`); firmware GPL-3.0 e BSD-2-Clause | Livre com atribuição |
| USB cart reader de N64 ([wolfre/usb-cart-reader](https://gitlab.com/wolfre/usb-cart-reader)) | wolfre | **BSD-3-Clause** | Livre; manter o aviso de copyright |

Regras que seguimos: todo arquivo entra **sem mudança** e com crédito (D262); os sem licença **saem a pedido do autor**. O primeiro post da #354 (sanni) avisa que os adaptadores podem ter licença diferente da do OSCR e pede a aprovação do criador antes de modificar ou vender: para os de sakman55 essa aprovação já está no texto acima; para os de Cephiros, splash5, Ryurron e higashis, **uma v1.1 que mude o PCB espera a permissão do autor**. Outros pontos: o zip do Virtual Boy traz a folha de dados do conector Harwin M50-390 (PDF do fabricante); os logotipos de marca (Jaguar, Game Gear) ficam como estão no original. Créditos gerais: `CREDITOS.md`.

## Fabricação

Os PCBs que encaixam no slot de SNES (ou de NES e N64) precisam de **1,2 mm** de espessura (aviso do primeiro post da discussão). Nenhum destes adaptadores foi montado nem testado com as nossas placas: **nunca rodou em hardware**.

## Conferência

`python3 tools/check_adaptador_fontes.py` confere que cada arquivo listado em `fontes.json` existe, tem o SHA-256 registrado e abre como zip, que cada pasta tem `README.md` com o autor e a origem, que cada chave tem seção em `docs/planos/adaptadores.md` e que nenhum arquivo da pasta ficou fora da lista.

| Chave | Sistema | Versão | Autor | Conferência pino a pino |
|---|---|---|---|---|
| `c64` | Commodore 64 | [v1.0](c64/v1.0/README.md) | sakman55 | D259 |
| `msx` | MSX | [v1.0](msx/v1.0/README.md) | sakman55 | D261 |
