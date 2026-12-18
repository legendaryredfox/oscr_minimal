# Funções do OSCR original e onde cada uma mora neste projeto

**Meta (decisão do usuário, 2026-11-03):** ter **todas as funções do OSCR original**. As **únicas** que não entram nas placas são os **botões de operação sem computador** (modo standalone) e o **cartão SD** (o usuário corrigiu uma primeira leitura mais ampla). Parte das funções vai para o computador, que faz o papel da interface e do armazenamento. Levantado em 2026-11-03 lendo os menus e as funções públicas de `firmware/oscr/src/cores/*.cpp` (upstream, commit `d9cb26a`). **Nada disto rodou em hardware.**

## Como dividir firmware e PC

| Fica no firmware (depende do barramento ou de tempo) | Vai para o PC |
|---|---|
| Leitura de ROM e save, laços de endereço e dado | Menus (no lugar dos botões e da tela do aparelho), escolha de sistema, mapper, tamanhos e tipo de chip |
| Apagar e gravar flash: esperas de microssegundos, polling de dados, verificação byte a byte | Escolha e leitura de arquivo (no lugar do cartão SD), cabeçalho iNES, conferência de tamanho antes de gravar |
| Protocolos seriais do cartucho (EEPROM do Mega Drive e do GBA, MBC7, RTC) | Banco de dados (CRC32, nome do jogo, mapper e tamanhos), nome do arquivo |
| Sequências de registrador de cada mapper | Backup do save antes de gravar, verificação depois (reler e comparar), relatório, log |
| Calibração do Si5351, ligar o cartucho | Avisos de segurança (3,3 V, um cartucho por vez), confirmações |

Regra: nada que precise de resposta em microssegundos atravessa a serial (1 Mbaud, ida e volta de milissegundos). Laços de programação de flash ficam no firmware; o PC decide **o que** gravar e confere **depois**.

Legenda: ✅ feito (compila, nunca rodou) · 🔧 em andamento · ⬜ a fazer · ➖ não se aplica a esta placa.

## SNES / SFC

| Função do OSCR | Onde | Estado |
|---|---|---|
| Ler ROM (LoROM, HiROM, ExHiROM, SA-1, SuperFX, S-DD1, SPC7110, Cx4...) | firmware | ✅; **em hardware (D244, D245):** LoROM (Super Return of the Jedi) e HiROM (Donkey Kong Country 2) conferem com o No-Intro |
| Ler e gravar SRAM | firmware | ✅ (conferência no PC); ler em hardware: save de 2 KB do DKC2 (D245); gravar nunca rodou no SNES |
| Usar cabeçalho / 4 MB LoROM / 4 MB HiROM / 6 MB ExROM (configuração de tamanho) | PC (`--prg`) | ✅ |
| Teste de RAM (Test RAM) | firmware (`eraseSRAM`) + PC (backup e restauração) | ✅ `ram-test` (D178; nunca rodou) |
| Flash repro: CFI LoROM e HiROM, **1x 2 MB e 1x 4 MB** | firmware (laço) + PC (arquivo, chip) | ✅ `WRITE_ROM` (D79; nunca rodou); conferência por leitura de volta |
| Flash repro: CFI 2x 2 MB, 2x 4 MB, 4x 2 MB, 1x 8 MB | firmware (laço) + PC (reordena a ROM) | ✅ `WRITE_ROM` (D82; nunca rodou) |
| Flash repro: LoROM/HiROM (P0), ExLoROM/ExHiROM (P1), tipos 29F032, 29F1610, LH28F0XX, 29F1601, 29LV640, 29F800, 29GL, E28FXXXJ3A | firmware (funções do `menuFlash8`) + PC (tipo do flash) | ✅ `WRITE_ROM` (D82; nunca rodou) |
| SF Memory Cassette (SFM): ler jogo, flash, mapeamento, trocar jogo | firmware + PC | ✅ ler (`--accessory sfm-game-N`, `sfm-flash`, `sfm-map`; a troca de jogo é feita antes de ler; D187, nunca rodou); ✅ gravar flash e mapeamento (`rom-write -s snes --chip sfm-flash` e `sfm-map`, D190, destrutivo, com backup; nunca rodou); ⬜ trocar de jogo ao gravar |
| Satellaview BS-X: ler e gravar Memory Pack, ler e gravar SRAM | firmware + PC | ✅ ler o Memory Pack (`bsx-pack`, 1 MB) e ler e gravar a SRAM (`bsx-sram`, 32 KB) (D187, nunca rodou); ✅ gravar o Memory Pack (`rom-write -s snes --chip bsx-pack`, D190, destrutivo, com backup; nunca rodou) |
| Sufami Turbo: ler slot A e B | firmware | ✅ `dump --accessory sufami-a/b` (D178; nunca rodou) |
| Game Processor RAM (GPC): ler e gravar 512 KB | firmware | ✅ `save-read/save-write --accessory gpc` (D178; nunca rodou) |
| Calibrar o relógio (Si5351) | firmware + PC | ✅ `clock-cal` grava o fator na EEPROM (D167); calibrar de verdade pede frequencímetro |
| Cx4, SA-1, S-DD1 etc. com chip especial | firmware | ✅ (ler) |

## NES / Famicom

| Função do OSCR | Onde | Estado |
|---|---|---|
| Ler ROM iNES (PRG + CHR) e ler PRG/CHR separados (raw) | firmware (+ PC monta o iNES) | ✅ iNES e raw (`dump --raw`, D173) |
| Ler e gravar PRG-RAM (save) | firmware | ✅ mappers 1, 4, 5, 69, 118, 155; EEPROM dos mappers 16 e 159, Namco 163 (19) e Taito X1 (80, 82) em D184 (sem cartucho); ⬜ o resto |
| Escolher mapper, tamanhos e RAM (menu + banco CRDB) | **PC** (campos e base NES 2.0) | ✅ |
| Identificar por CRC32 | **PC** (base No-Intro / NES 2.0) | ✅ |
| Navegar a base de dados | **PC** | ✅ (busca) |
| Mappers de leitura além dos já ligados (lista em `docs/referencia/uso.md` seção 3; o upstream trata mais de 100) | firmware | ⬜ clones de MMC3 e multicartuchos, só com o cartucho (`docs/referencia/limites.md`) |
| Flash repro: NES Maker (SST 39SF010A/020A/040, mapper 30) | firmware (laço) + PC (arquivo) | ✅ `WRITE_ROM` (D77; nunca rodou); conferência por leitura de volta (D78) |
| Flash repro: A29040B (mapper 0, PRG e CHR) | firmware + PC | ✅ `WRITE_ROM` (D77; nunca rodou); conferência por leitura de volta (D78) |
| EEPROM 24C01/24C02 dos mappers 159 e 16 (ler e gravar) | firmware | ✅ (D184, sem cartucho) |

## Mega Drive / Genesis

| Função do OSCR | Onde | Estado |
|---|---|---|
| Ler ROM (tamanho pelo cabeçalho, forçar tamanho, SSF2) | firmware | ✅; **em hardware (D243, D245):** Rolling Thunder 2 e Metal Gear (checksum do cabeçalho confere) |
| Ler e gravar SRAM e EEPROM serial (38 checksums do OSCR) | firmware | ✅; **SRAM lida e gravada em hardware (D245):** save de 32 KB do Metal Gear, gravado alterado e restaurado, os dois conferidos; EEPROM nunca rodou |
| Sonic & Knuckles lock-on (Sonic 1, 2, 3 ou outro jogo encaixado), SVP (Virtua Racing) | firmware | ✅ o `readROM` do OSCR já trata; `DETECT` soma o jogo encaixado (D180; nunca rodou) |
| Sega CD RAM (BRAM): ler e gravar | firmware | ✅ `READ_SAVE` e `WRITE_SAVE` com `save_type` 5 (D179; nunca rodou) |
| Realtec (ler) | firmware | ✅ `DUMP_ROM` chama `readRealtec` quando o `DETECT` acha o mapeador (D179; nunca rodou) |
| Flash repro: MX29F1610 (2 MB) e S29GL064N (4 MB), apagar e gravar | firmware + PC | ✅ `WRITE_ROM` (D81); conferência por leitura de volta. **S29GL064N validado em hardware (D245, D246):** cartucho tipo md rewriter (`017E1001`) e KY Technology (`017E1000`) gravados e conferidos; MX29F1610 nunca rodou |
| Flash repro além do OSCR: M29W320/640, MX29LV320/640, SST39VF320x/640x, MX29L3211 (5555h), Intel PA28F400, LH28F320BJE, AM29F800; ROM até 8 MB; limites de tempo | firmware + PC | ✅ `WRITE_ROM` (D86; nunca rodou em chip; testado no PC contra modelo). Não vem do OSCR: o `Flash.cpp` usa o barramento do SNES |

## Game Boy Advance

| Função do OSCR | Onde | Estado |
|---|---|---|
| Ler ROM | firmware | ✅ |
| Ler e gravar save: SRAM, FRAM, Flash 64/128 KB, EEPROM 512 B e 8 KB | firmware | ✅ |
| Tipo de save (menu "Set save type") | **PC** (`--mapper`, dica pela ROM) | ✅ |
| Flash repro: Intel 4000L0YBQ0 e 4400L0ZDQ0, MSP55LV128(N), MX29GL128E, PC28F256M29, M29W128GH | firmware + PC | ✅ `WRITE_ROM` (D83; nunca rodou); conferência por leitura de volta |
| 369-in-1: gravar 256 MB e por bloco (offset) | firmware + PC | ✅ `WRITE_ROM` com `--block369` (D83); a conferência não alcança o bloco N |
| 369-in-1: ler 256 MB e por offset | firmware + PC | ✅ `DUMP_ROM` com `--block369` (D174; nunca rodou) |
| GBA Repro (3 V) via slot GB (item do menu GB do OSCR: chama `reproMenu` e `repro369in1Menu` do núcleo GBA) | firmware + PC | ✅ o mesmo caminho do GBA (`WRITE_ROM` e `--block369`, sistema 5): aqui só há o slot GBA, e o GB entra por adaptador (D175) |

## Game Boy / Game Boy Color (adaptador no slot GBA, 3,3 V)

| Função do OSCR | Onde | Estado |
|---|---|---|
| Relógio (RTC) do MBC3: ler e acertar (`gb-rtc`; código próprio, o OSCR não lê o RTC) | firmware + PC | ✅ D192, `-i` D193 (nunca rodou em cartucho) |
| Ler ROM, ler e gravar SRAM (sem mapper, MBC1, 1M, 2, 3, 5, 6, 7, MMM01, TAMA5, Camera) | firmware | ✅ (MBC6 só leitura) |
| Flash do MBC6 (`save-write` grava SRAM de 32 KB + Flash de 1 MB pela `writeSRAMFLASH_MBC6` do OSCR), ROM do TAMA5 (`readROM` do OSCR já troca o banco do TAMA5) | firmware | ✅ já ligado no `GB::writeSave`/`readROM` (D186 conferiu; **destrutivo e nunca rodou**); ✅ RTC do MBC3 (o OSCR não tem): `gb-rtc` lê e grava (D192, D193) |
| Flash repro: 29F/39SF (DIY MBC3, DIY MBC5, HDR MBC30, HDR GB Cam 1º e 2º jogo, Orange FM, 39SF MBC5) e CFI | firmware + PC | ✅ `WRITE_ROM` (D84; nunca rodou); conferência por leitura de volta |
| Flash repro: CFI + save | PC (`rom-write` e depois `save-write`) | ✅ em dois comandos (D84) |
| GB Smart (ler e gravar a flash de 4 MB) | firmware + PC | ✅ ler (`DUMP_ROM` do GB com `mapper` 6, D186) e gravar (`rom-write --chip gb-smart`, D189; destrutivo, nunca rodou); ✅ Game Menu: lista, ROM e save de cada jogo (sistema `gbsmart`, D249; nunca rodou) |
| NPower GB Memory (ler e gravar ROM e mapeamento) | firmware + PC | ✅ ler (`mapper` 4 e 5, D186) e gravar (`rom-write --chip gb-memory` e `gb-memory-map`, D189; destrutivo, nunca rodou); ✅ menu do OSCR como sistema `gbmem`: ID da flash, apagar com conferência do branco (`gbmem-erase`), branco conferido no PC, lista e extração dos jogos no PC (D250; nunca rodou). O `switchGame` do OSCR (trocar o jogo mapeado sem gravar) não está no menu do OSCR e não foi exposto |
| Mega Memory, GBC GameShark, Pelican (ler e gravar) | firmware + PC | ✅ ler (`mapper` 2, 3 e 1, D186) e gravar (`rom-write --chip gb-megamem`, `gb-gameshark`, `gb-pelican`, D188; destrutivo, nunca rodou; o Codebreaker usa o Pelican) |

## Programador de flash genérico (`Flash.cpp`)

| Função do OSCR | Onde | Estado |
|---|---|---|
| Flash de 8 bits (adaptador de flash e PLCC32 para SNES): ID, ler, apagar, gravar | firmware (funções do `menuFlash8`) + PC (tipo do flash) | ✅ sistema 7 (D85; nunca rodou) |
| Flash de 16 bits: ID, ler, apagar, gravar | firmware (funções do `menuFlash16`) + PC | ✅ sistema 7 (D85; nunca rodou) |
| EPROM 27C322: ler, gravar, conferir branco | firmware (funções do `menuEPROM`) + PC | ✅ sistema 7 (D85; nunca rodou) |
| Blank check, verificar, imprimir os primeiros bytes | PC (lê o chip e compara) | ✅ `flash-blank`, conferência do `flash-write`, `flash-read` (D85) |
| CFI do SNES, GB e flash repro de cada sistema | por sistema | ✅ nas seções de cada sistema (D79 a D84) |

## Gravação de ROM: o que já existe e o que falta

O protocolo ganhou `WRITE_ROM` (`0x0B`), D77 (`docs/referencia/protocolo.md` seção 9; CLI `rom-write`; botão "Gravar ROM" na GUI). Regra de implementação: **chamar as funções do OSCR original** (habilitando o núcleo em `user.ini`) e escrever código próprio só nas costuras. O desenho vale para todos os chips acima:
1. O PC manda `WRITE_ROM` com o sistema, o tamanho e as opções (chip, tamanhos).
2. O firmware roda `rom_prepare` **antes** do primeiro `ACK`: confere o ID do chip e apaga o que for preciso. Só então o PC manda os blocos (a UART do AVR tem 64 bytes e perderia dados durante um apagamento de segundos).
3. `stream_write_rom` consome os blocos e programa com verificação byte a byte, com **limite de tempo** (o OSCR original espera para sempre num chip que não responde).
4. Chip não reconhecido: `ERRO 0x000B`. Nada é gravado.

Cada chip novo é uma rotina em `firmware/oscr/src/dumper/` copiada da sequência do OSCR, mais uma entrada na lista de chips do PC.

## Família Sega de 8 bits (D137)

| Função do OSCR (`N64.cpp`, D158) | Estado |
|---|---|
| N64: ler o cabeçalho (`idCart`: CRC1, código, título), ler a ROM (`readRom`, 1 a 64 MB informados pelo PC) | ✅ código; nunca rodou em hardware |
| N64: ler e gravar SRAM, FlashRAM e EEPROM (`readSave`, `writeSave`) | ✅ código; nunca rodou em hardware; a conferência é do PC |
| N64: gravar ROM em flash repro (`flashRepro`) | ✅ `WRITE_ROM` (D176; nunca rodou em chip); conferência por leitura de volta |
| N64: Gameshark e Xplorer 64 (`flashGameshark`, `flashXplorer`) | ✅ `WRITE_ROM` chip 2 e 3 e backup por `DUMP_ROM` (D177; nunca rodou); o Xplorer 64 recebe o arquivo reordenado pelo PC |
| N64: Controller Pak (`readMPK`, `writeMPK`), teste de controle | ⬜ (sem protocolo; o Controller Pak precisa do conector do controle, que a placa não tem) |

| Função do OSCR (`SMS.cpp`) | Estado |
|---|---|
| Master System / Mark III: ler ROM (tamanho pelo cabeçalho ou informado), ler e gravar SRAM | ✅ código; nunca rodou em hardware |
| Game Gear (adaptadores Retrode e Retron 3in1) | ✅ código; nunca rodou em hardware |
| SG-1000 (adaptador Raphnet): ler ROM | ✅ código; nunca rodou em hardware |
| Escolher o tamanho da ROM no menu | ✅ `--prg` / campo de tamanho |
| Atualizar a leitura do cartucho (`Refresh`) | ✅ cada comando lê o cabeçalho de novo |

## Ferramentas da placa

| Função do OSCR | Estado |
|---|---|
| Autoteste (`SelfTest.cpp`): curtos entre pinos e com GND, pull-up do D7, Si5351 | ✅ `SELFTEST` (P-12, D152): o núcleo é chamado direto; `selftest` nas duas CLIs e cartão na GUI; nunca rodou em hardware. A parte de tensões (`testVoltages`) só existe no HW com ATmega onboard e não entra |

## Outros sistemas do OSCR (stubs na GUI)

**ColecoVision: ler ROM ✅ (D201), Neo Geo Pocket ✅ (D202), Vectrex ✅ (D205) Atari 2600 ✅ (D206), Atari 5200 ✅ e Atari 7800 ✅ (D209), Atari 8 bits ✅ e Atari Lynx ✅ (D210), Atari Jaguar ✅ ROM, EEPROM e Memory Track (D211, D212), Arcadia 2001 ✅ (D215), RCA Studio II ✅ (D216), Tomy Pyuuta ✅ (D217), Watara Supervision ✅ (D218), Casio PV-1000 ✅ (D219), Bally Astrocade ✅ (D223), Fairchild Channel F ✅ ROM e Read 16K (D224), Magnavox Odyssey 2 ✅ (D226), Pokémon Mini ✅ (D227), V.Smile ✅ (D228), MSX ✅ ROM e SRAM (D230), TRS-80 Color Computer ✅ (D248), Commodore VIC-20 ✅ (D256), Commodore 64 ✅ (D257), Bandai Little Jammer ✅ (D263), Nintendo Virtual Boy ✅ ROM e SRAM (D264), Intellivision ✅ ROM pelo mapper (D265), PC Engine / TurboGrafx-16 ✅ ROM (HuCard e TurboChip, tamanho detectado ou forçado) e Tennokoe Bank (D267) e gravação dos HuCards repro de flash (D305), WonderSwan / WonderSwan Color / Pocket Challenge V2 ✅ ROM e SRAM ou EEPROM (D268) e gravação do sistema do WonderWitch (D306), Benesse Pocket Challenge W ✅ ROM (single e multi-pack) e SRAM (D269), Little Jammer Pro ✅ ROM das duas flashes SPI (D272), TI-99/4A ✅ CROM (Normal, MBX, TI-CALC) e GROMs 3 a 7 (D273), Casio Loopy ✅ ROM e SRAM, ler e gravar; o "Format SRAM" é gravar um save só de zeros (D274), Super A'can ✅ ROM, SRAM e UM6650, ler e gravar, e gravação da flash dos repro (D276, D277), LeapFrog Leapster ✅ ROM (4, 8 ou 16 MB) e save na EEPROM ou na flash 39VF040, ler e gravar (D278), Capcom CPS3 ✅ BIOS do cartucho e SIMMs de 32/128 e 64 Mbit, ler, apagar e gravar (D280, no slot Mega Drive), GB Smart Card ✅ Game Menu (D249), GB Memory Module ✅ menu (D250); código, nunca rodou em hardware; adaptadores não projetados.** Pinagem de cada adaptador: `docs/planos/adaptadores.md`.

✅ Nenhum sistema do OSCR falta (D280). Satellaview e SF Memory não entram como sistemas próprios: no OSCR são submenus do SNES, e aqui são acessórios do SNES (`--accessory bsx-*` e `sfm-*`, linhas acima; D271).
