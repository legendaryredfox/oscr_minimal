# Créditos

Este projeto existe porque outras pessoas abriram o trabalho delas. Aqui estão os projetos em que ele se baseia, quem os fez e a licença de cada um. As licenças deste repositório estão em `LICENSE.md`.

## Open Source Cartridge Reader (OSCR)

A base de tudo: hardware, firmware, pinagem e o código que lê cada cartucho. De **sanni e comunidade**.

| O quê | Origem | Licença | Onde entra aqui |
|---|---|---|---|
| Hardware (HW5, `six_slot_adapter`, adaptadores oficiais, `cic_adapter`) | <https://github.com/sanni/cartreader> (arquivado em 2026-06) | CC BY 4.0 | pinagem de todas as placas (`boards/*/docs/pinmap.md`), símbolos e footprints dos slots (`boards/_lib/`), slot Master System da `megadrive_sms` (do `mastersystem_adapter`) |
| Firmware atual | <https://github.com/oscartreader/oscr-firmware> | GPL v3 | `firmware/oscr/`: fork, com os núcleos chamados sem reescrever (`docs/referencia/fork-oscr.md`) |
| Firmware legado e a sua base de jogos | <https://github.com/sanni/cartreader> (`Cart_Reader/`) | GPL v3 | `database/oscr/` (24 mil CRC32) e consulta em `firmware/arquivo/` |
| Bases de jogos e tabela de chips de flash | <https://github.com/oscartreader/oscr-databases> | sem licença declarada | `database/oscr/json/` (D127, D135): busca do jogo pelo nome (NES, C64, MSX, Intellivision; CRC32 do PC Engine pela `pce.json`), identificação pelo CRC32 |
| Wiki | <https://github.com/sanni/cartreader/wiki> | — | montagem, gravação do PIC, calibração do Si5351, adaptadores |

Os núcleos de cada sistema têm autores próprios dentro do OSCR. A lista completa de agradecimentos do firmware fica no cabeçalho de `firmware/oscr/src/main.cpp` e é mantida como está. Os mais usados aqui:

- **sanni**: autor do OSCR (hardware e firmware).
- **skaman**: SNES ENHANCED, Famicom e os núcleos de Atari 2600, 5200, 7800 e 8 bits, Arcadia, Bally Astrocade, Commodore 64 e VIC-20, ColecoVision, Fairchild Channel F, Intellivision, Leapster, Little Jammer e Little Jammer Pro, MSX, Odyssey 2, Pocket Challenge W, Pokémon Mini, PV-1000, Pyuuta, RCA Studio II, TI-99, TRS-80, Virtual Boy, Vectrex, Watara Supervision e V.Smile.
- **splash5**: GB Smart, WonderSwan, Neo Geo Pocket e Super A'can.
- **partlyhuman**: Casio Loopy e Atari Lynx.
- **Tamanegi_taro**: PC Engine e Satellaview. **PsyK0p4T**: Sufami Turbo. **LuigiBlood**: SNES Game Processor RAM Cassette. **herzmx**: CPS3.
- **hkz** e **themanbehindthecurtain**: comandos de flashram do N64. **Andrew Brown** e **Peter Den Hartog**: protocolo do controle do N64. **libdragon**: checksum do controle do N64.
- **Angus Gratton**: CRC32. **Snes9x**: correção da SRAM do SuperFX. **insidegadgets**: GBCartRead. **RobinTheHood**: GameboyAdvanceRomDumper. **Gens-gs**: checksum do Mega Drive. **fceux**: cabeçalho iNES. **nocash**: o cartucho Nintendo Power do SFC. **MichlK**: o ROM Reader de Super Nintendo que deu origem ao OSCR.
- Biblioteca que o firmware do OSCR usa e que continua no fork: **Si5351Arduino** (etherkit, <https://github.com/etherkit/Si5351Arduino>, GPL v3), para o gerador de clock. As de SD (SdFat), LCD (u8g2), Neopixel, encoder, RTC e frequencímetro (FreqCount) saem do build, porque a placa não tem essas peças.

## Adaptadores da comunidade do OSCR

Os adaptadores de outros sistemas (F-20) seguem os PCBs que a comunidade publicou na discussão <https://github.com/sanni/cartreader/discussions/354> e na lista da wiki (<https://github.com/sanni/cartreader/wiki/List-of-user-created-Adapters>). Os autores são **sakman55** (a maioria), **partlyhuman**, **Cephiros**, **splash5**, **herzmx**, **SAVE-THE-HERO**, **Ryurron**, **higashis** e **StarshadeRETRO**. As tabelas de pinos de `docs/planos/adaptadores.md` foram tiradas dos núcleos do firmware; as do **Commodore 64**, do **MSX**, do **Virtual Boy** e do **Intellivision** também foram conferidas contra os gerbers desses PCBs (D259, D261, D264, D265). A do **PC Engine** saiu dos gerbers da discussão <https://github.com/sanni/cartreader/discussions/345>, de **Ryurron** (o primeiro), **higashis** (a correção da ordem de D0 a D7) e **SAVE-THE-HERO** (CC BY 4.0), porque o núcleo não tem quadro de pinagem (D267). Links por sistema: `docs/historico/pesquisa-comunidade.md`, seção 3. A licença é a de cada autor, conferida na D286 (tabela em `adaptadores/README.md`): os de partlyhuman e SAVE-THE-HERO são CC BY 4.0, o CPS3 de herzmx é CC BY-SA 4.0 e os oficiais seguem a do OSCR. Os anexos de sakman55 não declaram licença, mas o autor escreveu na discussão #354 que "Everyone is free to use the designs as they see fit"; os de Cephiros, splash5, Ryurron e higashis não declaram licença nem permissão; o SMS para Game Gear de StarshadeRETRO é BSD-3-Clause (Copyright (c) 2022, StarshadeRETRO; texto em `adaptadores/gg/v1.0/README.md`). Os gerbers estão em `adaptadores/` sem mudança, com autor, origem, licença e SHA-256 de cada arquivo em `adaptadores/fontes.json` e um pacote de pedido por adaptador (item F-21 de `docs/planos/pendencias.md`, D285 e D287): 38 arquivos de 36 sistemas. Os sem licença saem a pedido do autor. O CPS3 (CC BY-SA 4.0) não entra: vai ser desenhado do zero.

Outros adaptadores e pinagens consultados:

| Projeto | Autor | Para quê |
|---|---|---|
| <https://www.raphnet.net/electronique/sms_cartridge_programmer/index_en.php> | Raphaël Assénat (raphnet) | adaptador de Master System e SG-1000 (modos `SMSRaphnet` e `SG1000Raphnet`) |
| <https://forum.retrode.com> | Retrode | adaptadores `SMSRetrode` e `GGRetrode` |
| <https://github.com/StarshadeRETRO/KiCadFiles> | StarshadeRETRO | adaptador SMS para Game Gear (referência) |
| <https://github.com/sanni/cartreader/discussions/874> | comunidade do OSCR | adaptador de Game Gear com o conector do RetroSix |
| <https://www.retrosix.wiki> | RetroSix | pinagem do Game Gear e de outros consoles Sega |
| <https://www.smspower.org/maxim/Documents/Pinouts> | Maxim (SMS Power!) | pinagem do Master System, Mark III e SG-1000 |
| <https://dumping.guide> | colaboradores (CC BY-SA 4.0) | procedimentos de dumping por sistema |

## CIC do SNES e gravação do PIC

| O quê | Origem | Licença | Onde entra aqui |
|---|---|---|---|
| `snescic-lock-resync` (CIC lock do PIC12F629) | **sd2snes**, de Maximilian Rehkopf (ikari), <https://github.com/mrehkopf/sd2snes>, pasta `cic/` | GPL v2 (só) | `firmware/cic_rp2040/third_party/` (o `.hex` que vai no PIC e o interpretador do RP2040) |
| ardpicprog (gravador de PIC com Arduino) | Rhys Weatherley, <https://rweather.github.io/ardpicprog/> | GPL v3; circuitos e documentação CC BY-SA 2.5 | `tools/pic/uno/` e o shield `tools/pic/shield_uno/` |

## Bases de jogos

- **No-Intro** (<https://no-intro.org>): referência dos CRC32 para conferir os dumps.
- **NES 2.0 XML Database** (`nes20db.xml`, de NewRisingSun): mapper e tamanhos de jogos de NES e Famicom, quando o usuário carrega o arquivo.
- **libretro-thumbnails** (<https://github.com/libretro-thumbnails>): capas dos jogos, baixadas só quando o usuário pede; nenhuma vem neste repositório.

## Programas e bibliotecas

| Programa | Licença | Onde |
|---|---|---|
| Arduino AVR core e PlatformIO | LGPL 2.1 / Apache 2.0 | build do firmware |
| pyserial | BSD 3 cláusulas | `host/` |
| pytest | MIT | testes de `host/` |
| Kotlin e Compose Multiplatform (JetBrains) | Apache 2.0 | `gui/` |
| JetBrains Mono (The JetBrains Mono Project Authors, <https://github.com/JetBrains/JetBrainsMono>) | SIL OFL 1.1 (`gui/desktopApp/src/main/resources/fonts/OFL.txt`) | fonte de `gui/` |
| jSerialComm (Fazecast) | Apache 2.0 ou LGPL 3 | porta serial de `gui/` |
| KiCad | GPL 3 (ferramenta; os projetos são deste repositório) | `boards/` |
| Freerouting | GPL 3 (ferramenta) | roteamento de parte das placas |

Faltou alguém? Abra uma issue ou um pull request (`CONTRIBUTING.md`).
