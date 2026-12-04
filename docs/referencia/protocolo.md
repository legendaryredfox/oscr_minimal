# Protocolo serial — oscr_minimal

Versão do protocolo: **1**. Escrito antes da implementação (`CLAUDE.md`, seção 9). Quem implementa (firmware, `host/`, `gui/`) deve seguir este documento; os vetores de teste da seção 9 valem para todos.

## 1. Camada física

- USB serial do Mega (CH340 ou ATmega16U2), 8 bits, sem paridade, 1 stop bit, sem controle de fluxo.
- **Recepção no AVR (D245):** a fila de recepção da UART tem **1024 bytes** (`-D SERIAL_RX_BUFFER_SIZE=1024` no ambiente `SerialASCII`), maior que o maior quadro (530 bytes). A 1.000.000 baud chega um byte a cada 10 µs (160 ciclos do AVR) e o laço de recepção não acompanha um bloco inteiro: com os 64 bytes padrão, um `DATA` de 512 bytes do PC transbordava e se perdia (achado na bancada, 2026-11-27). O CRC32 da carga é calculado depois do último byte do quadro. Numa escrita (`WRITE_SAVE`, `WRITE_ROM`), o dispositivo espera o próximo quadro por até **25 s** (D246), mais que os 10 s em que o PC reenvia um bloco sem resposta. Antes eram 5 s, e um bloco corrompido matava a gravação antes do reenvio. Como o PC só manda um quadro depois da resposta do anterior (janela de 1), a fila nunca guarda mais de um quadro.
- **Baud padrão 1.000.000.** Fallbacks: **500.000** e **115.200** (H-3, D166). O host tenta 1.000.000, manda `INFO`, espera 500 ms; sem resposta, tenta 500.000 e depois 115.200 (`--baud` fixa um só; na GUI o escolhido vai primeiro). O firmware abre a serial em **um** baud, escolhido na compilação (`OSCR_DUMPER_BAUD` em `src/dumper/Dumper.cpp`, padrão 1.000.000); uma compilação com `-DOSCR_DUMPER_BAUD=500000` ou `115200` só é achada pelo fallback correspondente. Os 500.000 bauds são exatos no Mega a 16 MHz; a imagem de `firmware/images/` continua só em 1.000.000.
- Ordem de bytes: **little-endian** em todos os campos numéricos.

## 2. Quadro (frame)

```
offset  tamanho  campo
0       2        magia: 0xA5 0x5A
2       1        tipo
3       1        seq        número de sequência (0..255); a resposta repete o seq do pedido
4       2        len        tamanho do payload (0..1024)
6       len      payload
6+len   4        crc32      CRC32 (IEEE 802.3, igual ao zlib) dos bytes de "tipo" até o fim do payload
```

- Tamanho máximo do quadro: 6 + 1024 + 4 = **1034 bytes**.
- Quadro inválido (CRC ruim, `len` > 1024, truncado): descarte e procure a próxima magia. Não responda a um quadro corrompido; o outro lado reenvia por tempo esgotado (seção 7).
- Tempo máximo entre bytes de um quadro: 200 ms. Tempo de espera por resposta: 1.000 ms, exceto durante `DETECT`/leitura real (até 10.000 ms).

## 3. Tipos de quadro

### Host → dispositivo

| Tipo | Nome | Payload |
|---|---|---|
| `0x01` | `INFO` | vazio |
| `0x02` | `DETECT` | `u8 sistema`; opcional, só no sistema 7: `u16 chip`, `u16 prg_kb`, `u16 chr_kb` (D85) |
| `0x03` | `DUMP_ROM` | `u8 sistema`, `u16 bloco` (0 = padrão 512); opcional, só NES/Famicom: `u16 mapper`, `u16 prg_kb`, `u16 chr_kb` (0 = automático/NROM) |
| `0x04` | `READ_SAVE` | `u8 sistema`, `u16 bloco` (0 = padrão 512) |
| `0x05` | `WRITE_SAVE` | `u8 sistema`, `u32 tamanho`, `u16 bloco` (0 = padrão 512); opcional, NES/Famicom: `u16 mapper`, `u16 0`, `u16 0` |
| `0x06` | `ACK` | `u32 offset` do bloco confirmado |
| `0x07` | `NAK` | `u32 offset` do bloco que precisa ser reenviado |
| `0x08` | `ABORT` | vazio |
| `0x09` | `DATA` | `u32 offset` + dados (só em `WRITE_SAVE`, host → dispositivo) |
| `0x0A` | `END` | `u32 total`, `u32 crc32` do arquivo inteiro (só em `WRITE_SAVE` e `WRITE_ROM`) |
| `0x0C` | `ERASE` | `u8 sistema`, `u16 chip`, `u16 prg_kb`, `u16 chr_kb` (as três últimas sempre enviadas). Só o sistema 7 (programador de flash genérico, D85): apaga o chip inteiro e responde `ACK` (offset 0) só no fim, ou `ERRO`. O host espera até 90 s e **nunca reenvia** (reenviar apagaria de novo). `INFO_RESP.flags` bit 4 diz que existe (o `ERASE` do sistema 1 é o preenchimento da SRAM do Test RAM, F-10) |
| `0x0B` | `WRITE_ROM` | `u8 sistema`, `u32 tamanho`, `u16 bloco`, `u16 chip`, `u16 prg_kb`, `u16 chr_kb` (os três últimos são sempre enviados). Grava a **ROM** em cartucho de flash (D77). Só no firmware em modo fluxo (fork do OSCR); `INFO_RESP.flags` bit 3 diz que existe |
| `0x0D` | `VOLT` | `u8 ação`: 0 consulta, 1 escolhe 3,3 V, 2 escolhe 5 V (placa com o seletor de tensão, D138). Responde `VOLT_RESP`. Escolher a tensão solta todos os pinos de sinal, troca o seletor e espera o rail assentar (~0,2 s). O 5V dos slots **nunca é cortado** (o desligamento por software foi retirado, D139). Sem seletor (`INFO` flag bit 5 = 0), a consulta responde 5 V fixo e escolher devolve `0x0001`. A placa sobe em 3,3 V (estado seguro do hardware: abrir a porta reinicia o Mega); o host pede 5 V antes de um comando de cartucho, a menos que o usuário tenha escolhido 3,3 V |
| `0x0F` | `BOARD` | `u8 ação`: 0 consulta o perfil da placa; 1 grava, seguida de `u8 flags` (bit 0 = a placa tem o seletor de tensão 3,3 V/5 V; os outros bits devem ser 0, senão `ERRO` `E_ARGUMENTO` sem gravar). Responde `BOARD_RESP`. **O PC diz ao firmware que placa está ligada** (D162): o firmware guarda o perfil na EEPROM (endereço 4064, quatro bytes: magic `0xB5`, versão 1, flags, flags invertidos; o OSCR só usa o endereço 0) e vale já, sem reiniciar. Com isso **uma imagem de firmware só** serve as placas com e sem o seletor: antes eram duas compilações (`SerialASCII` e `SerialASCII_Volt`). Ao ligar o seletor o firmware solta os pinos, sobe em 3,3 V (estado seguro) e o host pede 5 V depois; ao desligá-lo o D18 volta a ser entrada. Sem perfil guardado vale o padrão da compilação (`OSCR_VOLT_SELECT`). Só existe se `INFO` flag bit 7 = 1; senão devolve `0x0001` |
| `0x10` | `CLOCK` | `u8 ação`: 0 consulta; 1 grava o fator de correção (`i32 ppb`, LE) na EEPROM do Mega e aplica já (`set_correction` do Si5351); 2 liga as três saídas de teste (CLK0 4 MHz, CLK1 1 MHz, CLK2 3,072 MHz, as do `clkcal` do OSCR); 3 desliga. `ppb` positivo = a saída roda alta (convenção da biblioteca Si5351: `corr = (f_medida - f_alvo) / f_alvo × 10⁹`, medido com fator 0). Limite do projeto: `|ppb| ≤ 1.000.000` (`ERRO 0x0004` acima ou em `ação` desconhecida ou `SET` sem o fator). Sem o Si5351 no I²C, só a consulta responde (`presente` = 0); as outras ações dão `ERRO 0x0007`. Firmware sem o comando: `ERRO 0x0001`. Sem bit no `INFO` (os 8 já têm uso): o host descobre pela resposta. O fator guardado é lido no boot por `ClockGen::initialize()` (D167) |
| `0x0E` | `SELFTEST` | sem payload. Autoteste da placa **sem cartucho** (P-12): roda `OSCR::Cores::SelfTest::run()` do OSCR (curtos entre os pinos 2 a 9, 14 a 17, 22 a 37, 42 a 49 e A0 a A15, curto com GND, pull-up de 1 kΩ no D7, Si5351). Responde `SELFTEST_RESP` só no fim; **demora cerca de 45 s** (o host espera até 90 s). Só existe se `INFO` flag bit 6 = 1; senão devolve `0x0001`. Não mexe na tensão do seletor. Deixa os pinos de sinal soltos e os clocks do Si5351 ligados |

### Dispositivo → host

| Tipo | Nome | Payload |
|---|---|---|
| `0x81` | `INFO_RESP` | `u8 versão_proto`, `u8 maior`, `u8 menor`, `u8 patch` (firmware), `u8 flags`, `u16 sistemas` (máscara de bits, bit = id do sistema), `u16 max_payload` (maior payload que o dispositivo aceita: 1024 no PC/simulador, 520 no AVR; o host usa bloco ≤ `max_payload` − 4; opcional para o host, o campo vem no fim), `u16 sistemas_alto` (D208: bits 0 a 15 = ids 16 a 31; vem depois de `max_payload`, ausente nos firmwares antigos e então vale 0; o id 15 esgotou os 16 bits de `sistemas`), `u32 sistemas_ext` (D232: bits 0 a 31 = ids 32 a 63; vem depois de `sistemas_alto`, ausente nos firmwares antigos e então vale 0; o id 31 esgotou os 32 bits). O `INFO_RESP` do firmware atual tem 15 bytes |
| `0x82` | `DETECT_RESP` | ver seção 5 |
| `0x83` | `BEGIN` | `u8 tipo_dado` (1 = ROM, 2 = save), `u32 tamanho`, `u16 bloco`. **Tamanho `0xFFFFFFFF` = desconhecido** (firmware baseado nos núcleos do OSCR, modo fluxo: o tamanho real e o CRC32 vêm no `END`; o host aceita qualquer `offset` sequencial até o `END`, e a barra de progresso usa o tamanho do `DETECT`) |
| `0x84` | `DATA` | `u32 offset` + dados (até `bloco` bytes) |
| `0x85` | `END` | `u32 total`, `u32 crc32` do arquivo inteiro |
| `0x86` | `ACK` | `u32 offset` (confirma um pedido ou um bloco de `WRITE_SAVE`) |
| `0x87` | `ERRO` | `u16 código`, `u8 n`, `n` bytes de texto ASCII (diagnóstico, não traduzido) |
| `0x88` | `PROGRESSO` | `u32 offset`, `u32 total` (0 = desconhecido), `u8 etapa` (F-1, D165; o 9º byte é opcional, ausente = 0). Etapas: 0 não informada, 1 apagando, 2 gravando, 3 lendo, 4 autoteste. O firmware envia **um** quadro no começo de cada trabalho longo, antes de bloquear no núcleo do OSCR (que não devolve o controle): `ERASE` (etapa 1); `WRITE_ROM` (etapa 1 antes de conferir o chip e apagar, etapa 2 depois do primeiro `ACK`); `WRITE_SAVE` (etapa 2); `DUMP_ROM` e `READ_SAVE` (etapa 3, depois do `ACK` do `BEGIN`); `SELFTEST` (etapa 4). Não há quadros periódicos no meio do laço do núcleo. O quadro leva o `seq` do comando; o host o entrega a quem escuta e segue esperando a resposta de sempre. Host sem suporte ignora o tipo; firmware antigo nunca o envia, então a CLI e a GUI não mostram etapa |
| `0x89` | `VOLT_RESP` | `u8 seletor` (1 = a placa tem o seletor de tensão, D138), `u8 tensão` (0 fixa em 5 V sem seletor, 1 = 3,3 V, 2 = 5 V), `u8 escolhida` (1 = o usuário escolheu 3,3 V; a placa sobe em 3,3 V sem escolha, e só a escolha explícita exige confirmação do host para subir a 5 V) |
| `0x8B` | `BOARD_RESP` | `u8 guardado` (1 = há perfil válido na EEPROM; 0 = vale o padrão da compilação), `u8 flags` (o perfil em vigor; bit 0 = seletor de tensão) |
| `0x8C` | `CLOCK_RESP` | `u8 presente` (o Si5351 respondeu no I²C), `u8 guardado` (há fator válido na EEPROM), `i32 ppb` (o fator em vigor, LE), `u8 teste` (1 = saídas de teste ligadas) |
| `0x8A` | `SELFTEST_RESP` | `u8 cortado` (1 = houve mais achados do que cabem), `u8 n` (0 a 24) e `n` achados de 3 bytes `u8 tipo, u8 pino a, u8 pino b`. Tipos: 1 = pino `a` em curto com GND; 2 = pinos `a` e `b` em curto entre si; 3 = falta o pull-up de 1 kΩ no D7 (`a` = 7; só vale em placa com R2, isto é, com slot de SNES); 4 = o Si5351 não responde. Pinos na numeração do Arduino (54 em diante = A0...). `n` = 0 e `cortado` = 0: nenhum problema |

`seq` do host é livre (incremente a cada pedido). O dispositivo repete o `seq` do pedido em todas as respostas daquele pedido (`DATA` do mesmo fluxo repete o `seq` do `DUMP_ROM`/`READ_SAVE`).

### Flags de `INFO_RESP`
bit 0: modo `MOCK` ligado (dados sintéticos, sem cartucho); bit 1: Si5351 detectado; bit 2: PIC (CIC) presente (informativo, pode ser 0 se não houver como detectar); bit 3: aceita `WRITE_ROM` (D77); bit 5: a placa tem o seletor de tensão 3,3 V/5 V (`VOLT`, D138); bit 4: tem o programador de flash genérico (sistema 7 e `ERASE`, D85); bit 6: tem o autoteste (`SELFTEST`, P-12); bit 7: tem o perfil da placa (`BOARD`, D162); demais: 0. A versão do firmware no `INFO_RESP` passou a **0.2.0** com o `BOARD`; o PC compara essa versão e a máscara `sistemas` com o que a placa escolhida precisa para decidir se grava o firmware (D162).

## 4. Sistemas

| Id | Sistema | Extensão do arquivo de ROM |
|---|---|---|
| 1 | SNES/SFC | `.sfc` |
| 2 | NES | `.nes` |
| 3 | Famicom | `.nes` |
| 4 | Mega Drive/Genesis | `.md` |
| 5 | GBA (3,3 V) | `.gba` |
| 6 | Game Boy / Game Boy Color (via adaptador no slot GBA, 3,3 V) | `.gb` (os jogos só de GBC podem ser renomeados para `.gbc`) |
| 7 | Programador de flash genérico (chips soltos, D85) | `.bin` |
| 8 | Master System / Mark III (slot SMS da placa `megadrive_sms`, ou adaptador no slot Mega Drive; D137) | `.sms` |
| 9 | Game Gear (adaptador Retrode ou Retron no slot Mega Drive; D137) | `.gg` |
| 10 | SG-1000 (adaptador Raphnet no slot Mega Drive; D137) | `.sg` |
| 11 | Nintendo 64 (slot N64 da placa `n64` ou da `completa`, 3,3 V; D158) | `.z64` |
| 12 | ColecoVision (adaptador de 30 pinos no slot SNES, 5 V; F-20, D201) | `.col` |
| 13 | Neo Geo Pocket / Color (3,3 V; adaptador ainda não projetado; F-20, D202) | `.ngp` (os jogos de Color podem ser renomeados para `.ngc`) |
| 14 | Vectrex (adaptador de 36 pinos no slot SNES, 5 V; F-20, D205) | `.vec` |
| 15 | Atari 2600 (adaptador de 24 pinos no slot SNES, 5 V; F-20, D206) | `.a26` |
| 16 | Atari 5200 (adaptador de 36 pinos no slot SNES, 5 V; F-20, D209) | `.a52` |
| 17 | Atari 7800 (adaptador de 32 pinos no slot SNES, 5 V, relógio do Si5351; F-20, D209) | `.a78` |
| 18 | Atari 8 bits 400/800/XL/XE (adaptador de 30 pinos no slot SNES, 5 V; F-20, D210) | `.rom` |
| 19 | Atari Lynx (adaptador de 34 pinos no slot SNES, 5 V; F-20, D210) | `.lnx` |
| 20 | Atari Jaguar (adaptador com 74HC595 no slot SNES, 5 V; **adaptador pendente**; F-20, D211) | `.jag` |
| 21 | Emerson Arcadia 2001 (adaptador de 30 pinos no slot SNES, 5 V; F-20, D215) | `.bin` |
| 22 | RCA Studio II (adaptador de 22 pinos no slot SNES, 5 V; F-20, D216) | `.bin` |
| 23 | Tomy Pyuuta (adaptador de 36 pinos no slot SNES, 5 V; F-20, D217) | `.bin` |
| 24 | Watara Supervision (adaptador de 40 pinos no slot SNES, **3,3 V**, regulador próprio no adaptador; F-20, D218) | `.sv` |
| 25 | Casio PV-1000 (adaptador de 36 pinos no slot SNES, 5 V; F-20, D219) | `.bin` |
| 26 | Bally Astrocade (adaptador de 26 pinos no slot SNES, 5 V; F-20, D223) | `.bin` |
| 27 | Fairchild Channel F (adaptador de 22 pinos no slot SNES, 5 V; VGG de 12 V pendente; F-20, D224) | `.bin` |
| 28 | Magnavox Odyssey 2 / Philips Videopac (adaptador de 30 pinos no slot SNES, 5 V; F-20, D226) | `.bin` |
| 29 | Pokémon Mini (adaptador de 32 pinos no slot SNES, **3,3 V**, regulador próprio no adaptador; F-20, D227) | `.min` |
| 30 | V.Smile (adaptador de 48 pinos no slot SNES, **3,3 V**, regulador próprio no adaptador; F-20, D228) | `.bin` |
| 31 | MSX (adaptador de 50 pinos no slot SNES, 5 V; ROM e SRAM; F-20, D230). Último id dos 32 bits; os ids 32 a 63 vão em `sistemas_ext` (D232) | `.rom` |
| 32 | TRS-80 Color Computer (adaptador de 40 pinos no slot SNES, 5 V; F-20, D248). Primeiro id de `sistemas_ext` | `.ccc` |
| 33 | GB Smart Card 32M, o Game Menu do OSCR (slot GBA com o adaptador GB, como o Game Boy; F-20, D249) | `.gb` |
| 34 | NPower GB Memory Module, o menu do OSCR (slot GBA com o adaptador GB; F-20, D250) | `.gb` |
| 35 | Commodore VIC-20 (adaptador de 44 pinos no slot SNES, 5 V; F-20, D256) | `.bin` |
| 36 | Commodore 64 (adaptador de 44 pinos no slot SNES, 5 V; F-20, D257) | `.bin` |
| 37 | Bandai Little Jammer (adaptador de 48 pinos a 1,25 mm no slot SNES, 5 V; F-20, D263) | `.bin` |
| 38 | Nintendo Virtual Boy (adaptador de 60 pinos a 2,00 mm no slot SNES, 5 V; F-20, D264) | `.vb` |
| 39 | Mattel Intellivision (adaptador de 44 pinos no slot SNES, 5 V; F-20, D265) | `.int` |
| 40 | PC Engine / TurboGrafx-16 (adaptador de HuCard de 38 contatos no slot SNES, 5 V; F-20, D267) | `.pce` |
| 41 | Bandai WonderSwan / WonderSwan Color e Benesse Pocket Challenge V2 (adaptador de 48 pinos a 1,25 mm no slot SNES, 3,3 V; F-20, D268) | `.ws` |
| 42 | Benesse Pocket Challenge W (adaptador de 38 pinos a 1,27 mm no slot SNES, 5 V; F-20, D269) | `.pcw` |
| 255 | `MOCK` (teste, sem cartucho) | `.bin` |

### Opções para Atari 2600 (D206)

Usa o núcleo `Atari2600.cpp` do OSCR e **chama o `readROM` dele**: o método de leitura vem do id do mapper (`mapperDetail->id`, que o OSCR lê do banco `a2600-mappers` no SD); a costura aponta `mapperDetail` para um registro estático com o id do campo `mapper` do protocolo. Única mudança no núcleo: o `matchCRC` no fim do `readROM` fica sob `#if !OSCR_DUMPER` (como no `ST.cpp`). O cartucho não diz o mapper: o campo `mapper` é obrigatório e vale em `DETECT` (só para o `rom_size`), `DUMP_ROM`; `prg_kb` é ignorado. Ids aceitos (os do `switch` do `readROM`) e o tamanho que cada um lê: 0x20 2K, 0xC0 CV 2K, 0x40 4K, 0x3F Tigervision 8K, 0xE0 8K, 0xF8 8K, 0x08 F8SC 8K, 0xF9 Time Pilot 8K, 0xFE 8K, 0x0A UA 8K, 0xD0 DPC 10K, 0xFA 12K, 0xE7 8/12/16K, 0xF6 16K, 0x06 F6SC 16K, 0x3E 32K, 0xF4 32K, 0x04 F4SC 32K, 0xF0 64K, 0x07 X07 64K, 0xDF 128K, 0xBA 128K, 0xBB 256K. Outro id dá `ERRO 0x0004`. O E7 lê 8, 12 ou 16 KB conforme o conteúdo (`DETECT` dá `rom_size` 0 nele). `DETECT`: `status` 1 se os 32 bytes lidos de `$1000` são todos `$00` ou `$FF`, senão 0 (o 2600 não tem cabeçalho). `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/AtariCore.h` (`pc-tests/test_a26.cpp`); a mesma tabela em `host/oscr_host/a2600.py` e `gui/shared/.../A2600.kt` (`host/tests/test_a2600.py` confere as três). Id 15 era o último que cabia na máscara de 16 bits do `INFO`; a D208 e a D232 a estenderam a 64 bits.

### Opções para Atari 5200 e Atari 7800 (D209)

Mesma ideia do 2600: os núcleos `Atari5200.cpp` e `Atari7800.cpp` do OSCR escolhem o método de leitura por `mapperDetail->id` e, nos mappers de tamanho variável, por `romSize`; a costura preenche os dois com o `mapper` e o `prg_kb` do protocolo e **chama o `readROM` do OSCR** (único desvio nos núcleos: o `matchCRC` final sob `#if !OSCR_DUMPER`). O cartucho não diz nem o mapper nem o tamanho. `mapper` é obrigatório; `prg_kb` só vale nos mappers que pedem tamanho e é ignorado nos outros. Combinação inválida: `ERRO 0x0004` (argumento) antes de ler.

- **5200:** mapper 0 padrão, `prg_kb` 4, 8, 16 ou 32; 1 dois chips de 16 KB; 2 Bounty Bob Strikes Back, 40 KB.
- **7800:** mapper 0 padrão, `prg_kb` 16, 32 ou 48; 1 SuperGame 128 KB; 2 SuperGame 144 KB [78S9]; 3 F-18 Hornet 64 KB; 4 Double Dragon/Rampage 128 KB; 5 e 6 64 KB; 7 bankset, `prg_kb` 32, 48, 64 ou 128 (o `readROM` lê duas vezes, HALT em 1 e em 0: 64, 96, 96 e 256 KB); 8 Crystal Quest/Bounty Bob 144 KB.
- `DETECT` devolve `ATARI5200` ou `ATARI7800` e o `rom_size` pelas regras acima (0 se a combinação for inválida); slot vazio (o barramento lê sempre o mesmo valor, `$00` ou `$FF`) é `status` 1. Sem save (`E_SEM_SAVE`). As regras estão em `include/dumper/AtariCore.h` (`a52Kb`, `a78Kb`), `host/oscr_host/atari.py` e `Atari.kt`.

### Opções para Atari 8 bits e Atari Lynx (D210)

**8 bits:** o `readROM` do OSCR é chamado com o slot (`atari8right`) e o índice do tamanho (`romSize` do núcleo, que é um índice em `romSizes`) vindos do protocolo. `mapper` = slot (0 esquerdo, 1 direito; outro valor dá `ERRO 0x0004`); `prg_kb` = 8, 16, 32, 40, 64 ou 128 e só vale no slot esquerdo (o direito é sempre 8 KB e ignora o campo). Mudanças no núcleo: o `wait` de `checkStatus` (que `cartOn` chama e que espera um botão) e o `matchCRC` final ficam sob `#if !OSCR_DUMPER`. **PHI2 (D213):** a troca de banco pulsa o `PHI2`, e PH1 não chega ao slot; o `PHI2` vai ao pino 57 do slot (CLK1 do Si5351) e a costura programa o CLK1 em 1,7897725 MHz durante a leitura de 16, 32, 64 e 128 KB no slot esquerdo. **32, 64 e 128 KB exigem o Si5351 instalado** (sem ele, `ERRO 0x0007` antes de ler); 16 KB liga o relógio se houver. Não conferido em hardware. Sem save. `DETECT`: `ATARI8`, `rom_size` pelas regras acima.

**Lynx:** sem opções (`mapper` e `prg_kb` são ignorados). O próprio núcleo acha o tamanho do bloco (`detectCart`, procurando dados espelhados) e o `readROM` grava o cabeçalho `.lnx` de 64 bytes e 256 blocos; o `DETECT` devolve `LYNX` e `rom_size` = 64 + 256 × bloco (bloco de 512, 1024 ou 2048: 128, 256 ou 512 KB mais o cabeçalho). Mudanças no núcleo: `detectCart`, `readROM` e `lynxBlockSize` perdem o `static` (declarados em `AtariLynx.h`) e o `compareCRC` final fica sob `#if !OSCR_DUMPER`. Sem cartucho o `detectCart` não acha bloco (`status` 1). Sem save. **O adaptador está incompleto:** as linhas A12 a A19 e AUDIN estão PENDENTES (`docs/planos/adaptadores.md#adaptador-lynx`).

### Opções para Atari Jaguar (D211)

Leitura de ROM, EEPROM e Memory Track (D212). O `readROM` do OSCR lê 32 bits por vez (dados em PF, PK, PL e PC) e gera o endereço com 74HC595 (PE3, PE4, PE5 e PG5); `romSize` do núcleo (índice 0, 1 ou 2) é preenchido pela costura com o `prg_kb` do protocolo: **1024, 2048 ou 4096** (o cartucho não informa o tamanho; outro valor dá `ERRO 0x0004`). Única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. A ordem dos bytes é a do núcleo (palavra alta e depois palavra baixa, cada uma com o byte alto primeiro). `DETECT` lê os 32 bytes do cabeçalho `ATARI APPROVED DATA HEADER ATRI!` em $400 (só para saber se há cartucho: `status` 1 se todos iguais, `$00` ou `$FF`) e devolve `JAGUAR` com `rom_size` = `prg_kb` × 1024. 

**`mapper` na ROM (`DUMP_ROM`):** 0 = ROM do cartucho (`readROM`); 1 = ROM U1 do Memory Track (`readMEMORY`). Nos dois o `prg_kb` (1024, 2048 ou 4096) é obrigatório. **Quirk do OSCR, mantido:** `readMEMORY` chama `cartOn`, que refaz `cartSize` em MB pelo `romSize` (mínimo 1 MB), então a ROM do Memory Track (128 KB reais) sai com 1, 2 ou 4 MB, espelhada; use os primeiros 128 KB.

**`mapper` no save (`READ_SAVE` e `WRITE_SAVE`; `prg_kb` ignorado):** 0 a 4 = EEPROM serial 93C46, 93C56, 93C66, 93C76 e 93C86 (128, 256, 512, 1024 e 2048 bytes; o `eepSize` do núcleo; **o tamanho da EEPROM não dá para detectar**: o usuário escolhe) e 5 = flash AT29C010 de 128 KB do Memory Track (`readFLASH` e `writeFLASH`, setores de 128 bytes). O `WRITE_SAVE` exige o arquivo com exatamente esse tamanho (`ERRO 0x0004` se diferente) e o `ERAL` da EEPROM apaga tudo antes; **a conferência é do PC** (o `verifyFLASH` do OSCR relê o arquivo, que não existe no fluxo): leia o save de volta e compare. Mudança no núcleo: o laço de `eepromStatus` ganha limite de 2 s sob `#if OSCR_DUMPER` (sem EEPROM, DO preso em 0 travava o firmware para sempre); estourar o limite é erro fatal do OSCR: o comando termina na hora com `E_CARTUCHO_IO`. A 93C76 e a 93C86 só gravam com o pino PE do chip no VCC (nota do núcleo). **`DETECT`** chama `readID` do OSCR (escreve a sequência de ID no cartucho, como o OSCR faz ao entrar no menu); com o ID 0x1FD5 devolve `JAGMEMTRACK`, `save_size` 131072 e `save_type` 5. **O adaptador não foi projetado:** nenhum slot tem PE3 (SER) e PL7 (D23) ao mesmo tempo (`docs/planos/adaptadores.md#adaptador-jaguar`).

### Opções para Vectrex (D205)

Usa o núcleo `Vectrex.cpp` do OSCR, só leitura de ROM. **A costura chama o `readROM` do OSCR (D215)**: `romSize` recebe o índice da tabela e o próprio núcleo troca o PB6 (PH5) nos 64 KB; única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. A sondagem do `DETECT` usa o `readData` do OSCR. `prg_kb` é o **tamanho em KB** e vale sempre: 4, 8, 12, 16, 32 ou 64 (a tabela do menu do OSCR; os de 64 KB leem o segundo banco com o PB6 alto); outro valor dá `ERRO 0x0004`. `DETECT` lê 32 bytes de `$0000` com o PB6 baixo: `status` 1 se todos iguais a `$00` ou `$FF`, 0 se o primeiro byte é `$67` (o que a BIOS do console procura; convenção do console, não do OSCR), 4 se há dados com outro primeiro byte. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. O `/OE` do cartucho não chega ao slot SNES daqui (`docs/planos/adaptadores.md#adaptador-vectrex`).

### Opções para Arcadia 2001 (D215)

Usa o núcleo `Arcadia2001.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `romSizes`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é o **tamanho em KB** e vale sempre: 2, 4, 6 ou 8 (a tabela do menu do OSCR; o console enxerga a ROM em `$0000-$0FFF` e `$2000-$2FFF`); outro valor dá `ERRO 0x0004`. `DETECT` lê 32 bytes de `$0000`: `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. A ROM do Arcadia não tem assinatura nem cabeçalho, e o núcleo do OSCR também não detecta nada: o tamanho vem sempre do PC e `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/ArcCore.h`, testadas em `pc-tests/test_arc.cpp`.

### Opções para RCA Studio II (D216)

Usa o núcleo `RCAStudio2.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `romSizes`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é sempre **1** (outro valor dá `ERRO 0x0004`): o índice 1 do núcleo lê `$0400-$07FF` (1 KB; o menu do OSCR rotula os índices como "1" e "2" mas lê 512 B e 1 KB), e o índice 0 (512 B) não é oferecido. `DETECT` lê 32 bytes de `$0400`: `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. A ROM do Studio II não tem assinatura: `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/RcaCore.h`, testadas em `pc-tests/test_rca.cpp`.

### Opções para Tomy Pyuuta (D217)

Usa o núcleo `TomyPyuuta.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `romSizes`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é o **tamanho em KB** e vale sempre: 8, 16 ou 32 (outro valor dá `ERRO 0x0004`); os de 32 KB (jogos 3D) usam também /CS1 em `$4000-$7FFF`. `DETECT` baixa /DBIN e /CS0 e lê 32 bytes de `$8000`: `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. A ROM do Pyuuta não tem assinatura: `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/PyuCore.h`, testadas em `pc-tests/test_pyu.cpp`.

### Opções para Watara Supervision (D218)

Usa o núcleo `Supervision.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `romSizes`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é o **tamanho em KB** e vale sempre: 32, 64 ou 512 (outro valor dá `ERRO 0x0004`); o de 32 KB lê `$8000-$FFFF`, os outros `$0000` em diante. `DETECT` lê 32 bytes de `$8000`: `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. A ROM não tem assinatura: `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. O núcleo pede 3,3 V; o slot SNES é 5 V fixo (ver o plano do adaptador). Regras puras em `include/dumper/SvCore.h`, testadas em `pc-tests/test_sv.cpp`.

### Opções para Casio PV-1000 (D219)

Usa o núcleo `CasioPV1000.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `PV1000`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é o **tamanho em KB** e vale sempre: 8 (usa /CS1) ou 16 (usa /CS2); outro valor dá `ERRO 0x0004`. `DETECT` lê 32 bytes de `$0000` (primeiro com /CS1 baixo e, se vier vazio, com /CS2 baixo): `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. A ROM do PV-1000 não tem assinatura: `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/PvCore.h`, testadas em `pc-tests/test_pv.cpp`.

### Opções para Bally Astrocade (D223)

Usa o núcleo `BallyAstrocade.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR (`romSize` = índice da tabela `BALLY`); única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. `prg_kb` é o **tamanho em KB** e vale sempre: 2, 4 ou 8; outro valor dá `ERRO 0x0004`. `DETECT` lê 32 bytes de `$0000` (com /ENABLE baixo, pelo `readData` do núcleo): `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0. O fork não confere assinatura: `rom_size` é 0. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/BallyCore.h`, testadas em `pc-tests/test_bally.cpp`.

### Opções para Fairchild Channel F (D224)

Usa o núcleo `ChannelF.cpp` do OSCR, só leitura de ROM, pelo protocolo ROMC do F8 (o cartucho não tem barramento de endereço). `mapper` escolhe a função do OSCR: **0** = `readROM` (procura o cabeçalho `$55` seguido de `$08`, `$2B`, `$AA` ou `$BB` e grava `prg_kb` KB dali; a costura liga e desliga o cartucho, que o `readROM` não liga), **1** = `read16K` ("Read 16K" do menu: 16 KB brutos, sem procurar cabeçalho); outro valor dá `ERRO 0x0004`. `prg_kb` vale sempre: 2, 3, 4 ou 6 (índice da tabela `romSizes`; o `read16K` também o usa para pular a BIOS nos de 4 KB); outro valor dá `ERRO 0x0004`. Única mudança no núcleo: os dois `matchCRC` sob `#if !OSCR_DUMPER`. `DETECT` repete a procura do `readROM` (até `$4800` leituras): `status` 0 com cabeçalho, 1 se todos os bytes forem iguais a `$00` ou `$FF` (slot vazio), 4 se há dados sem cabeçalho; `rom_size` é o tamanho do arquivo que o modo e o `prg_kb` do `DETECT` dariam (0 sem tamanho válido). Com `status` 4, `DUMP_ROM` no modo 0 responde `ERRO 0x0007` (o `readROM` não gravaria nada); o modo 1 segue. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/ChfCore.h`, testadas em `pc-tests/test_chf.cpp`.

### Opções para TRS-80 Color Computer (D248)

Usa o núcleo `TRS80.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR com `romSize` = índice da tabela `romSizes` (o `readROM` pulsa o `/RESET`, lê a partir de `$C000` com o `/CTS` e, nos tamanhos grandes, troca de banco); única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. Sem `mapper`. `prg_kb` é o **tamanho da ROM em KB** e vale sempre: 2, 4, 8, 10, 16, 32 (Mind-Roll: o segundo chip de 16 KB pelo `/SCS`, lido em `$8000`), 64 ou 128 (Predator e RoboCop: bancos de 16 KB trocados por escrita em `$FF40`); outro valor dá `ERRO 0x0004`. O cartucho não informa o tamanho. `DETECT` lê 32 bytes de `$C000` com o `readData` do núcleo: `status` 1 se todos forem iguais a `$00` ou `$FF` (slot vazio), senão 0; `name` = `TRS80`; `rom_size` é o tamanho que o `prg_kb` do `DETECT` daria (0 sem tamanho válido). O fork não confere assinatura. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. O sinal E do cartucho (PH1 no núcleo) não chega ao slot SNES: o adaptador o prende em nível alto (`docs/planos/adaptadores.md#adaptador-trs80`). Regras puras em `include/dumper/TrsCore.h`, testadas em `pc-tests/test_trs.cpp`.

### Opções para Commodore VIC-20 (D256)

Usa o núcleo `VIC20.cpp` do OSCR, só leitura de ROM. A costura liga o cartucho (`cartOn`; o `readROM` do núcleo não liga, no OSCR quem liga é o menu) e chama o `readROM` do OSCR com `vic20map` = `mapper` e `romSize` = índice da tabela `VIC20SIZE`; única mudança no núcleo: o `matchCRC` sob `#if !OSCR_DUMPER`. O cartucho não informa nem onde fica nem o tamanho, então tudo vem do PC:

- `mapper` = índice da tabela `VIC20MAP` do núcleo: 0 = `$2000`, 1 = `$2000` + `$4000`, 2 = `$2000` + `$A000`, 3 = `$4000` + `$6000` (jogos de aventura), 4 = `$6000`, 5 = `$6000` + `$A000` (o padrão de 16 KB), 6 = `$7000`, 7 = `$A000` (o padrão de 8 KB), 8 = `$B000`; outro valor dá `ERRO 0x0004` (no `DETECT`, `status` 2).
- `prg_kb` = KB do primeiro bloco e `chr_kb` = KB do segundo (0 nos mapas de um bloco só). Blocos `$2000`, `$4000` e `$6000`: 4 ou 8; `$7000`: 4; `$A000`: 2, 4 ou 8; `$B000`: 2 ou 4. Com dois blocos só valem as combinações da tabela do núcleo (4+4, 4+8, 8+4, 8+8). Outra combinação dá `ERRO 0x0004` no `DUMP_ROM`.
- O arquivo traz o primeiro bloco e, logo depois, o segundo: o núcleo cria dois "arquivos" seguidos (`ROM0` e `ROM1`) e no fluxo serial eles saem concatenados. Para separar, corte em `prg_kb` × 1024 bytes.
- `DETECT` baixa o `/BLK` do primeiro bloco do mapa, lê 32 bytes do início dele com o `readData` do núcleo e sobe o `/BLK`: `status` 1 se todos forem iguais a `$00` ou `$FF` (slot vazio), senão 0; `name` = `VIC20`, ou `VIC20 A0CBM` quando o bloco é o `$A000` e traz a assinatura de partida automática; `rom_size` é o tamanho que o `mapper`, o `prg_kb` e o `chr_kb` do `DETECT` dariam (0 sem combinação válida).
- `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/Vic20Core.h`, testadas em `pc-tests/test_vic20.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-vic20`.

### Opções para Commodore 64 (D257)

Usa o núcleo `Commodore64.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR com `mapper` = `mapper` do PC e `romSize` = índice da tabela `romSizes` do núcleo (4, 8, 12, 16, 20, 32, 64, 128, 256, 512 KB); o `readROM` liga o cartucho, lê e desliga. Única mudança no núcleo: o `matchCRC` sob `#if !OSCR_DUMPER`. O cartucho não informa mapper nem tamanho, então os dois vêm do PC:

- `mapper` = caso do `switch (mapper)` do `readROM`: 0 Normal/Ultimax, 1 Action Replay, 2 KCS Power Cartridge, 3 Final Cartridge III, 4 Simons Basic, 5 Ocean, 6 Expert Cartridge, 7 Fun Play/Power Play, 8 Super Games, 9 Atomic Power, 10 Epyx Fastload, 11 Westermann Learning, 12 Rex Utility, 13 Final Cartridge I, 14 Magic Formel, 15 C64 Game System/System 3, 16 WarpSpeed, 17 Dinamic, 18 Zaxxon/Super Zaxxon, 19 Magic Desk/Domark/HES Australia, 20 Super Snapshot 5, 21 Comal-80; outro valor dá `ERRO 0x0004` (no `DETECT`, `status` 2).
- `prg_kb` = tamanho da ROM em KB. Mapper 0: 4, 8 ou 16 (o índice de 12 KB faz o núcleo ler 16, então 12 é recusado); mapper 5: 32, 64, 128, 256 ou 512; mapper 19: 32, 64 ou 128; os outros têm tamanho fixo (1 e 9: 32; 2, 4, 11, 13 e 16: 16; 3, 8, 14, 20 e 21: 64; 6, 10 e 12: 8; 7 e 17: 128; 15: 512; 18: 20) e aceitam esse valor ou 0. Outra combinação dá `ERRO 0x0004` no `DUMP_ROM`.
- Mapper 0: o `readROM` lê o /GAME e o /EXROM (`readPorts`). Ultimax (/EXROM alto, /GAME baixo): lê 8 KB em `$E000` com ROMH e, com 16 KB, antes os 8 KB de `$8000` com ROML; com 4 KB pedidos o arquivo tem os 8 KB de `$E000`. Normal: `$8000` com ROML e, com 16 KB, `$A000` com ROMH; 4 KB lê `$9000-$9FFF`.
- `DETECT` liga o cartucho com o `cartOn` do núcleo, lê o /GAME e o /EXROM, lê 32 bytes com ROML baixo em `$8000` e 32 com ROMH baixo em `$A000` (`$E000` no Ultimax) pelo `readData` do núcleo e desliga: `status` 1 se as duas amostras forem um valor só, `$00` ou `$FF` (slot vazio), senão 0; `name` = `C64 ULTIMAX`, `C64 CBM80` (assinatura de partida automática em `$8004`) ou `C64`; `rom_size` é o que o `readROM` leria com o `mapper` e o `prg_kb` do `DETECT` (0 sem combinação válida).
- O PHI2 do cartucho é a saída CLK1 do Si5351 a 1 MHz (o `cartOn` do núcleo liga; sem o Si5351 o `cartOn` para com erro). `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/C64Core.h`, testadas em `pc-tests/test_c64.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-c64`.


### Opções para Bandai Little Jammer (D263)

Usa o núcleo `LittleJammer.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR com `romSize` = índice da tabela `LJ` do núcleo (o `readROM` liga o cartucho e lê por endereçamento direto, A-1 a A20, sem troca de banco); única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. Sem `mapper`. `prg_kb` é o **tamanho da ROM em KB** e vale sempre: 1024, 2048 ou 4096; outro valor dá `ERRO 0x0004`. O cartucho não informa o tamanho (a base `database/oscr/json/lj.json` traz o índice de cada jogo, sem CRC32). `DETECT` lê 32 bytes de 0 com o `readData` do núcleo: `status` 1 se todos forem iguais a `$00` ou `$FF` (slot vazio), senão 0; `name` = `LITTLEJAMMER`; `rom_size` é o tamanho que o `prg_kb` do `DETECT` daria (0 sem tamanho válido). O fork não confere assinatura. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/LjCore.h`, testadas em `pc-tests/test_lj.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-jammer`.

### Opções para Nintendo Virtual Boy (D264)

Usa o núcleo `VirtualBoy.cpp` do OSCR: ROM e SRAM. O `checkCart` do núcleo acha o jogo pelo serial do cabeçalho (25 seriais: tamanho da ROM e, em 8 jogos, SRAM de 8 KB) e lê o nome. A costura chama o `readROM`, o `readSRAM` e o `writeSRAM` do OSCR. Mudanças no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER` e a janela do `readROM` em `uint32_t` (o upstream a declarava `uint8_t` e o arquivo saía vazio; a janela é a do OSCR legado). Sem `mapper`. No `DUMP_ROM`, `prg_kb` 0 = o tamanho do cabeçalho; 64, 512, 1024, 2048 ou 4096 impõe o tamanho (cartucho desconhecido, como o "Set Size" do OSCR); outro valor, ou 0 com serial desconhecido, dá `ERRO 0x0004`. No `READ_SAVE` e no `WRITE_SAVE`, o campo de KB (o `--ram` da CLI) é 0 (o cabeçalho diz) ou 8; jogo sem save dá `ERRO 0x000A`; o `WRITE_SAVE` exige 8192 bytes. `DETECT` roda o `checkCart` e lê 16 palavras de 0 com o `readWord` do núcleo: `status` 0 se o serial for conhecido ou se a amostra variar, 1 se for toda `$00` ou `$FF` (slot vazio); `name` = o nome do cabeçalho (ou `VIRTUALBOY` com serial desconhecido); `rom_size` = o tamanho do cabeçalho ou o do `prg_kb`; `save_size` = 8192 nos jogos com save (ou com `prg_kb` 8). Regras puras em `include/dumper/VbCore.h`, testadas em `pc-tests/test_vb.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-vb`.

### Opções para Mattel Intellivision (D265)

Usa o núcleo `Intellivision.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR com `mapperDetail` apontando para um registro com o mapper do PC (como no Atari 5200) e `romSize` = índice da tabela `romSizes` do núcleo (8, 12, 16, 24, 32 e 48 KB); o `readROM` liga o cartucho e lê os trechos de cada mapper pelo barramento multiplexado (BDIR, BC1, BC2). Única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. O cartucho não informa nada: `mapper` (0 a 9) e `prg_kb` (KB) valem sempre, e o par tem que ser um tamanho que o `readROM` lê exatamente com esse mapper; outro par dá `ERRO 0x0004`.

| `mapper` | Cartuchos | `prg_kb` |
|---|---|---|
| 0 | Mattel (o padrão) | 8, 12, 16, 24 ou 32 |
| 1 | Demo Cart, Championship Tennis, WSML Baseball (48 KB com a troca de banco do ECS) | 16, 24, 32 ou 48 |
| 2 | até 48 KB | 16, 24, 32 ou 48 |
| 3 | Tower of Doom | 48 |
| 4 | USCF Chess (o primeiro trecho com /MSYNC baixo) | 16 |
| 5 | Congo Bongo, Defender, Pac-Man (24), Dig Dug (32) | 24 ou 32 |
| 6 | Centipede | 16 |
| 7 | Imagic | 16 |
| 8 | MTE-201 | 16 |
| 9 | Triple Challenge (a base diz 44 KB; o núcleo lê 32, sem os trechos `$C000` e `$D000`) | 32 |

O mapper e o tamanho de cada jogo estão na base `database/oscr/json/int.json` (193 jogos, com CRC32), e `--game NOME` das duas CLIs preenche os dois por ela (o menor tamanho que o `readROM` lê com o mapper e cobre o da base; em 5 registros (os 2 protótipos de 48 KB no mapper 0, que o núcleo lê até 32 KB, os dois BIOS de 2 KB e o Triple Challenge) o tamanho muda e o CRC32 não bate com o da base). `DETECT` (o `mapper` vem sempre: acima de 9 dá `status` 2) liga o cartucho e lê 16 palavras com o `readData` do núcleo a partir do primeiro endereço do mapper (`$5000`; `$4800` no Imagic, `$6000` no Centipede e no xadrez): `status` 1 se a amostra for toda `$00` ou `$FF` (slot vazio), senão 0; `name` = `INTELLIVISION`; `rom_size` é o que o `readROM` leria com o `mapper` e o `prg_kb` do `DETECT` (0 sem par válido). `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A` (os 1 KB e 2 KB de RAM do USCF Chess e do Triple Challenge não são save). Regras puras em `include/dumper/IntvCore.h`, testadas em `pc-tests/test_intv.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-intv`.

### Opções para PC Engine / TurboGrafx-16 (D267)

Usa o núcleo `PCEngine.cpp` do OSCR: ROM e Tennokoe Bank. A costura põe o modo do menu do OSCR com `setMode` (acrescentado pelo fork) e chama o `readROM`, o `read_tennokoe_bank` e o `write_tennokoe_bank` do núcleo. Mudanças no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`, o `setMode` e o teste do tamanho forçado do `readROM` (o upstream testava `romSize == 0` e, sem tamanho forçado, não detectava nem lia nada; o `PCE.ino` legado detecta). No `DUMP_ROM`, `mapper` é o modo: **0 = HuCard** (o `read_byte` inverte a ordem dos bits do dado), **1 = TurboChip** (lê como vem; o "TurboChip & HuCard (Not Swapped)" do OSCR); `prg_kb` 0 = o `detect_rom_size` do núcleo acha o tamanho pelo espelhamento (16, 32, 128, 256, 384, 512, 768 ou 1024 KB, ou 2560 no Street Fighter II', que troca de banco), 1024 = o "Set 1024K ROM size" do menu; outro valor dá `ERRO 0x0004`. No `READ_SAVE` e no `WRITE_SAVE` (Tennokoe Bank, sempre no modo HuCard, como no menu), `mapper` é o banco (0 a 3 = banco 1 a 4) e o campo de KB é 0 ou 2; o `WRITE_SAVE` exige 2048 bytes. O `read_tennokoe_bank` corrige o cabeçalho "HUBM" do banco 0, como no OSCR. A conferência do `write_tennokoe_bank` relê o arquivo (no fluxo não há o que reler): o PC relê o banco e compara. `DETECT` liga o cartão com o `cartOn` e o `pin_read_write` do núcleo e lê 32 bytes de 0 com o `read_byte`: `status` 1 se forem todos `$00` ou `$FF` (slot vazio), 2 com modo, tamanho ou banco inválidos, senão 0; com `prg_kb` 0 também roda o `detect_rom_size`. `name` = `PCE HUCARD` ou `TURBOCHIP`; `rom_size` = o tamanho detectado (ou 1 MB forçado). Com `prg_kb` = 2 o `DETECT` estima o save: `mapper` é o banco, `save_size` = 2048 e `rom_size` = 0; nos outros casos `save_size` = 0 (o cartão não diz se é um Tennokoe Bank). Regras puras em `include/dumper/PceCore.h`, testadas em `pc-tests/test_pce.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-pce`. A gravação de repro de flash (`flash` do núcleo) ainda não está ligada.
### Opções para Bandai WonderSwan (D268)

Usa o núcleo `WonderSwan.cpp` do OSCR (WonderSwan, WonderSwan Color e Benesse Pocket Challenge V2): ROM e save. A sondagem é o `getCartInfo` do núcleo: o `cartOn` destrava o MMC2003 e confere o cabeçalho dos 16 últimos bytes da ROM; o resto corrige os jogos com cabeçalho errado, reconhece o WonderWitch e acerta o tamanho da ROM e o tipo e o tamanho do save. A costura chama o `readROM`, o `readSave` e o `writeSave` do OSCR. Mudanças no núcleo, todas sob `OSCR_DUMPER`: CLK no PE5 (o `OPTION_WS_ADAPTER_V2` do HW5 legado; o upstream novo usaria o PE3, que o slot SNES não tem), 32 tentativas no laço do `cartOn` (o upstream tenta para sempre) e 300 voltas na espera da EEPROM, as duas com erro fatal; o `matchMapper` e o `matchCRC` fora (sem a base do SD o nome fica com o código da empresa em hexadecimal); `cartOn` e `cartOff` no `writeSRAM` e no `writeEEPROM` (o upstream gravava com os pinos soltos depois do `cartOff` do `getCartInfo`), com o `unprotectEEPROM` antes da EEPROM; a conferência do `writeEEPROM`, que relê o arquivo, fica com o PC (relê o save e compara; a do `writeSRAM` não tem o que reler no fluxo e não roda). Sem `mapper`. `prg_kb` 0 = o tamanho do cabeçalho (256 KB a 16 MB; os bytes `$00`, `$05` e `$07` não estão na tabela do núcleo e pedem tamanho), ou um múltiplo de 64 KB até 16384 KB, que força o tamanho (o `readROM` lê do banco 256 − n até o `$FF`); outro valor dá `ERRO 0x0004`. O save é o do cabeçalho: SRAM de 8, 32, 128, 256 ou 512 KB ou EEPROM de 128, 1024 ou 2048 bytes; o `WRITE_SAVE` exige o arquivo com esse tamanho. `DETECT`: `status` 1 se o `cartOn` não destravar o MMC nem achar cabeçalho em 32 tentativas (slot vazio ou cartucho mal encaixado), 2 com tamanho inválido, senão 0; `name` = o nome do OSCR sem a base `ws-mappers` (código da empresa em hexadecimal, `C` no WonderSwan Color ou `0`, e o número do jogo, por exemplo `01C30`); `rom_size` = o do cabeçalho (ou o forçado); `save_size` = bytes do save; `save_type` = 0 sem save, 1 SRAM, 2 EEPROM, 255 byte de save que o núcleo não conhece (o `READ_SAVE` dá `ERRO 0x000A`). O checksum do cabeçalho que o `readROM` confere não derruba a leitura: o PC confere o CRC32 com a base `ws.json`. Regras puras em `include/dumper/WsCore.h`, testadas em `pc-tests/test_ws.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-ws` (3,3 V: precisa de LDO próprio). A gravação do sistema operacional do WonderWitch (`writeWitchOS`) ainda não está ligada.

### Opções para Benesse Pocket Challenge W (D269)

Usa o núcleo `PocketChallengeW.cpp` do OSCR: ROM e SRAM. A leitura repete o menu do OSCR: o `check_multi` liga o cartucho e procura os valores de troca de banco em $3FFA a $3FFF; num multi-pack (etiqueta amarela) o `readMultiROM` lê as duas metades trocando o banco (escrita em $FFFF; 2 MB com $28/$2E, 4 MB com $20/$31 ou valores desconhecidos), senão o `readSingleROM` acha o tamanho pelo espelho (`detect_rom_size`: 1, 2 ou 4 MB). O save é o `readSRAM` e o `writeSRAM` do OSCR, sempre 32 KB; o `WRITE_SAVE` exige 32768 bytes. Mudanças no núcleo: o `matchCRC` das duas leituras sob `#if !OSCR_DUMPER`, o `read_rom_byte` e o `multipack` declarados no cabeçalho (para a sondagem), `cartOn` no `writeSRAM` (o upstream gravava com os pinos soltos depois do `cartOff` do `readSRAM`) e a conferência do `writeSRAM`, que relê o arquivo, com o PC (no fluxo cada `read` daria -1 e 32768 erros falsos): o PC relê o save e compara. Sem `mapper` nem `prg_kb` (ignorados). `DETECT` chama o `check_multi` e lê 32 bytes de 0 com o `read_rom_byte`: `status` 1 se forem todos `$00` ou `$FF` (slot vazio), senão 0; num single-pack também roda o `detect_rom_size`. `name` = `PCW SINGLE-PACK` ou `PCW MULTI-PACK`; `rom_size` = 1, 2 ou 4 MB; `save_size` = 32768 e `save_type` = 255 (o cartucho não diz se tem SRAM). Regras puras em `include/dumper/PcwCore.h`, testadas em `pc-tests/test_pcw.cpp`. Adaptador: `docs/planos/adaptadores.md#adaptador-pcw`.

### Opções para GB Smart Card 32M (D249)

Usa o núcleo `GameBoySmart.cpp` do OSCR e o do Game Boy, na ordem do **Game Menu** do OSCR (`gameMenu` e `gameOptionsMenu`). `mapper` é o **índice do jogo** (0 = o primeiro jogo depois do menu, até 126) ou **255** = a flash inteira. A costura chama o `getGames` do OSCR página a página (6 jogos por chamada) até o jogo pedido, depois o `remapStartBank` dele e o `checkCart` do GB; a leitura e a gravação são o `readROM`, o `readSRAM` e o `writeSRAM` do GB, como no menu do OSCR (o jogo é remapeado de novo antes de cada operação). `prg_kb` e `chr_kb` são ignorados.

- `DETECT` com `mapper` N: `status` 0 = jogo N achado, com `name` = título que o `getGames` leu, `rom_size` = bancos do cabeçalho × 16 KB e `save_size` = SRAM do cabeçalho; 4 = o jogo existe, mas o checksum do cabeçalho dele não confere (os campos vêm assim mesmo); **5 = o cartucho tem menos jogos** (índice além da lista); 1 = slot vazio. Sem o menu "GB16M" no banco 0 (cartão com um jogo só) o índice 0 é esse jogo. A lista se monta com um `DETECT` por índice, de 0 até o primeiro `status` 5 (as duas CLIs e a GUI fazem isso).
- `DETECT` com `mapper` 255: `name` `GBSMART`, `rom_size` 4194304, sem save.
- `DUMP_ROM`: o jogo N (o cabeçalho é o do GB: o PC confere o checksum como no Game Boy) ou, com 255, a flash inteira pelo `readFlash` do OSCR (o mesmo que o `DUMP_ROM` do Game Boy com `mapper` 6). Índice sem jogo: `E_ARGUMENTO`; checksum do cabeçalho errado: `E_CARTUCHO_IO`.
- `READ_SAVE` e `WRITE_SAVE`: a SRAM do jogo N (`E_SEM_SAVE` se o cabeçalho diz que ele não tem; com 255, sempre `E_SEM_SAVE`). Os jogos dividem a mesma SRAM do cartão: gravar o save de um jogo sobrescreve o que estiver no mesmo lugar para os outros. A conferência da gravação é do PC (relê e compara).
- Gravar a flash continua no Game Boy: `WRITE_ROM` com o chip `gb-smart` (D189).

**Correção no núcleo (D249):** o `cartOn` do OSCR voltava `gameMenuStartBank` para 2, e o `getGames` chama o `cartOn` a cada página: a segunda página do menu mostrava de novo os seis primeiros jogos. A volta ao banco 2 passou para o começo do `gameMenu`, como no `setup_GBSmart` do OSCR antigo (`GBS.ino`). O `getGames` também não para no fim da lista (depois do último jogo ele lê um banco apagado e devolve uma entrada com tamanho `$FF`): a costura trata a primeira entrada com código de tamanho acima de 8 como o fim. Regras puras em `include/dumper/GbSmartCore.h` (`pc-tests/test_gbs.cpp`); a lista no PC em `host/oscr_host/gbsmart.py` e `GbSmart.kt`.

### Opções para NPower GB Memory Module (D250)

Usa o núcleo `GameBoyMem.cpp` do OSCR, o menu "GB Memory Module". `mapper` escolhe o chip: **0** = a flash de 1 MB ("Read Flash", `readROM`: banco 1 inteiro e bancos 2 a 63), **1** = o mapeamento escondido de 128 bytes ("Read mapping", `readMapping`); outro valor dá `E_ARGUMENTO` (no `DETECT`, `status` 2). `prg_kb` e `chr_kb` são ignorados.

- `DETECT`: o "Read Flash ID" do OSCR (`readFlashID`). `status` 0 = o módulo respondeu e o ID é `C289` (Macronix), 4 = o módulo respondeu com outro ID, 1 = o registrador do módulo não respondeu (o `cartOn` do OSCR desiste: slot vazio ou outro cartucho). `name` = `GBMEM` e o ID em hexa; `rom_size` = 1048576 (`mapper` 0) ou 128 (`mapper` 1); sem save.
- `DUMP_ROM`: a flash ou o mapeamento, pela mesma leitura do `DUMP_ROM` do Game Boy com `mapper` 4 e 5 (D186). `READ_SAVE` e `WRITE_SAVE`: `E_SEM_SAVE` (o OSCR não lê a SRAM do módulo).
- `ERASE` com `chip` 0: o "Erase Flash" do OSCR seguido do "Blankcheck", com as esperas limitadas do `rom-write --chip gb-memory` (`GbFlash.cpp`, D189; desiste em 80 s). Responde no fim; erro se a flash não ficou em branco. Outro `chip`: `E_ARGUMENTO`.
- Gravar a flash e o mapeamento continua no Game Boy: `WRITE_ROM` com o chip `gb-memory` ou `gb-memory-map` (D189).
- No PC: a lista de jogos do menu, a extração de cada jogo e a leitura do mapeamento (`host/oscr_host/gbmem.py`, `GbMem.kt`), no formato do `GBMemory.py` do FlashGBX (entradas do menu em `0x1C000`, deslocamento e tamanho em blocos de 128 KB). Regras puras do firmware em `include/dumper/GbMemCore.h` (`pc-tests/test_gbmem.cpp`).

### Opções para MSX (D230)

Usa o núcleo `MSX.cpp` do OSCR: lê a ROM, lê e grava a SRAM. A costura preenche `msxmapper`, `romSize` e `sramSize` do núcleo e chama o `readROM`, o `readRAM` ou o `writeRAM` do OSCR (este com `cartOn` antes, que o menu do OSCR fazia por outro caminho); única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. Enquanto o núcleo roda, a costura programa o **CLK1 do Si5351 em 3,579545 MHz** (CLOCK do cartucho no pino 57 do slot SNES; o PH1 que o núcleo usa não chega ao slot). O cartucho não diz mapper nem tamanho: vêm sempre do PC. `mapper` = mapper do núcleo, 0 a 14 (0 sem mapper, 1 ASCII8, 2 ASCII16, 3 Cross Blaim, 4 Game Master 2, 5 HAL Note, 6 Harry Fox, 7 Koei, 8 Konami sem SCC, 9 Konami com SCC, 10 MSX-DOS2, 11 PAC/FM-PAC, 12 R-Type, 13 Super Lode Runner, 14 Hudson Soft Bee Pack). No `DUMP_ROM`, `prg_kb` = **KB da ROM** dentro da faixa do mapper (tabela `msxmapsize` do OSCR, em `include/dumper/MsxCore.h`): 8 a 64 sem mapper, 64 a 512 no ASCII8, 64 a 1024 no ASCII16 e no Konami sem SCC, 128 a 1024 no Konami com SCC, 256 a 1024 no Koei, 16 ou 32 no Bee Pack, 384 no R-Type e o tamanho fixo nos outros (64, 128 ou 1024). No `READ_SAVE` e no `WRITE_SAVE`, o segundo campo (`ram_kb`) = **KB da SRAM**: 2 ou 8 no ASCII8 e no ASCII16, 8 no Game Master 2, 16 no HAL Note, 8 ou 32 no Koei, 8 no PAC/FM-PAC; os outros mappers dão `ERRO 0x000A` (sem save); fora da faixa, `ERRO 0x0004`. O `WRITE_SAVE` exige o arquivo com esse tamanho exato. `DETECT` (com `mapper` e o tamanho no segundo campo) usa o `setCS` do OSCR e lê 32 bytes de `$4000`: `status` 1 se todos forem iguais a `$00` ou `$FF` (slot vazio), senão 0; `name` = `MSX` com o cabeçalho "AB", `MSX (SEM AB)` sem ele; `rom_size` e `save_size` = o tamanho que esse campo daria como ROM ou como SRAM (0 sem combinação válida).

### Opções para V.Smile (D228)

Usa o núcleo `VSmile.cpp` do OSCR, só leitura de ROM, em palavras de 16 bits. A costura chama o `readROM` do OSCR com `romSize` = índice da tabela `romSizes`; única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. Sem `mapper`. `prg_kb` é o **tamanho da ROM em KB** e vale sempre: 4096, 6144 (dois chips: 4 MB com CSB1 e 2 MB com CSB2), 8192 ou 16384 (V.Motion: 8 MB com CSB1 e 8 MB com CSB1 e CSB2); outro valor dá `ERRO 0x0004`. O cartucho não informa o tamanho. `DETECT` lê 16 palavras do início do primeiro chip com o `read_rom_word` do núcleo: `status` 1 se todos os bytes forem iguais a `$00` ou `$FF` (slot vazio), senão 0; `rom_size` é o tamanho que o `prg_kb` do `DETECT` daria (0 sem tamanho válido). O fork não confere assinatura. O núcleo pede 3,3 V: o adaptador precisa de regulador próprio (`docs/planos/adaptadores.md#adaptador-vsmile`). `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/VsmCore.h`, testadas em `pc-tests/test_vsm.cpp`.

### Opções para Pokémon Mini (D227)

Usa o núcleo `PokemonMini.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR, que lê sempre 512 KB (`$00000` a `$7FFFF`); única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. O cartucho trava o endereço: o `readData` do núcleo manda A10 a A20 com HALE (PH0) e A0 a A9 com LALE (PH4) pelas mesmas linhas. Sem `mapper`; `prg_kb` 0 ou 512 (outro valor dá `ERRO 0x0004`). `DETECT` lê 32 bytes de `$2100` (primeiro endereço que o console lê do cartucho): `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0; `rom_size` é sempre 524288. O fork não confere assinatura. O núcleo pede 3,3 V: o adaptador precisa de regulador próprio (`docs/planos/adaptadores.md#adaptador-pokemini`). `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A` (o save fica no console). Regras puras em `include/dumper/PkmCore.h`, testadas em `pc-tests/test_pkm.cpp`.

### Opções para Magnavox Odyssey 2 / Videopac (D226)

Usa o núcleo `Odyssey2.cpp` do OSCR, só leitura de ROM. A costura chama o `readROM` do OSCR com `ody2mapper` = `mapper` e `ody2size` = índice de `prg_kb` na tabela `romSizes`; única mudança no núcleo: o `matchCRC` final sob `#if !OSCR_DUMPER`. `mapper` é o mapper da base do OSCR: **0** = cartucho comum (A10 sem ligação): 2 KB de `$0400`, 4 KB somando `$1400`, 8 KB somando `$2400` e `$3400`; 12 e 16 KB (Videopac+) trocam de banco pelo `bankSwitch` do núcleo (6 ou 8 bancos de 2 KB, do último ao primeiro); **1** = A10 ligado (Videopac 31 Musician e 40 4 in 1 Row): 4 KB contínuos de `$0000`. `prg_kb` vale sempre: 2, 4, 8, 12 ou 16 com o mapper 0; só 4 com o mapper 1; outra combinação dá `ERRO 0x0004`. `DETECT` lê 32 bytes de `$0400` (com /PSEN baixo, pelo `readData` do núcleo): `status` 1 se todos iguais a `$00` ou `$FF` (slot vazio), senão 0; `rom_size` é o tamanho do arquivo que o `mapper` e o `prg_kb` do `DETECT` dariam (0 sem combinação válida). O fork não confere assinatura. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. Regras puras em `include/dumper/OdyCore.h`, testadas em `pc-tests/test_ody.cpp`.

### Opções para Neo Geo Pocket (D202)

Usa o núcleo `NeoGeoPocket.cpp` do OSCR (`cartOn`, `getCartInfo`, `writeByte`, `readByte`, `cartOff`), só leitura de ROM. `getCartInfo` entra no modo autoselect da flash (escreve `AA/55/90` no chip e depois `F0`), lê o ID do fabricante e do dispositivo (tamanho de 512 KB a 2 MB; 4 MB para três títulos) e confere o cabeçalho "COPYRIGHT BY SNK CORPORATION" ou " LICENSED BY SNK CORPORATION"; nome, versão e tipo (mono ou cor) saem dele. O menu de tamanho do núcleo (chip desconhecido) fica desligado no fork (`#if !OSCR_DUMPER`). `readROM` do OSCR não é chamado (abre prompt e espera tecla); a costura repete o laço de leitura em blocos de 512 bytes. `prg_kb`: 0 = pelo ID do chip; 512, 1024, 2048 ou 4096 informa o tamanho e vale sempre; outro valor dá `ERRO 0x0004`. `DETECT`: `status` 1 se o ID do chip é `$FFFF` (nada responde), 0 com cabeçalho SNK, 4 se o chip responde mas o cabeçalho não é da SNK (com `prg_kb` o dump segue, como o "Continuar" do OSCR); `rom_size` é 0 com chip desconhecido. Chip desconhecido sem `prg_kb` dá `ERRO 0x0004`. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A`. O resumo do dumping.guide recomenda **ler pelo menos 6 vezes e comparar** (a leitura é pouco confiável). Regras puras em `include/dumper/NgpCore.h`, testadas em `pc-tests/test_ngp.cpp`.

### Opções para ColecoVision (D201)

Usa o núcleo `Colecovision.cpp` do OSCR, só leitura de ROM a partir de `$8000`. **A costura chama o `readROM` do OSCR (D215)**, com `romSize` = índice da tabela `COL`; única mudança no núcleo: o `matchCRC` final (base do cartão SD, que não existe aqui) sob `#if !OSCR_DUMPER`. A sondagem do `DETECT` usa o `readData` do OSCR. `prg_kb` é o **tamanho da ROM em KB** e vale sempre: 8, 12, 16, 20, 24 ou 32 (a tabela do menu do OSCR); outro valor dá `ERRO 0x0004`. O cartucho não informa o tamanho. `DETECT` lê 32 bytes de `$8000`: `status` 1 se todos forem iguais a `$00` ou `$FF` (slot vazio), 0 se começam por `$AA55` ou `$55AA` (assinatura do console), 4 se há dados sem assinatura (homebrew ou contato sujo); a assinatura é convenção do console, não do OSCR. `READ_SAVE` e `WRITE_SAVE` respondem `ERRO 0x000A` (cartucho sem save). Regras puras em `include/dumper/ColvCore.h`, testadas em `pc-tests/test_colv.cpp`.

### Opções para Master System, Game Gear e SG-1000 (D137)

Usam o núcleo `SMS.cpp` do OSCR sem alteração de leitura (`getCartInfo`, `readROM`, `readSRAM`, `writeSRAM`). O campo `mapper` é o **adaptador** e vale em `DETECT`, `DUMP_ROM`, `READ_SAVE` e `WRITE_SAVE` (o `DETECT` leva as opções no próprio quadro, como o programador de flash):

| Sistema | `mapper` | Modo do núcleo |
|---|---|---|
| 8 (SMS) | 0 | slot direto da placa `megadrive_sms` ou adaptador Raphnet (`SMSRaphnet`) |
| 8 (SMS) | 1, 2 | adaptador Retrode (`SMSRetrode`), Retron 3in1 (`SMSRetron`), no slot Mega Drive |
| 9 (Game Gear) | 0, 1 | Retron 3in1 (`GGRetron`), Retrode (`GGRetrode`) |
| 10 (SG-1000) | 0 | Raphnet (`SG1000Raphnet`) |

`prg_kb` é o **tamanho da ROM em KB** e vale sempre: SMS e Game Gear 32, 64, 128, 256, 512 ou 1024 (os tamanhos do menu do OSCR); SG-1000 8, 16, 24 ou 32; 0 = pelo cabeçalho. O cabeçalho "TMR SEGA" dá o tamanho (nibble de `$7FFF` e espelhamento); **sem cabeçalho** (Mark III, SG-1000, jogos antigos) o `DETECT` devolve `status` 4 e o `DUMP_ROM` sem `prg_kb` falha com `E_ARGUMENTO`. Slot vazio = o barramento lê um valor só (`$00` ou `$FF`): `status` 1. O save é sempre 32 KB (`READ_SAVE`/`WRITE_SAVE`; o cartucho de 8 KB aparece espelhado); o cabeçalho não diz se há SRAM (`save_type` 255), quem decide é o usuário. Valores fora das tabelas: `E_ARGUMENTO` (ou `status` 2 no `DETECT`). Regras puras em `firmware/oscr/include/dumper/SmsCore.h` (testes em `pc-tests/test_sms.cpp`). O firmware não conhece a tensão: Game Gear a 5 V é problema do adaptador (ver `docs/referencia/uso.md`).

### Opções para Nintendo 64 (D158)

Usa o núcleo `N64.cpp` do OSCR (`cartOn`, `idCart`, `readRom`, `readSave`, `writeSave`). O OSCR achava o tamanho da ROM e o tipo de save numa base de dados no cartão SD (CRC1 do cabeçalho); sem SD, **o PC faz a consulta** (`database/oscr/json/n64.json`, em `host/oscr_host/n64.py` e `gui/.../N64Games.kt`) e manda os dois valores nos comandos.

| Comando | Campos | Resultado |
|---|---|---|
| `DETECT` | nenhum | `status` 0 se os 64 primeiros bytes da ROM começam com `80 37 12 40` (z64); 1 slot vazio (um valor só, `$00` ou `$FF`); 4 há dados mas não é cabeçalho de N64. `name` = `CCCCCCCC IIII TÍTULO` (CRC1 do cabeçalho em hexadecimal, código do jogo e título, até 31 caracteres). `rom_size`, `save_size` e `save_type` vêm em 0: o cabeçalho não diz |
| `DUMP_ROM` | `prg_kb` = **tamanho da ROM em MB** (1 a 64; o campo guarda MB porque 64 MB não cabe em KB de 16 bits) | arquivo z64 (ordem do barramento) |
| `READ_SAVE`, `WRITE_SAVE` | `mapper` = **tipo de save** do OSCR | arquivo de save do tamanho abaixo |

Tipos de save (`mapper`): 0 nenhum, 1 SRAM de 32 KB, 2 SRAM de 96 KB (768 Kbit), 4 FlashRAM de 128 KB, 5 EEPROM de 4 Kbit (512 bytes, 64 páginas de 8), 6 EEPROM de 16 Kbit (2048 bytes, 256 páginas). Outro valor: `ERRO 0x0004`; tipo 0: `ERRO 0x000A` (sem save). A conferência depois de gravar o save é do PC (relê e compara): o `verifySaveData` e a releitura de `writeEeprom` do OSCR usam `rewind()` do arquivo, que o fluxo serial não tem; o núcleo foi alterado só nesses pontos e no `matchCRC` do fim de `readRom` (sem SD não há base), sob `OSCR_DUMPER`. **Não incluído:** gravação de ROM em flash repro, Gameshark, Xplorer, Controller Pak e teste de controle (a placa não tem o conector do controle).

### Opções de `DUMP_ROM` para NES/Famicom e Mega Drive

**Mega Drive:** só `prg_kb` conta e significa o **tamanho da ROM em KB** (0 = pelo cabeçalho, com redução automática quando a ROM aparece espelhada). Mínimo 32 KB; máximo 4 MB (8 MB com o mapper SSF2). `ERRO 0x0004` fora desses limites.

**SNES:** só no ExHiROM, `prg_kb` é o **tamanho da ROM em KB** (0 = pelo cabeçalho; cabeçalho de 8 MB vira 6 MB). Múltiplo de 64, máximo 8064; outro valor `ERRO 0x0004`. LoROM e HiROM ignoram as opções.

**SNES, acessórios e Test RAM (F-10, D178):** o terceiro campo opcional do SNES (`chr_kb`, o do tipo forçado) também leva o **acessório**, a partir de 0x8000: `0x8001` e `0x8002` = Sufami Turbo, slot A e B; `0x8003` = Game Processor RAM Cassette (GPC). Firmware que não conhece o acessório recusa o valor (`E_ARGUMENTO`; no `DETECT`, status 2) em vez de ler o adaptador como um SNES comum, porque o tipo só aceita 0 a 4. **Sufami Turbo:** `DETECT` e `DUMP_ROM` (só ROM): `ST::getHeader` confere o cabeçalho "BANDAI SFC-ADX" do adaptador (banco 0) e do cartucho do slot (bancos 32 e 64): sem um dos dois, `E_SEM_CARTUCHO` (status 1); o tamanho é 512 KB (cabeçalho em início + 16) ou 1 MB; o nome do `DETECT` é o do cartucho. O `DUMP_ROM` chama `ST::readSlot` do OSCR. `READ_SAVE` e `WRITE_SAVE` com Sufami: `E_ARGUMENTO`. **GPC:** `READ_SAVE` (chama `GPC::readRAM`) e `WRITE_SAVE` (exatamente 524288 bytes, senão `E_ARGUMENTO`), sem `DETECT` (status 2) e sem como saber se há cassete: sem ele a leitura devolve o que o barramento mostrar. A gravação é do fork (`src/dumper/SnesAcc.cpp`): o `GPC::writeRAM` do OSCR escolhe o arquivo no SD e confere relendo o arquivo com `rewind`, o que o fluxo não faz; o laço é o dele (protege desligada, 8 bancos $C0 a $C7 de 64 KB, protege religada) e a conferência é do PC. O GPC precisa do Si5351. **Test RAM:** `ERASE` do sistema 1 com `chip` = byte (0 a 255): `eraseSRAM` do OSCR sobrescreve a SRAM inteira com esse byte (`E_SEM_SAVE` se o cartucho não tem SRAM; `E_ARGUMENTO` se `chip` > 255). O OSCR lê o save, escreve 0x0F e 0xF0, grava o save de volta e confere; aqui o PC faz o backup e a restauração (a SRAM não cabe na RAM do Arduino) e chama o `ERASE` duas vezes (`ram-test`). Nunca rodou em hardware.

**SNES, tipo de ROM forçado (F-2, D164):** o terceiro campo opcional (`chr_kb`, que o SNES não usa) leva o **tipo** em `DETECT`, `DUMP_ROM`, `READ_SAVE` e `WRITE_SAVE` (neste, o terceiro campo depois de `mapper` e da RAM): 0 = pelo cabeçalho (padrão), 1 = LoROM, 2 = HiROM, 3 = SA-1, 4 = ExHiROM; maior que 4 dá `ERRO E_ARGUMENTO` (no `DETECT`, status 2). O firmware chama `getCartInfo` do OSCR, troca `romType` e recalcula os bancos com a mesma fórmula do OSCR (`include/dumper/SnesType.h`, testado em `pc-tests/test_snes_type.cpp`). Com tipo **e** `prg_kb` informados, um cabeçalho ilegível não recusa o cartucho. Não há campo novo no fio: um firmware sem este recurso lê só o que sempre leu e **ignora o tipo em silêncio** (o host não tem como saber; confira o `name` e o tamanho no `detect`). Não se usa `mapper` porque o `WRITE_ROM` do SNES o usa como código do chip.


**Saves do Mega Drive** (`READ_SAVE` e `WRITE_SAVE`): a SRAM ou a EEPROM serial, conforme o cabeçalho; sem opções. **RAM de backup do Sega CD** (F-16, D179): o `DETECT` reconhece o cartucho pelo primeiro word e pelo checksum (função `getCartInfo` do OSCR) e devolve `status` 0, `rom_size` 0, `save_size` 128 KB (cartucho oficial) ou 512 KB (Ultra CD), `save_type` 5 e `name` `Sega CD RAM`; `READ_SAVE` e `WRITE_SAVE` chamam `readBram` e `writeBram` do OSCR, `DUMP_ROM` dá `E_ARGUMENTO`. O fio de `/MRES` (B2) a `/VRES` (B27) que o OSCR pede para gravar já existe nas placas (os dois vão ao D17; ver `docs/referencia/uso.md`). **Sonic & Knuckles com jogo encaixado:** `rom_size` do `DETECT` já inclui o jogo de cima (e o Sonic 2 inteiro quando é ele), igual ao que o `DUMP_ROM` envia (D180). **Mapper por banco (D181):** `DUMP_ROM` do Mega Drive com `mapper` 1 (Lion King 3) ou 2 (Pokémon Stadium) e `prg_kb` = tamanho (potência de 2, 128 KB a 4 MB) lê a ROM em pedaços de 32 KB: grava o banco (byte em `$700000`) e lê `$000000` a `$007FFF`; `mapper` 3 (Star Odyssey, D183) usa `prg_kb` múltiplo de 256 (256 a 2048) e pedaços de 256 KB: grava a base `n << 4` em `$000F00` e lê `$000000` a `$03FFFF`; mapa de registrador do MAME (`rom.cpp`, BSD-3), **não vem do OSCR e nunca foi conferido em cartucho**; sem detecção automática (escrever em `$700000` num flash repro pode ser perigoso); fora disso `E_ARGUMENTO`. Regras puras em `include/dumper/MdBank.h` (`pc-tests/test_mdbank.cpp`). **Realtec:** o `DETECT` devolve `name` `Realtec` e `rom_size` 512 KB, e o `DUMP_ROM` lê com `readRealtec` do OSCR (registradores `$400000` e `$404000`). Na gravação da EEPROM cada `DATA` pode levar vários segundos (ver D49).

**Saves do NES/Famicom** (`READ_SAVE` e `WRITE_SAVE`): contam o `mapper` e o segundo campo (`prg_kb`), que aqui é o **tamanho da RAM em KB** (0 = 8). Só 1 (MMC1), 155 (MMC1), 4 (MMC3), 5 (MMC5), 69 (FME-7), 118, 16, 159, 19, 80, 82 e, pelo ramo `default` do `readRAM`/`writeRAM` (8 KB; ligar e desligar a RAM em cada chip), 21, 25, 26 (VRC6), 68, 85 (VRC7) e 153 têm save aceito (F-14, D184): PRG-RAM com bateria de 8 KB em $6000-$7FFF e, nos de D184, **16** = EEPROM serial 24C02 de 256 bytes (I²C, `eepromRead`/`eepromWrite` do OSCR), **159** = 24C01 de 128 bytes, **19** (Namco 163) = SRAM de 8 KB, ou, com `prg_kb` = 1, os 128 bytes de RAM interna do chip, **80** (Taito X1-005) = 128 bytes em `$7F00`, **82** (X1-017) = 5 KB em `$6000`-`$73FF`. Nesses mappers o tamanho do `WRITE_SAVE` é o do chip, não 8 KB. O mapper 1 aceita também 16 KB (SOROM) e 32 KB (SXROM), em bancos de 8 KB escolhidos pelo registrador CHR 0 do MMC1. O mapper 5 aceita 16 KB (dois chips de 8 KB, bancos 0 e 4 em `$5113`) e 32 KB (bancos 0 a 3 em `$5113`); a gravação libera a proteção (`$5102`/`$5103`) a cada byte e protege de novo no fim. O mapper 69 liga a RAM pelo comando 8 (`$A000 = $C0`) e desliga no fim. Outro tamanho, ou 16/32 nos mappers 4 e 69: `ERRO 0x0004`. **Firmware baseado no OSCR (fork, D75):** o mapper 4 com MMC6 (assinatura "STAR") tem RAM de 1 KB e o `WRITE_SAVE` tem que mandar 1.024 bytes; PRG e CHR precisam ser potência de 2 e os mappers 0 e 3 aceitam PRG de até 32 KB. Outro mapper: `ERRO 0x000A`. No `WRITE_SAVE` o tamanho do arquivo tem que bater com a RAM. A gravação confere cada byte; cartucho sem RAM ou com RAM protegida dá `ERRO 0x0007`.

**GBA 369-in-1, leitura (F-18, D174):** `DUMP_ROM` do GBA com o bit 15 do `mapper` ligado (`0x8000 | (bloco << 8)`; bits 0 a 7 e 14 em 0; bloco de 0 a 63, de 4 MB) chama `read369in1` do OSCR ("Read 256MB" e "Read Offset"). Neste modo `prg_kb` é o **tamanho em MB** (não em KB, porque 256 MB não cabe em 16 bits): 0 só vale no bloco 0 e lê os 256 MB; de 1 a 32 MB, e a partir de 4 MB só múltiplos de 4 (o laço do OSCR lê blocos inteiros de 4 MB); a leitura não pode passar do fim dos 32 MB em que o bloco cai (o OSCR não confere e leria além da janela). Pedido fora disso: `ERRO 0x0004`. O mapper comum do GBA (tipo de save, 0 a 6) nunca liga o bit 15, então os pedidos antigos não mudam. O tamanho máximo de um fluxo de leitura subiu de 64 para 256 MB (`MAX_STREAM_BYTES`); a 1 Mbaud, os 256 MB levam cerca de 45 minutos. Regras em `firmware/oscr/include/dumper/Gba369.h`, `host/oscr_host/gba369.py` e `gui/shared/.../Gba369.kt` (três testes conferem as mesmas constantes). Nunca rodou em hardware.

**Saves do GBA** (`READ_SAVE` e `WRITE_SAVE`): o campo `mapper` é o **tipo de save**, com a numeração do OSCR: 0 ou 3 = SRAM/FRAM 32 KB (padrão), 1 = EEPROM 512 bytes, 2 = EEPROM 8 KB, 4 = Flash 64 KB, 5 = Flash 128 KB (dois bancos de 64 KB, trocados pelo comando AA/55/B0). Outro valor: `ERRO 0x0004`. `DETECT` continua sem saber o tipo (`tipo_save` 255, 32 KB). O host acha o tipo na ROM já lida procurando `FLASH1M_V`, `FLASH512_V`, `FLASH_V`, `EEPROM_V`, `SRAM_F_V` ou `SRAM_V`. `WRITE_SAVE` do GBA usa o mesmo campo `mapper` (tipos 0 e 3 a 5 e 1/2 como acima; ver D48): `ERRO 0x0004` se o tamanho não bate com o tipo, `ERRO 0x0007` se o chip Flash é desconhecido, não apaga ou a conferência falha. Cada `DATA` pode levar até ~1 s (EEPROM), por isso o host espera `long_timeout` pelo `ACK`.

**NES/Famicom:**

O cartucho de NES não tem cabeçalho com o mapper. Para mappers diferentes de 0 o host informa `mapper`, `prg_kb` (múltiplo de 16) e `chr_kb` (múltiplo de 8, 0 se o cartucho usa CHR-RAM). Mappers aceitos: 0, 1 (MMC1, PRG até 256 KB), 2, 3, 4, 5 (MMC5, PRG até 1 MB), 7, 9 (MMC2, PRG até 128 KB), 10 (MMC4, PRG até 256 KB), 11 (PRG e CHR até 128 KB), 66 (PRG até 128 KB, CHR até 32 KB), 69 (PRG até 512 KB), 71, e os de CHR-ROM 33/48 (PRG e CHR até 256 KB), 70 (PRG 256 KB, CHR 128 KB), 75 e 78 (PRG e CHR até 128 KB), 79 (até 64 KB cada), 87 (até 32 KB cada), 118 (PRG 512 KB, CHR 256 KB) e 206 (PRG 128 KB, CHR 64 KB); 30 (UNROM 512 e NES Maker flash; PRG até 512 KB, só CHR-RAM, D78); do lote de D64: 13 (CPROM, PRG 32 KB), 34 (BxROM/NINA-001, PRG 512 KB, CHR 64 KB), 67 (PRG e CHR 128 KB), 68 (256 KB cada), 72 (128 KB cada), 73 (VRC3, PRG 128 KB), 86 (PRG 128 KB, CHR 64 KB), 92 (PRG 256 KB, CHR 128 KB), 93 e 94 (PRG 128 KB), 140 e 152 (128 KB cada), 180 (PRG 128 KB) e 184 (32 KB cada); **do lote de D184 (F-14)**, com os limites dos comentários do `readPRG`/`readCHR` do núcleo: 16 e 159 (Bandai FCG), 18 (Jaleco SS8806) e 19 (Namco 163): PRG e CHR até 256 KB; 32 (Irem G-101): PRG 256 KB, CHR 128 KB; 65 (Irem H-3001): 256 KB cada; 80 e 82 (Taito X1-005 e X1-017): PRG 128 KB, CHR 256 KB; 85 (VRC7): PRG 512 KB, CHR 128 KB; 153 (Bandai, CHR-RAM): PRG 512 KB; 154: 128 KB cada; 155 (MMC1 com RAM sempre ligada, mesmos limites do 1); 207 (Taito X1-005 variante): PRG 256 KB, CHR 128 KB; **VRC2, VRC4 e VRC6 (D185):** 21 (VRC4a/c; CHR só 128 ou 256 KB, o núcleo separa as duas variantes pelo tamanho), 22 (VRC2a, CHR 128 KB), 23 (VRC2b/VRC4e/f; o núcleo detecta o VRC4e pela data em `$9FF6`), 24 e 26 (VRC6a/b; CHR 128 KB no 24) e 25 (VRC2c/VRC4b/d): PRG até 256 KB, CHR-ROM obrigatório (mappers 2, 7, 71, 13, 73, 93, 94, 180 e 153 só com CHR 0; 79, 87, 78, 75, 70, 33, 48, 118, 206, 67, 68, 72, 92, 86, 140, 152, 184, 16, 159, 18, 32, 65, 80, 82, 154 e 207 exigem CHR; 34 aceita CHR 0 (BxROM) ou CHR-ROM (NINA-001); 7, 11, 66, 34, 86, 140 e 13 com PRG múltiplo de 32 KB). O mapper 34 espera 200 ms depois de cada troca de banco, então um PRG de 512 KB leva ~3 s a mais. Acima dos limites: `ERRO 0x0002`. `ERRO 0x0002` = mapper não suportado; `ERRO 0x0004` = tamanhos inválidos. O arquivo sai com cabeçalho iNES de 16 bytes (mapper nos nibbles dos bytes 6 e 7; espelhamento e bateria ficam 0). Os valores corretos vêm do banco do No-Intro/NESCartDB ou de uma ROM já conhecida do mesmo jogo.

### Sistema 7: programador de flash genérico (D85)

Lê, apaga, identifica e grava flash e EPROM fora de cartucho de console (adaptadores de flash do OSCR), com as funções de `Flash.cpp`. Campos nos comandos: `chip` (u16; a parte baixa escolhe o barramento) e os dois tamanhos.

| `chip` | Barramento | `prg_kb` | `chr_kb` | Origem no OSCR |
|---|---|---|---|---|
| 1 | flash de 8 bits no adaptador de flash (`mapping` 0) | tamanho do chip em KB (1 a 8192) | tipo do flash \| (log2 do setor << 4) \| (log2 do buffer << 9); 0 = não informado | `setup8`, `id8`, `menuFlash8` |
| 2 | flash de 8 bits PLCC32 no adaptador de SNES (`mapping` 3) | idem | idem | idem |
| 3 | flash de 16 bits | tamanho do chip em KB | 0 | `setup16`, `idFlash16`, `menuFlash16` |
| 4 | EPROM 27C322 | ignorado (4096) | 0 | `setup_Eprom`, `menuEPROM` |
| 5 | flash de um cartucho de Mega Drive no slot MD: **só `DETECT`** | 0 | 0 | `MdFlash::identify` (tabela de `MdFlashCore.h`) |

- `DETECT` com `chip` = 5: identifica o flash do cartucho de Mega Drive pela tabela do firmware. `nome` = `NOME FFDD` (fabricante e dispositivo em hexa) e `rom_size` = capacidade do chip; `status` 0 = chip da tabela, 1 = ID desconhecido (`nome` = `? FFDD`, ou `CFI 32Mbit FFDD` se o chip respondeu à consulta CFI: então `rom_size` é o tamanho dito pelo CFI, só informativo, sem gravação). Ler, apagar e gravar com `chip` = 5 dão `E_ARGUMENTO`: use `DUMP_ROM` e `WRITE_ROM` do sistema Mega Drive. A sondagem escreve comandos de ID no cartucho (ROM de máscara os ignora).
- `DETECT` (com as opções): lê o ID do chip, devolvido como texto em `nome`. No flash de 8 bits sem tipo, devolve `I=XXXX A=XXXX B=XXXX S=XXXX`, os IDs pelas quatro rotinas do `id8` do OSCR (Intel 28F, AMD 29F032, AMD 29F1610, SST 39SF040); `status` 1 se nenhuma respondeu (0000 ou FFFF). O banco CRDB do OSCR, que traduzia o ID em tipo e tamanho, não existe no fork: o usuário informa o tipo.
- `DUMP_ROM`: lê o chip inteiro (`prg_kb` KB). A verificação de "em branco" é do PC (tudo 0xFF).
- `ERASE`: apaga. No 8 bits o tipo é obrigatório; a EPROM não se apaga.
- `WRITE_ROM`: apaga e grava (8 e 16 bits); na EPROM confere antes que está em branco (`E_CARTUCHO_IO` se não). Tamanho múltiplo de 512 e que cabe no chip. A conferência é a leitura de volta do PC.
- Os laços do OSCR (apagar, esperas de status) não têm limite de tempo.

## 5. `DETECT_RESP`

```
u8  sistema
u8  status          0 = cartucho detectado, 1 = nenhum cartucho, 2 = não suportado, 3 = erro de hardware, 4 = cabeçalho inválido (há dados, mas o checksum do cabeçalho não confere: contato sujo ou ROM de hack; SNES e Game Boy) ou, no Mega Drive, cabeçalho ilegível com o `/CART` (D50, placa v. 1.2) baixo, isto é, há cartucho mas ele não leu, ou cabeçalho lido sem a marca "SEGA" em $100 nem em $101 (H-11, D270: pirata sem cabeçalho padrão ou cartucho de outro sistema no barramento; os campos vêm preenchidos e o `DUMP_ROM` segue normal); 5 = índice além da lista (GB Smart Card, sistema 33: o cartucho tem menos jogos; D249)
u32 tamanho_rom     bytes (0 se desconhecido)
u32 tamanho_save    bytes (0 se não tem)
u8  tipo_save       0 = nenhum, 1 = SRAM, 2 = FLASH, 3 = EEPROM, 255 = desconhecido
u8  n               tamanho do nome
n   nome            ASCII (título interno do cartucho; vazio se desconhecido)
```

## 6. Fluxo de uma leitura (`DUMP_ROM` / `READ_SAVE`)

```
host  -> DUMP_ROM(sistema, bloco)           seq = S
disp  -> BEGIN(tipo, tamanho, bloco)        seq = S
host  -> ACK(offset=0)                      libera o primeiro bloco
disp  -> DATA(offset=0,   bytes[0..bloco))  seq = S
host  -> ACK(offset=0)                      confirma o bloco de offset 0
disp  -> DATA(offset=512, bytes[...])
host  -> ACK(offset=512)
...
disp  -> END(total, crc32)                  seq = S
host  -> ACK(offset=total)                  confirma o fim
```

- **Janela de 1 bloco (pare-e-espere).** O dispositivo só envia o próximo `DATA` depois do `ACK` do anterior. O último bloco pode ser menor que `bloco`.
- Se o host receber um `DATA` com CRC ruim ou `offset` inesperado, envia `NAK(offset)` e o dispositivo reenvia aquele bloco (até 3 vezes; depois `ERRO` 0x0005).
- O host monta o arquivo pelo `offset` (aceita bloco repetido com os mesmos bytes) e, no `END`, confere `total` e o `crc32` do arquivo inteiro. O host mostra o CRC32 para comparar com o No-Intro.
- `ABORT` do host a qualquer momento cancela o fluxo; o dispositivo responde `ACK(0)` e volta ao estado ocioso.

## 7. Escrita de save (`WRITE_SAVE`)

```
host  -> WRITE_SAVE(sistema, tamanho, bloco)  seq = S
disp  -> ACK(offset=0)                        pronto para receber (ou ERRO)
host  -> DATA(offset=0, bytes)
disp  -> ACK(offset=0)
...
host  -> END(total, crc32)
disp  -> ACK(offset=total)                    gravou e verificou, ou ERRO
```

O dispositivo só grava na memória do cartucho **depois** do `END` com CRC32 correto. Em caso de `ERRO`, o save do cartucho não é alterado.

## 8. Códigos de erro (`ERRO`)

| Código | Significado |
|---|---|
| 0x0001 | comando desconhecido ou não suportado nesta compilação |
| 0x0002 | sistema desconhecido ou não suportado |
| 0x0003 | nenhum cartucho detectado |
| 0x0004 | argumento inválido (tamanho, bloco) |
| 0x0005 | número máximo de reenvios excedido |
| 0x0006 | CRC32 do arquivo não confere |
| 0x0007 | erro de leitura/gravação no cartucho |
| 0x0008 | dispositivo ocupado |
| 0x0009 | abortado |
| 0x000A | cartucho não tem save |
| 0x000B | chip de flash não reconhecido (`WRITE_ROM`): nada foi gravado |
| 0x000C | reservado (era `cartucho desligado`, retirado em D139: o 5V dos slots fica sempre ligado) |

## 9. Vetores de teste

CRC32 (IEEE, igual ao `zlib.crc32`):

| Entrada (ASCII) | CRC32 |
|---|---|
| `123456789` | `0xCBF43926` |
| (vazio) | `0x00000000` |
| `OSCR` | `0xD2F82B80` |

Quadro `INFO` com `seq = 0x01`: `A5 5A 01 01 00 00 4E D2 3A 98` (o CRC32 de `01 01 00 00` é `0x983AD24E`, gravado em little-endian). Os testes unitários do host (`host/tests/test_protocol.py`) e do firmware (`firmware/oscr_serial/tests/`) contêm os bytes exatos e devem passar nos dois lados.

Padrão do modo `MOCK` (para `DUMP_ROM` com sistema 255 ou 0): tamanho 32.768 bytes; o byte no offset `i` é `(i * 7 + (i >> 8)) & 0xFF`. O CRC32 esperado do arquivo inteiro é calculado nos testes (e mostrado pela CLI).

## 10. Compatibilidade e evolução

`versão_proto` no `INFO_RESP`. Mudanças que quebram o formato incrementam a versão; o host recusa versão maior que a que conhece. Campos novos só entram no fim dos payloads (o receptor ignora bytes a mais).

## 9. `WRITE_ROM` (gravação de ROM em flash, D77)

Fluxo igual ao do `WRITE_SAVE` (`ACK` inicial, blocos `DATA` com `ACK` por bloco, `END` com o CRC32), com uma diferença que importa: **o primeiro `ACK` só sai depois que o firmware conferiu o chip e apagou o que era preciso** (`Backend::rom_prepare`) **e o núcleo do OSCR pediu o primeiro byte** (D245; vale também para o `WRITE_SAVE` dos núcleos do OSCR: entre o apagamento e a primeira leitura o núcleo faz `printLineSync`, que espera a TX esvaziar e dá `delay(25)`). A UART do AVR guarda 64 bytes e perderia os blocos que chegassem durante um apagamento de segundos, então o PC só manda dados depois do `ACK`. Por isso o host espera esse `ACK` por até 90 s (300 s nos acessórios do SNES; **600 s no Mega Drive, no GBA e no N64**, onde apagar e conferir em branco um repro de vários MB leva minutos, D245) e **nunca reenvia o comando** (reenviar apagaria de novo).

Campos: `sistema` (NES = 2 ou Famicom = 3), `tamanho` (bytes do que vai ser enviado), `chip`, `prg_kb`, `chr_kb`. O PC tira o cabeçalho iNES (o arquivo enviado é PRG e depois CHR) e escolhe o chip; `tamanho` tem que ser `(prg_kb + chr_kb) * 1024`.

| chip | Cartucho | PRG | CHR | Origem no OSCR |
|---|---|---|---|---|
| 1 | NES Maker, SST 39SF040 (mapper 30); aceita também a SF010A (128 KB) e a SF020A (256 KB), D195 | múltiplo de 16 KB, até 512 KB (e até o tamanho do chip achado: senão `E_ARGUMENTO` antes de apagar) | 0 | `NESmaker_*` em `NES.cpp` |
| 2 | A29040B (mapper 0) | 16 ou 32 KB | 0 ou 8 KB | `A29040B_*` em `NES.cpp` |

**SNES (D79, D82):** `sistema` = 1; o campo `chip` (u16) é `(disposição << 8) | fiação`. Fiação: 1 = LoROM, 2 = HiROM, 3 = ExLoROM, 4 = ExHiROM (3 e 4 só no modo genérico). `tamanho` = bytes da ROM sem o cabeçalho de copiadora (múltiplo de 512). O `rom_prepare` identifica o chip e apaga **todos** os chips (E_FLASH se não responde ou é menor que o necessário); depois os dados entram na ordem dos segmentos.

| disposição | Menu do OSCR | `prg_kb` | `chr_kb` | Trechos do fluxo (chip, endereço, bytes, de onde no arquivo) |
|---|---|---|---|---|
| 0 | CFI, 1x 2MB / 1x 4MB | 2048 ou 4096 | 0 | chip 1, 0, tamanho, 0 |
| 1 | CFI, 2x 2MB | 4096 | 0 | chip 1: 0, min(tam, 2 MB), 0; chip 2: 0, tam − 2 MB (ou 0), a partir de 2 MB |
| 2 | CFI, 2x 4MB | 8192 | 0 | ROM de 6 a 8 MB; chip 1: tam − 4 MB do arquivo a partir de 4 MB; chip 2: 4 MB do começo |
| 3 | CFI, 4x 2MB | 8192 | 0 | ROM de 6 a 8 MB; chip 1: arquivo 4 a 6 MB; chip 2: 6 a 8 MB (vazio se a ROM tem 6 MB); chip 3: 0 a 2 MB; chip 4: 2 a 4 MB |
| 4 | CFI, 1x 8MB | 8192 | 0 | ROM de 6 ou 8 MB; chip 1 endereço 0: arquivo a partir de 4 MB (tam − 4 MB); endereço 4 MB: arquivo 0 a 4 MB |
| 0x10 (genérico) | LoROM/HiROM (P0), ExLoROM/ExHiROM (P1) | tamanho do chip em KB (1024 a 8192) | tipo do flash \| (log2 do setor em bytes << 4) \| (log2 do buffer em bytes << 9) | o arquivo inteiro, na ordem |

As disposições 1 a 4 são as regras do `adjustFileSizeOffset` e do `writeCFI` do OSCR (Flash.cpp) aplicadas pelo PC: o firmware não faz `seek` no fluxo, então o PC manda os trechos já reordenados, e o plano está em `firmware/oscr/include/dumper/SnesPlan.h` (código puro, testado em `pc-tests/test_snes_plan.cpp`), espelhado em `host/oscr_host/romimage.py` (`snes_plan`) e `RomImage.kt`, com os mesmos vetores nos três testes. Os chips apagam ao mesmo tempo e o firmware espera DQ7 de cada um por até 80 s no total. Em 1x 8MB o OSCR só se comporta bem com 6 ou 8 MB (em outros tamanhos lê além do fim do arquivo), então só esses dois são aceitos.

**GBA (D83):** `sistema` = 5; `chip` = `(bloco << 8) | 1`, em que o bloco (0 a 63, de 4 MB) só vale no 369-in-1 ("Write Offset" do OSCR; bloco 0 é o "Write 256MB"); `prg_kb` = tamanho da ROM em KB (limitado a 65535, informativo); `chr_kb` = 0; `tamanho` = bytes da ROM (múltiplo de 1 KB; até 32 MB, ou até 256 MB no bloco 0 do 369-in-1). O `rom_prepare` lê o ID com `idFlashrom` do OSCR (`E_FLASH` se não reconhece), recusa bloco ≠ 0 fora do 369-in-1 (`E_ARGUMENTO`) e apaga o que a ROM ocupa. Chips: Intel 4000L0YBQ0 (`0x8802`) e 4400L0ZDQ0 (`0x8816`), MX29GL128E, MSP55LV128(N), PC28F256M29 e M29W128GH (`0x227E`, distinguidos pelo fabricante), 369-in-1 F0088H0 (`0x8812`). O firmware (`src/dumper/GbaFlash.cpp`) chama as funções do OSCR na ordem do `flashRepro`, sem o `verifyFlashrom` (que relê o arquivo). Para a conferência, o `DUMP_ROM` do GBA passou a aceitar `prg_kb` como tamanho da ROM (a detecção por espelho vê o flash inteiro). Laços do OSCR sem limite de tempo.

**N64 (F-19, D176):** `sistema` = 11; `chip` = 1 (flash repro; o firmware identifica o chip pelo ID); `prg_kb` = tamanho da ROM em KB (limitado a 65535, informativo); `chr_kb` = 0; `tamanho` = bytes da ROM em ordem z64, **múltiplo de 128 KB, de 128 KB a 64 MB** (o `flashRepro` do OSCR lê o arquivo em setores de 128 KB, ou 32 KB no MX29LV640; o host converte v64 e n64 para z64 e completa com `$FF`). O `rom_prepare` lê o ID com `idFlashrom` do OSCR (`E_FLASH` se `cartSize` fica 0: ROM de máscara ou chip fora da lista), recusa ROM maior que o chip achado (`E_ARGUMENTO`; o OSCR divide por 1 MB e arredonda para baixo, aqui a conta é em bytes), apaga (`eraseSector(0x20000)` nos 227E, `eraseSector(0x8000)` no MX29LV640, `eraseMSP55LV100`, `eraseIntel4400`) e confere em branco com `blankcheckFlashrom` (`E_FLASH` se não ficou em branco; sem isso o OSCR não grava). Chips: Spansion S29GL256N (32 ou 64 MB, um ou dois chips) e S29GL128N, ST M29W128GL, Macronix MX29LV640 (um ou dois), Intel 4400L0ZDQ0 e 512M29EW, Fujitsu MSP55LV100S e MSP55LV512. **Desvios do OSCR:** o menu de chip desconhecido (tamanho, buffer e setor à mão) não existe: chip desconhecido é recusado, porque o OSCR calcula o tamanho do setor a partir da tabela de buffers (defeito dele); o `verifyFlashrom` (que relê o arquivo) é feito pelo PC, lendo o cartucho de volta (`DUMP_ROM` do N64, `prg_kb` em MB, comparando só o prefixo gravado). O apagamento e o blankcheck de até 64 MB levam minutos antes do primeiro ACK: o host espera 600 s por padrão no N64 (`--begin-timeout`). Laços do OSCR sem limite de tempo. Gameshark e Xplorer 64: ver o parágrafo seguinte.

**N64, Gameshark e Xplorer 64 (F-19, D177):** a flash do próprio acessório, não de um cartucho de jogo. `WRITE_ROM` do sistema 11 com `chip` = 2 (Gameshark) ou 3 (Xplorer 64). **Gameshark:** `tamanho` = múltiplo de 16 KB, de 16 KB a 1 MB (páginas de 256 bytes nos 2 x 29LE010 e parentes, setores de 16 KB no SST 28LF040); o `rom_prepare` lê o ID (`unlockGSAddressRanges` e `idGameshark` do OSCR: 0x0808 SST 29LE010, 0x3535 AT29LV010A, 0x0707 SST 29EE010, 0x0404 SST 28LF040; outro valor: `E_FLASH`), recusa o que não cabe no chip achado (256 KB nos três primeiros, 1 MB no último; `E_ARGUMENTO`), apaga (`eraseGameshark`) e confere em branco (`blankCheck`, `E_FLASH` se falhar). **Xplorer 64:** `tamanho` = exatamente 262144; ID por `idXplorer` (0x0808); `eraseXplorer` e `blankCheck_XP64`. **O Xplorer 64 recebe o arquivo reordenado pelo PC:** o `writeXplorer` do OSCR busca a palavra j do buffer em `unscramble(j)` do arquivo com `seekSet`, e o `StreamFile::seekSet` do fork só aceita ficar onde está; então o host manda, na posição j do fluxo, a palavra `unscramble(j)` do arquivo (`split_xplorer`; a função é a do OSCR, e um teste do host a confere contra o texto do `N64.cpp`), e o firmware chama o `writeXplorer` do OSCR sem mudança. O CRC32 do `END` é o do fluxo reordenado. **Backup obrigatório antes de apagar:** `DUMP_ROM` do sistema 11 com o **bit 15 do `mapper` ligado** e o chip nos bits 0 a 7 (`0x8002` Gameshark, `0x8003` Xplorer 64; o `prg_kb` é ignorado) chama `backupGameshark` (256 KB, ou 1 MB no SST 28LF040) ou `backupXplorer` (256 KB) do OSCR; ID desconhecido: `E_FLASH`; qualquer outro valor com o bit 15: `E_ARGUMENTO`. O bit 15 evita confundir com o `mapper` comum do N64 (tipo de save, 0 a 6). A CLI e a GUI leem esse backup, gravam em `--backup-dir` (padrão `~/oscr_backups`) e só então mandam o `WRITE_ROM`; `--no-backup` pula (a flash do acessório não tem outra cópia). A conferência depois de gravar é a leitura de volta com o mesmo `DUMP_ROM`, comparando só o tamanho gravado. Laços do OSCR sem limite de tempo. O OSCR avisa que o SST 29EE010 (0x0707) talvez exija 5 V para gravar: o N64 daqui fica em 3,3 V; leitura funciona, **gravação nesse chip não foi testada por ninguém**.

**SNES, BS-X e SF Memory (F-11, D187):** no mesmo terceiro campo de acessório, `0x8004` = Memory Pack do BS-X (`DUMP_ROM`, 1 MB; confere antes o checksum `8B86` em `$00:FFDE` do cartucho base: sem ele `ERRO 0x0003`), `0x8005` = SRAM do BS-X (`READ_SAVE` e `WRITE_SAVE`, 32.768 bytes, bancos `$10` a `$17`, `$5000` a `$5FFF`), `0x8006` = flash inteira do SF Memory Cassette (`DUMP_ROM`, 4 MB), `0x8007` = mapeamento do SFM (`DUMP_ROM`, 512 bytes), `0x8010` a `0x8016` = jogo 0 a 6 do SFM (`DUMP_ROM`: o firmware destrava o cassete, lê o menu (`getGames` do OSCR), troca para o jogo, espera `7Dh` com no máximo 5 tentativas e lê o jogo; índice que não existe no menu: `ERRO 0x0007`). Só o GPC e a SRAM do BS-X gravam; os outros recusam `WRITE_SAVE` com `ERRO 0x0004`. **Game Boy, acessórios (F-17, D186):** `DUMP_ROM` do sistema 6 com `mapper` de 1 a 6 lê um acessório em vez de um jogo (sem cabeçalho de jogo, `prg_kb` e `chr_kb` ignorados): 1 Pelican (`readPelican`: 256 KB com 29EE020/W29C020, 512 KB com SST 28LF040), 2 Datel Mega Memory (`readMegaMem`: ROM de 16 KB e depois 32 bancos de 16 KB de dados, 540.672 bytes no total), 3 GameShark GBC (`readGameshark`: SST 39SF010, 128 KB), 4 GB Memory Module (`readROM` do `GameBoyMem`, 1 MB), 5 mapeamento do GB Memory Module (`readMapping`, 128 bytes), 6 GB Smart Card (`readFlash`, 4 MB). Outro valor: `ERRO 0x0004`. Sem o acessório (ID desconhecido) a leitura termina sem bytes: `ERRO 0x0007`; o GB Memory Module sem o módulo estourava num laço sem fim no OSCR e agora vira o mesmo erro (limite de 10 tentativas). **Gravação (D188):** `WRITE_ROM` do sistema 6 com `chip` 9 = Pelican (arquivo de 262.144 bytes no W29C020/29EE020 ou de 524.288 no SST 28LF040; o tamanho tem que bater com o chip achado, `ERRO 0x0004` antes de apagar), 10 = Mega Memory (só o chip de dados, 524.288 bytes), 11 = GameShark GBC (131.072 bytes); ID desconhecido: `ERRO 0x000B`; apagar que não deixa tudo `FF`, ou byte que não grava no limite de tempo: `ERRO 0x0007`. As sequências são as de `writePelican`, `writeMegaMem` e `writeGameshark` do OSCR, com todo laço de espera limitado e sem a conferência que relê o arquivo (o PC lê de volta com `DUMP_ROM` e `mapper` 1, 2 ou 3; no Mega Memory descarta os 16 KB de ROM que vêm antes). O PC lê o backup do acessório antes de apagar (`--no-backup` desliga). **Módulos da Nintendo (D189):** `WRITE_ROM` do sistema 6 com `chip` 12 = GB Memory Module (ROM de 1.048.576 bytes, `writeFlash` do `GameBoyMem`), 13 = mapeamento do GB Memory Module (128 bytes, `writeMapping`), 14 = GB Smart Card 32M (4.194.304 bytes, as duas LH28F016SUT, `writeFlash` do `GameBoySmart`). O tamanho tem que ser exato (`ERRO 0x0004` antes de apagar). ID: o GB Memory só grava com o ID `C289` (senão `ERRO 0x000B`); o GB Smart recusa ID `0000` ou `FFFF` em qualquer das duas flashes (o OSCR não confere ID nenhum). Apagar que não fica em `FF` ou página que não grava no limite de tempo: `ERRO 0x0007`. O PC lê o backup antes de apagar (`DUMP_ROM` com `mapper` 4, 5 ou 6; `--no-backup` desliga) e confere depois pela mesma leitura. **Memory Pack do BS-X e SF Memory Cassette (D190):** `WRITE_ROM` do sistema 1 (SNES) com `chip` = `0x2001` (Memory Pack, arquivo de 1.048.576 bytes), `0x2002` (flash do SFM, 4.194.304 bytes: 2 MiB para o chip do banco `$C0` e 2 MiB para o do `$E0`) ou `0x2003` (mapeamento do SFM, 512 bytes: 256 para `$D0` e 256 para `$E0`); `chr_kb` = 0 e `prg_kb` informativo. O tamanho tem que ser exato (`ERRO 0x0004` antes de apagar). Sem o cartucho base do BS-X (checksum `8B86`) ou sem o cassete (o destrave do SFM falha): `ERRO 0x0003`; ID das flashes diferente de `C2F3` ou apagar que não fica em `FF`: `ERRO 0x000B`; espera que estoura o limite, byte ou página que não grava, arquivo que acaba antes: `ERRO 0x0007`. Sequências do `Satellaview::writeFlash`, `SFM::write`, `eraseMapping` e `writeMapping` do OSCR, com todo laço de espera limitado. O PC lê o backup antes de apagar (`DUMP_ROM` do SNES com o terceiro campo `0x8004`, `0x8006` ou `0x8007`; `--no-backup` desliga) e confere depois pela mesma leitura. O primeiro ACK vem depois do apagamento e da conferência em branco, então o PC espera até 300 s. **Game Boy (D84):** `sistema` = 6; `chip` = o item do menu do OSCR: 1 DIY MBC3 (WR), 2 DIY MBC5 (WR), 3 HDR MBC30 (WE no pino de áudio), 4 HDR GameBoy Cam 1º jogo (apaga), 5 HDR GameBoy Cam 2º jogo (sem apagar), 6 Orange FM (39SF010 sem MBC, só 32 KB), 7 39SF040 MBC5 (WE no pino de áudio), 8 flash CFI; `prg_kb` = tamanho da ROM em KB (informativo); `chr_kb` = 0; `tamanho` = bytes (múltiplo de 16 KB, 32 KB a 4 MB; o número de bancos sai do tamanho). O `rom_prepare` lê o ID (E_FLASH se 0000 ou FFFF; no CFI, se não responde ao CFI; E_ARGUMENTO se a ROM tem mais bancos que o chip) e apaga o chip (menos no chip 5). O firmware (`src/dumper/GbFlash.cpp`) usa direto `cartOn`, `writeByte`, `readByte`, `sendFlashCommand`, `sendCFICommand`, `identifyCFI` do OSCR. O `GB::writeFlash` e o `GB::writeCFI` inteiros não servem: consultam o banco CRDB, usam seek/rewind e releem o arquivo; só o laço dos bancos é do fork, com limite de tempo por byte. O ID do 29F não é conferido contra uma lista (no OSCR vinha do CRDB); a conferência da gravação é a leitura de volta do PC.

**Game Boy, relógio do MBC3 (F-17, D192):** `DUMP_ROM` do GB com `mapper` = 7 devolve 5 bytes, e `WRITE_SAVE` do GB com `mapper` = 7 e tamanho 5 grava 5 bytes: segundos, minutos, horas, dias (byte baixo) e dias (byte alto: bit 0 = bit 8 dos dias, bit 6 = parado, bit 7 = estouro), na ordem dos registradores 08h a 0Ch. O firmware confere o byte `0x0147` do cabeçalho (`0Fh` ou `10h`); outro tipo responde `ERRO 0x000A` (`E_SEM_SAVE`). Leitura: habilita (`0x0A` em `0x0000`), trava (`0` e `1` em `0x6000`), seleciona cada registrador em `0x4000` e lê em `0xA000` com o CS (`readByteSRAM`). Gravação: para o relógio (bit 6 do dia alto), escreve os quatro primeiros e por último o dia alto com o bit de parada pedido; o firmware recusa (`E_ARGUMENTO`) segundos ou minutos acima de 59, horas acima de 23 e bits fora de 0, 6 e 7 no dia alto. O PC confere lendo de volta (andando, aceita até 2 s a mais). Sem hora no firmware: a hora vem do PC.

**Modo genérico (P0/P1):** o firmware chama direto `eraseFlash*`, `writeFlash*` e `idFlash*` do `menuFlash8` do OSCR, escolhidos pelo tipo (`FlashType` do `Flash.h`: 1 29F032, 2 29F1610, 3 LH28F0XX, 4 29F1601, 5 29LV640, 6 29F800, 7 29GL, 8 E28FXXXJ3A). No OSCR o tipo, o tamanho, o setor e o buffer vinham do banco CRDB do cartão SD; aqui o PC informa. Tipos 29GL, LH28F0XX e E28FXXXJ3A exigem setor e buffer; no 29GL o PC completa a ROM com 0xFF até um múltiplo do setor (o OSCR grava setores inteiros). Esses laços do OSCR **não têm limite de tempo**.

Erros: `0x0004` (chip ou tamanhos inválidos, antes de tocar no cartucho), `0x000B` (ID do chip diferente do esperado: nada foi gravado), `0x0007` (um byte não gravou dentro do limite de tempo: o chip pode ter ficado apagado ou pela metade, regrave), `0x0001` (firmware sem `WRITE_ROM`), `0x0006` (CRC32 do arquivo não confere).

**Mega Drive (D81, D86):** `sistema` = 4; `chip` 1 = automático; `prg_kb` = tamanho da ROM em KB arredondado para cima (informativo); `chr_kb` = 0; `tamanho` = bytes da ROM (par, até 8 MB). O `rom_prepare` sonda o chip (ID com desbloqueio 5555h, depois 555h, depois Intel; tabela em `include/dumper/MdFlashCore.h`: MX29F1610, S29GL064N, M29W320/640, MX29LV320/640, MX29L3211, PA28F400, LH28F320BJE, AM29F800, SST39VF320x/640x; outro ID → `E_FLASH`), confere que a ROM cabe **no chip encontrado** (`E_ARGUMENTO`) e apaga: o chip inteiro no MX29F1610 e no S29GL064N, setores ou blocos por layout nos demais. O firmware (`src/dumper/MdFlash.cpp`) chama `MD::eraseFlash`, `resetFlash`, `write29F1610` e `write29GL` do OSCR nos dois chips do OSCR, que leem o "arquivo" pelo `StreamFile`; os outros usam o núcleo `MdFlashCore.h`. Os laços de espera ganharam limite de tempo: apagar ou gravar que não termina devolve `E_CARTUCHO_IO` em vez de travar. Depois de apagar, o firmware lê de volta a área da ROM e exige `FFFFh` (`blankRange`); sobra de dado devolve `E_CARTUCHO_IO` (nativos: `kNotBlank`). O nome do chip no `DETECT` do sistema 7 traz os quatro bytes do autoselect (`S29GL064N 017E1000`).

No SNES o firmware (`src/dumper/SnesFlash.cpp`) usa direto `Flash::setup8`, `identifyCFIbyIds`, `sendCFICommand`, `writeByte`, `readByte`, `writeByteCompensated`; o laço de apagar e gravar é novo pelo mesmo motivo (o `writeCFI` do OSCR lê o SD e o `busyWait` espera para sempre), e a conferência do `verifyFlash` (que relê o arquivo) é feita pelo PC com `DUMP_ROM` (`prg_kb` = tamanho da ROM). As opções do OSCR com 2 ou 4 chips e a de 8 MB ainda não existem. O firmware usa direto as funções do OSCR original (`NESmaker_ID`, `NESmaker_SectorErase`, `NESmaker_ByteProgram`, `A29040B_*`); o laço de gravação é novo porque o original lê o arquivo do SD e espera para sempre (`do { } while`) por um byte que talvez nunca confira, enquanto aqui toda espera tem limite de tempo. **Conferência depois da gravação (D78):** é do PC e vem ligada por padrão. Depois do `END`, o host faz um `DUMP_ROM` com o mapper do chip (30 ou 0) e os tamanhos gravados, tira o cabeçalho iNES sintético e compara byte a byte com o que enviou. O mapper 30 passou a ter leitura de ROM no firmware (o `readPRG` do OSCR já tratava o caso 30; só faltava liberá-lo em `nesCheckRom`, PRG até 512 KB e só CHR-RAM). O OSCR original só conferia cada byte logo depois de programá-lo; a leitura completa pega também o que mudou depois.

