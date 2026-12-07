# Pendências: o que falta e o que cada id quer dizer

A spec e o plano de 2026-11-14 ("pendências que não precisam de placa", D161) foram executados em seis ondas e fechados na D191 (2026-11-20); a F-20 (outros sistemas) seguiu depois, um sistema por incremento (D201 em diante). Este arquivo guarda o significado dos ids que aparecem em `docs/decisoes.md` e no código, e **só o que ainda falta**. O que cada sistema faz hoje: `docs/referencia/uso.md` seção 3 e `docs/referencia/funcoes-oscr.md`.

## Critério de pronto (vale para todo item novo)

1. `make -C firmware/oscr/pc-tests test`, `cd host && python3 -m pytest -q` e `cd gui && ./gradlew --offline :shared:jvmTest :desktopApp:compileKotlin :cliApp:compileKotlin` verdes; `tools/gui_smoke.sh` abre a janela.
2. `pio run -e SerialASCII` compila e `python3 tools/flash_budget.py check` passa (limites: 98 % do flash desde a D279, 80 % da RAM). Imagem única enquanto couber; variante só se a medição provar que não cabe (decisão do usuário, 2026-11-14, D162).
3. Protocolo documentado em `docs/referencia/protocolo.md` antes de implementar; textos da GUI e da CLI nos 4 idiomas.
4. Entrada nova em `docs/decisoes.md` e `docs/referencia/funcoes-oscr.md` atualizado.
5. Regra do `CLAUDE.md`: chamar as funções do OSCR direto; código próprio só nas costuras de `src/dumper/`; divergência justificada em `decisoes.md`.
6. Texto honesto: "nunca rodou em hardware" em cada entrada até rodar.

## Ids e estado

| Id | O quê | Estado |
|---|---|---|
| F-0a a F-0e | Orçamento de flash, capacidades no `INFO`, troca automática de firmware pela placa, imagens, teste de tamanho | feito (D162) |
| F-1 | `PROGRESSO` com etapa (apagando, gravando, lendo, autoteste) | feito (D165) |
| F-2 | Tipo de ROM do SNES forçado (`--type`) | feito (D164) |
| F-3 | `clock-cal` do Si5351 | feito (D167); calibrar de verdade é da bancada |
| F-10 | SNES: Test RAM, GPRAM, Sufami Turbo | feito (D178) |
| F-11 | SNES: SF Memory e Satellaview (BS-X) | feito (D187, D190) |
| F-12 | SNES: chips raros | nada a ligar (D187) |
| F-13, F-15 | NES: leitura raw; detecção de cartucho ausente | feito (D173) |
| F-14 | NES: EEPROM dos mappers 16 e 159, saves e mappers novos, VRC2/4/6 | feito (D184, D185) |
| F-16 | Mega Drive: BRAM, Realtec, lock-on, bancos, Sharp, Am29F800, gravar por CFI | feito o que não precisa de cartucho (D179 a D183); falta o da seção abaixo |
| F-17 | GB/GBC: acessórios (Pelican, Mega Memory, GameShark, GB Memory, GB Smart), RTC do MBC3 | feito (D186, D188, D189, D192, D193) |
| F-18 | GBA: 369-in-1; repro pelo slot GB | feito (D174, D175) |
| F-19 | N64: flash repro, Gameshark, Xplorer 64 | feito (D176, D177) |
| F-20 | Outros sistemas do OSCR, um por vez, só os que cabem num slot existente com adaptador (D-C) | **feita**: 37 sistemas (D201 a D230, D248 a D251, D256, D257, D263 a D265, D267 a D269, D272 a D274, D276, D278 e D280, o CPS3 por último, no slot Mega Drive); Satellaview e SF Memory ficam no SNES (D271); adaptadores em `docs/planos/adaptadores.md`. Nenhum sistema do OSCR falta; a próxima é a F-21 |
| F-21 | Gerbers dos adaptadores da comunidade no repositório (D262). **Depois que a F-20 terminar** (decisão do usuário, 2026-11-28). Todos os links de `docs/historico/pesquisa-comunidade.md` seção 3, com autor, origem, SHA-256 e licença de cada um (os anexos da discussão #354 não declaram licença: entram com crédito, D262). Cada adaptador segue a filosofia das placas: **v1.0** é o mínimo que funciona com as nossas placas (o PCB original, sem mudança, quando a conferência pino a pino com `tools/gerber_net.py` passar, como no C64 e no MSX) e **v1.1** traz os opcionais; adaptar só onde for preciso (por exemplo, os de 3,3 V no slot SNES de 5 V fixo) | **em andamento** (D285): pasta `adaptadores/`, `fontes.json` e `tools/check_adaptador_fontes.py`; feitos `c64` e `msx` (v1.0); faltam os outros da seção 3 |
| H-0, H-0b | Dispositivo falso na CLI Kotlin; `tools/gui_smoke.sh` | feito (D157, D161) |
| H-1 | `save-convert` | feito (D163); qual operação cada emulador pede não foi conferido |
| H-2, H-3 | Link do NESCartDB; baud de 500.000 no fallback | feito (D166) |
| H-4 | `tools/check_adaptadores.py` (adaptadores de 3,3 V da comunidade) | feito (D172), sem cruzar pino a pino |
| H-5 | Paridade dos guias nos 4 idiomas (`test_guia_sync.py`) | feito (D161) |
| H-6, H-7 | Instalador com as imagens do firmware e o avrdude; `.deb` e AppImage | feito em parte (D169): `.deb` gerado e nunca instalado; dmg e msi só com CI |
| H-8 | GUI: ler ROM de um sistema com cartucho de outro (relato do usuário, 2026-12-01: fita de SNES no slot, leitura de Mega Drive pedida por engano) termina oferecendo salvar um `.md`. O `actDumpRom` (`gui/desktopApp/src/main/kotlin/oscr/Main.kt`) não roda `DETECT` antes do `DUMP_ROM`, e a extensão sai só do sistema escolhido (`system.ext`); o checksum errado aparece no log, mas o diálogo de salvar abre igual. Conferir também a CLI (Kotlin e Python) | feito (D282): `DETECT` antes da leitura; status 1, 3 ou 4 abre confirmação na GUI e vira aviso (`detect_status`) nas CLIs; nunca rodou em hardware |
| H-9 | Mega Drive: aceitar `.bin` além de `.md` na GUI e nas duas CLIs (salvar com `.bin` por escolha do usuário e reconhecer `.bin` de Mega Drive na entrada: `save-convert`, `rom-write`, base de dados; hoje `host/oscr_host/cli/cmd_db.py` `_EXT_SYSTEM` só conhece `.md`, `.gen` e `.smd`). Cuidado: `.bin` já é a extensão do programador de flash e de vários sistemas da F-20, então não dá para deduzir o sistema só pela extensão | **feito** (D283: já funcionava; testes e docs) |
| H-10 | Conferir a função da GUI de identificar o chip de flash (botão `FP_ID` do programador de flash, sistema 7, barramentos `8`, `plcc32`, `16`, `eprom` e `md`; `FlashProg` em `gui/shared/src/commonMain/kotlin/oscr/RomImage.kt`): fluxo, mensagens e resultado contra a CLI, primeiro no `--simulate` e depois com chip real | feito no software (D284): GUI e CLI Kotlin usam a mesma função (`FlashIdReport`), nome do chip traduzido nas duas CLIs; falta rodar com chip real |
| H-11 | Autodetecção acha **Mega Drive** com cartucho de **SNES** (relato do usuário, 2026-12-01, Donkey Kong Country 2): o `DETECT` do SNES à mão deu "Cartucho detectado — Título: DIDDYS KONG QUEST, ROM: 4194304, Save: 2048", e o "Detectar sistema" respondeu "Sistema achado: MD". A ordem (`AUTO_ORDER` em `host/oscr_host/autodetect.py` e o `autoDetect` da GUI) testa `md` antes de `snes` e para no primeiro status 0; o texto do módulo diz que o MD é reconhecido pelo "SEGA" do cabeçalho, mas o `DETECT` do MD no firmware devolve status 0 só com a sonda de barramento da D246 (barramento carregado) e o `getCartInfo`, sem exigir "SEGA" em `$100`. Como os slots dividem o barramento, qualquer cartucho em outro slot parece um MD. **Não dá para exigir o "SEGA"**: cartuchos de MD sem a marca padrão existem, principalmente os piratas (usuário, 2026-12-01), e têm que continuar sendo lidos. Caminho: o `DETECT` do MD sem "SEGA" em `$100` responde status 4 (cabeçalho estranho, como o NGP; o `DUMP_ROM` segue normal), e o autodetect trata status 4 como candidato fraco: continua testando os outros sistemas (SNES pelo checksum, SMS pelo "TMR SEGA" etc.) e só fica com o MD se nenhum outro der status 0, avisando que o cabeçalho não é o padrão | feito (D270); nunca rodou em hardware: conferir com o DKC2 no slot do SNES e com um pirata de MD |
| K-1, K-2, K-4 | `tools/check_all_boards.py`; ligações abertas; resumo das placas no `CLAUDE.md` | feito (D161) |
| K-3 | Corrente do U3 com GBA e N64 | estimativa (D171, `docs/historico/pesquisas-2026-11.md#estimativa-corrente-u3`); medir na bancada |
| K-5 | Área livre sobre o USB-B do Mega: R1.1 (LED) e, na `16_bits` e na `snes`, R2.1 (**+5V**) ficam sobre a carcaça do USB-B (GND); na `megadrive` e na `megadrive_sms`, C4.1 (5V) também. Eram 16 das 22 versões (D238). **Feito na `famicom_nes` v1.0 e v1.1** (R1 movido, D251) **e na `16_bits` v1.0** (R1 e R2 movidos, D253; a v1.2 e a v1.3 continuam com o defeito) e a verificação já está no `tools/check_all_boards.py` (`tools/check_usb_mega.py`: erro nas placas livres, aviso nas de `K5_PENDENTE`). Faltam `16_bits` v1.2 e v1.3, `8_bits`, `famicom`, `megadrive`, `megadrive_sms`, `n64`, `nes`, `snes` | **pendente** (parcial) |
| D-1, D-2 | `continuacao.md` curto; registro da D159 | feito (D159, D161) |
| D-3 | Diff do upstream `oscr-firmware` | feito (D168) |
| D-4 | Pesquisar de novo Little Jammer, Little Jammer Pro, Super A'Can, SF Memory, Pocket Challenge W e PV-1000 nos repositórios | **pendente** (trabalho de rede e leitura longa) |
| D-5, D-6 | P-09 do Mega Drive contra o código; aviso do Si5351 na montagem | feito (D170) |
| P-01 a P-17 | Achados da pesquisa da comunidade | `docs/historico/pesquisa-comunidade.md` |
| MD-1 a MD-15, HW-MD-1 a HW-MD-8 | Mega Drive: flash, mapeadores, 8 MiB e hardware | `docs/planos/melhorias-megadrive.md` |

## O que falta sem placa

- **F-20 concluída (D280, 2026-12-05):** o Capcom CPS3 foi o último (BIOS do cartucho e SIMMs: ler, apagar e gravar; adaptador no slot Mega Drive; custou 4,7 KB: `SerialASCII_Volt` em 236.668 B, 93,2 %, ~12 KB abaixo do limite de 98 %). As listas de planejados (`host/oscr_host/planned.py` e `PlannedSystems.kt`) ficaram vazias. Histórico do orçamento: Leapster feito na D278 (ROM, EEPROM e flash de save; SCL no PG5; custou 4,2 KB). **D279:** limite do `flash_budget` em 98 % (decisão do usuário) e −9,2 KB no `runCore`; a imagem `SerialASCII_Volt` ficou em 231.920 B (91,3 %), ~16,9 KB abaixo do limite, espaço para o CPS3 (o `CPS3.cpp` do upstream não compila: comparação de `Flash::FlashType` com `int`). Super A'can completo (D276, D277: ROM, SRAM, UM6650 e gravação da flash dos repro). Satellaview e SF Memory saíram da lista sem id próprio (D271): no OSCR são submenus do SNES, e aqui todas as funções deles já são acessórios do SNES (F-11). Lista idêntica em `host/oscr_host/planned.py` e `PlannedSystems.kt` (`test_planned.py`). A máscara `systems()` do firmware tem 64 bits desde a D232: o próximo id é 48, e cabem até o 63. **Ordem (decisão do usuário, 2026-11-30): do núcleo menor para o maior, para caber o máximo no flash.** Custo medido de cada núcleo compilado sozinho, sem LTO (`avr-size`, seção text; a costura do dumper soma uns 0,1 a 0,5 KB, e o LTO costuma tirar um pouco): Super A'can 3,5 KB; Leapster 4,1 KB; CPS3 por último (o `CPS3.cpp` do upstream nem compila: compara `Flash::FlashType` com `int` nas linhas 151 e 165 a 167). O Little Jammer Pro (D272) e o TI-99/4A (D273) custaram 2,5 KB cada com a costura, o Casio Loopy (D274) 3,4 KB. **Flash no limite (D274):** a imagem `SerialASCII_Volt` (a mais cheia) está em 239.780 B, 94,4 %; o limite de 95 % do `tools/flash_budget.py` é 241.254 B, então sobram só ~1,4 KB abaixo do limite (os 14 KB livres que o `flash_budget` mostra contam até 100 %). **Enxugado na D275** (decisão do usuário, "enxugar código antes"): a UI de texto muda deixou de ser compilada, −7,4 KB; a imagem `SerialASCII_Volt` ficou em 232.320 B (91,5 %), 8,9 KB abaixo do limite, o que cobre o Super A'can e o Leapster pelas medidas acima.
- **PC Engine, repro de HuCard (flash):** a função `flash` do núcleo (SST39SF0x0, MX29F0x0) espera sem limite de tempo (`flash_wait_status`) e pede botão e arquivo do SD; ligar ao `WRITE_ROM` com uma costura de espera limitada, como as das outras flashes (D267).
- **WonderSwan, gravar o WonderWitch:** o `writeWitchOS` do núcleo (apaga quatro setores da MBM29DL400TC e grava o sistema operacional com a chave XOR do arquivo) espera sem limite de tempo (`fastProgramWitchFlash`, `eraseWitchFlashSector`) e lê o arquivo com `getSize`; ligar ao `WRITE_ROM` com espera limitada (D268).
- **F-16, resto:** dois chips no mesmo cartucho e detectar o limite de 2 MiB pelo padrão de leitura (resto do MD-13).
- **D-4** (acima).
- H-8 feito na D282, H-9 na D283, H-10 na D284 (falta chip real).
- Teste automático do diálogo de troca de firmware da GUI; dmg e msi (precisam de CI com runner macOS e Windows; o GitHub está bloqueado por cobrança).

## Só com hardware, cartucho, medição, pessoa ou CI

- **Bancada da `16_bits` v1.0 (D242 a D245), o que ficou aberto:**
  - `detect -s md` com o slot vazio: corrigido na D246 (sonda de barramento solto), falta rodar com o slot vazio de verdade (`tools/hwtest/hwtest.py nocart --system md`) e com um repro de MD apagado (tem que dar "detectado", 128 KB).
  - Chip do DKC2 regravável de SNES: o `rom-write` responde "chip não reconhecido". Falta a marcação do chip, que o usuário vai ler.
  - Gravar a SRAM no SNES: nunca rodou.
  - Gravar ROM no MD com chips que não o S29GL064N: nunca rodou (o S29GL064N rodou nos dois layouts, `017E1001` e `017E1000`, D245 e D246).
  - Gravar no GBA e no N64: nunca rodou, e a `16_bits` não tem esses slots.
  - O Yu Yu Hakusho lê `FF` (cartucho de funcionamento desconhecido). Fotos do usuário (2026-12-01): placa pirata sem carcaça, contatos só nos 46 pinos do meio, dois chips em blob (COB), sem chip com marcação; continua sem ler. Leituras forçadas (2026-12-01, `ttyUSB1`, firmware 0.2.0): `detect -s snes` deu "no cartridge"; `dump --type lorom --prg 1024` e `--type hirom --prg 1024` vieram com 1 MB inteiro em `FF` (CRC32 `956BAC74` nos dois): o chip nunca põe dado no barramento. Depois de limpar os contatos com álcool isopropílico: igual (`no cartridge`, tudo `FF`). Falta saber se roda num console.


Validação de tudo (roteiro em `docs/referencia/uso.md` seção 7 e `docs/referencia/teste-de-bancada.md`, na ordem de risco da D191); MD-9, MD-14 e MD-15; o comando `peek` (P6, adiado de propósito na D160: sem placa um valor errado pareceria bom); medir os slots, a direção da etiqueta do SMS, a corrente do U3 com o N64 e os furos de fixação no Mega; `firmware-flash` com o Mega real nos três sistemas operacionais; Controller Pak do N64 (a placa não tem o conector do controle); calibração do Si5351 com frequencímetro; bancada do RP2040 (`docs/planos/placa-v1.3-rp2040.md`); revisão nativa de ru e zh; revisão visual dos layouts no KiCad; montar e testar os adaptadores da F-20; encomendas (ordem na D159: validar a `16_bits` v1.0 já encomendada antes de comprar outra).
