# Adaptadores da F-20 para o slot SNES

Um adaptador por sistema, na ordem em que entraram no firmware (D201 a D228). Cada seção diz como o núcleo do OSCR usa o barramento, a tensão, a fonte conferida, a tabela "sinal → pino do slot SNES → porta AVR → pino do conector" e o que falta conferir com o cartucho na mão. **Nenhum adaptador foi desenhado nem montado; nenhum núcleo rodou em hardware.**

Regras que valem para todos:
- Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). O VCC do slot SNES é **5 V fixo em todas as placas**: os sistemas de 3,3 V (Neo Geo Pocket, Supervision, Pokémon Mini, V.Smile e WonderSwan) precisam de regulador próprio no adaptador, alimentado pelo 5 V do slot (27 e 58).
- Cada tabela é conferida por `tools/check_adaptador_<sistema>.py` contra o quadro de pinagem no cabeçalho do núcleo, o pinmap e as portas que o código usa; o verificador lê só a sua seção (a âncora `adaptador-<chave>` antes de cada uma). Atari 5200 e 7800 usam `check_adaptador_atari.py`; Atari 8 bits e Lynx, `check_adaptador_atari8_lynx.py`.

- [Adaptador do ColecoVision para o slot SNES (F-20, D204)](#adaptador-coleco)
- [Adaptador do Neo Geo Pocket para o slot SNES (F-20, D203)](#adaptador-ngp)
- [Adaptador do Vectrex para o slot SNES (F-20, D205)](#adaptador-vectrex)
- [Adaptador do Atari 2600 para o slot SNES (F-20, D206)](#adaptador-a2600)
- [Adaptador do Atari 5200 para o slot SNES (F-20, D209)](#adaptador-a5200)
- [Adaptador do Atari 7800 para o slot SNES (F-20, D209)](#adaptador-a7800)
- [Adaptador do Atari 8 bits (400/800/XL/XE) para o slot SNES (F-20, D210)](#adaptador-a8bit)
- [Adaptador do Atari Lynx para o slot SNES (F-20, D210)](#adaptador-lynx)
- [Adaptador do Atari Jaguar para o slot SNES (F-20, D211; SER no PJ0, D281)](#adaptador-jaguar)
- [Adaptador do Emerson Arcadia 2001 para o slot SNES (F-20, D215)](#adaptador-arcadia)
- [Adaptador do RCA Studio II para o slot SNES (F-20, D216)](#adaptador-rca2)
- [Adaptador do Tomy Pyuuta para o slot SNES (F-20, D217)](#adaptador-pyuuta)
- [Adaptador do Watara Supervision para o slot SNES (F-20, D218)](#adaptador-supervision)
- [Adaptador do Casio PV-1000 para o slot SNES (F-20, D219)](#adaptador-pv1000)
- [Adaptador do Bally Astrocade para o slot SNES (F-20, D223)](#adaptador-astrocade)
- [Adaptador do Fairchild Channel F para o slot SNES (F-20, D224)](#adaptador-channelf)
- [Adaptador do Magnavox Odyssey 2 / Philips Videopac para o slot SNES (F-20, D226)](#adaptador-odyssey2)
- [Adaptador do Pokémon Mini para o slot SNES (F-20, D227)](#adaptador-pokemini)
- [Adaptador do V.Smile para o slot SNES (F-20, D228)](#adaptador-vsmile)
- [Adaptador do MSX para o slot SNES (F-20, D230)](#adaptador-msx)
- [Adaptador do TRS-80 Color Computer para o slot SNES (F-20, D248)](#adaptador-trs80)
- [Adaptador do Commodore VIC-20 para o slot SNES (F-20, D256)](#adaptador-vic20)
- [Adaptador do Commodore 64 para o slot SNES (F-20, D257)](#adaptador-c64)
- [Adaptador do Bandai Little Jammer para o slot SNES (F-20, D263)](#adaptador-jammer)
- [Adaptador do Nintendo Virtual Boy para o slot SNES (F-20, D264)](#adaptador-vb)
- [Adaptador do Mattel Intellivision para o slot SNES (F-20, D265)](#adaptador-intv)
- [Adaptador do PC Engine / TurboGrafx-16 para o slot SNES (F-20, D267)](#adaptador-pce)
- [Adaptador do Bandai WonderSwan para o slot SNES (F-20, D268)](#adaptador-ws)
- [Adaptador do Benesse Pocket Challenge W para o slot SNES (F-20, D269)](#adaptador-pcw)
- [Adaptador do Capcom CPS3 para o slot Mega Drive (F-20, D280)](#adaptador-cps3)
- [Adaptadores do Game Gear para os slots Mega Drive e Master System (D302)](#adaptador-gg)
- [Adaptador do Mark III e do SG-1000 para o slot Mega Drive (D302)](#adaptador-sms)

<a id="adaptador-coleco"></a>

## Adaptador do ColecoVision para o slot SNES (F-20, D204)

**PCB no repositório:** [`adaptadores/coleco/v1.0/`](../../adaptadores/coleco/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Colecovision.cpp` do OSCR (D201) usa o barramento do slot SNES: A0 a A7 em PF, A8 a A14 em PK0 a PK6, D0 a D7 em PC e os quatro seletores de chip em PH3 a PH6 (`/8000` no `/Cart`, `/A000` no `/IRQ`, `/C000` no `/WR`, `/E000` no `/RD`; comentário do próprio núcleo: "CHIP SELECT PINS ... SNES /CS, /IRQ, /WR, /RD"). O adaptador só liga o conector do cartucho ao slot.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 30P 2.54mm pitch connector" no início de `firmware/oscr/src/cores/Colecovision.cpp` (ímpares no lado de trás, pares na frente; os pinos 13 e 29 são GND). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_coleco.py` confere as três coisas (quadro do núcleo, `pinmap` e portas que o núcleo escreve). Não vi nenhum desenho de adaptador do OSCR para o ColecoVision: a tabela vem só do núcleo e do `pinmap`.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (30P) |
|---|---|---|---|
| A0 | 17 | PF0 | 7 |
| A1 | 16 | PF1 | 9 |
| A2 | 15 | PF2 | 11 |
| A3 | 14 | PF3 | 15 |
| A4 | 13 | PF4 | 17 |
| A5 | 12 | PF5 | 21 |
| A6 | 11 | PF6 | 23 |
| A7 | 10 | PF7 | 25 |
| A8 | 9 | PK0 | 28 |
| A9 | 8 | PK1 | 26 |
| A10 | 7 | PK2 | 16 |
| A11 | 6 | PK3 | 14 |
| A12 | 37 | PK4 | 24 |
| A13 | 38 | PK5 | 19 |
| A14 | 39 | PK6 | 20 |
| D0 | 19 | PC0 | 5 |
| D1 | 20 | PC1 | 3 |
| D2 | 21 | PC2 | 1 |
| D3 | 22 | PC3 | 4 |
| D4 | 50 | PC4 | 6 |
| D5 | 51 | PC5 | 8 |
| D6 | 52 | PC6 | 10 |
| D7 | 53 | PC7 | 12 |
| /8000 | 49 | PH3 | 18 |
| /A000 | 18 | PH4 | 22 |
| /C000 | 54 | PH5 | 2 |
| /E000 | 23 | PH6 | 27 |
| GND | 5 e 36 | - | 13 e 29 |
| VCC | 27 e 58 | - | 30 |

Pinos do slot sem uso: os demais. **Tensão: o ColecoVision é 5 V**, o VCC do slot SNES é 5 V fixo; não há o problema do adaptador do NGP (D203). Falta o desenho do PCB: conector de 30 posições, passo de 2,54 mm, 2 fileiras (conferir a peça e o chaveamento), e a espessura de 1,2 mm no slot SNES (nota do OSCR para o adaptador do NGP; confirmar para este).

<a id="adaptador-ngp"></a>

## Adaptador do Neo Geo Pocket para o slot SNES (F-20, D203)

**PCB no repositório:** [`adaptadores/ngp/v1.0/`](../../adaptadores/ngp/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `NeoGeoPocket.cpp` do OSCR (D202) usa os mesmos pinos do slot SNES: A0 a A15 em PF e PK, A16 a A20 em PL0 a PL4 (BA0 a BA4 do slot), D0 a D7 em PC, `/CE0` em PH3 (`/Cart`), `/CE1` em PH0 (`/RESET`), `/OE` em PH6 (`/RD`), `/WE` em PH5 (`/WR`) e `PWR` em PH4 (`/IRQ`, entrada com pull-up). **O adaptador é só um cartão que liga o conector do cartucho do NGP a esses pinos do slot.**

### Fonte da tabela (conferida)

Esquemático do adaptador do OSCR: `pcb/adapters/ngp_adapter_schematic.png` e `ngp_adapter.zip` (Gerber), repositório `sanni/cartreader`, commit `bd3eaa106b6e4cbdffbfa89a3fb5fedf3e028b17` (hardware CC BY 4.0). Os números foram lidos na imagem ampliada e cruzados com `boards/16_and_8_bits/docs/pinmap.md` (SNES) e com os comentários e a configuração de portas do núcleo; `python3 tools/check_adaptador_ngp.py` refaz essa conferência. O conector do NGP tem **36 posições** (numeração do esquemático do OSCR); a geometria dele (36 furos de 0,65 mm, duas fileiras defasadas, passo de 1,27 mm por fileira e 2 mm entre fileiras) está no arquivo de furação do Gerber do OSCR. Nenhum número de pino foi tirado de memória.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector NGP |
|---|---|---|---|
| A0 | 17 | PF0 | 2 |
| A1 | 16 | PF1 | 10 |
| A2 | 15 | PF2 | 11 |
| A3 | 14 | PF3 | 12 |
| A4 | 13 | PF4 | 13 |
| A5 | 12 | PF5 | 14 |
| A6 | 11 | PF6 | 15 |
| A7 | 10 | PF7 | 16 |
| A8 | 9 | PK0 | 20 |
| A9 | 8 | PK1 | 21 |
| A10 | 7 | PK2 | 32 |
| A11 | 6 | PK3 | 22 |
| A12 | 37 | PK4 | 23 |
| A13 | 38 | PK5 | 24 |
| A14 | 39 | PK6 | 25 |
| A15 | 40 | PK7 | 26 |
| A16 | 41 | PL0 | 27 |
| A17 | 42 | PL1 | 35 |
| A18 | 43 | PL2 | 17 |
| A19 | 44 | PL3 | 33 |
| A20 | 45 | PL4 | 34 |
| D0 | 19 | PC0 | 6 |
| D1 | 20 | PC1 | 7 |
| D2 | 21 | PC2 | 8 |
| D3 | 22 | PC3 | 9 |
| D4 | 50 | PC4 | 28 |
| D5 | 51 | PC5 | 29 |
| D6 | 52 | PC6 | 30 |
| D7 | 53 | PC7 | 31 |
| /CE0 | 49 | PH3 | 4 |
| /CE1 | 26 | PH0 | 3 |
| /OE | 23 | PH6 | 5 |
| /WE | 54 | PH5 | 19 |
| PWR | 18 | PH4 | 1 |
| GND | 5 e 36 | - | 36 |
| VCC | 27 e 58 | - | 18 |

Pinos do slot sem uso: 24, 25 (CIC), 46 a 48 (BA5 a BA7), 55 a 57 (CIC e CPU clock). Nota do OSCR: a placa do adaptador precisa ter **1,2 mm** de espessura, ou não entra no slot SNES.

### Problema: o VCC do slot SNES é 5 V em todas as placas daqui

O esquemático do OSCR liga o VCC do NGP (pino 18) aos pinos 27 e 58 do slot, porque a placa do OSCR (VSelect) põe 3,3 V ali. **Nenhuma placa deste repositório tem seletor no slot SNES**: o `pinmap` diz "VCC 5V (fixo)" e o `seletor-tensao.md` lista o seletor só nos slots NES, Famicom, Mega Drive e SMS (o SNES fica em 5 V por causa do SA-1). Usar o adaptador do OSCR sem mudança poria **5 V no VCC das flashes do NGP (3,3 V)**. Os sinais do Mega são de 5 V em qualquer caso (D140), como no OSCR com o VSelect; isso fica igual.

Opções (precisa de decisão do usuário):

1. **Adaptador novo com regulador de 3,3 V na própria placa** (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores) alimentado pelos pinos 27 e 58 (5 V) e ligado só ao pino 18 do NGP. É o único que funciona em todas as placas com slot SNES (`snes`, `16_bits`, `16_and_8_bits`, `completa`). Exige desenho de PCB novo (conector de 36 posições, bordas de 1,2 mm no slot).
2. **Gerber do OSCR como está** (1,2 mm), só em placa que dê 3,3 V no slot SNES: nenhuma hoje. Não serve sem alterar uma placa.
3. **Gerber do OSCR com o VCC cortado e ligado a um 3,3 V externo** (modificação à mão). Serve para o primeiro teste; não é produto.

### O que falta

- (feito, D301) Opção 1: [`adaptadores/ngp/v1.1/`](../../adaptadores/ngp/v1.1/README.md), com MCP1700 e grampo de 220 Ω; layout aprovado pelo usuário em 2026-12-18.
- Escolher o conector do cartucho do NGP (o OSCR usa um soquete de borda cortado; a geometria está no furo do Gerber deles, a peça comercial não foi identificada).
- Medir em bancada: continuidade de cada linha, 3,3 V no pino 18, e só então um cartucho.

<a id="adaptador-vectrex"></a>

## Adaptador do Vectrex para o slot SNES (F-20, D205)

**PCB no repositório:** [`adaptadores/vectrex/v1.0/`](../../adaptadores/vectrex/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** o PCB de sakman55 liga o `/OE` (pino 12 do conector) ao **pino 57 do slot** (CLK1 do Si5351), não ao GND: o achado abaixo se confirma. O resto bate com a tabela (27 de 27 linhas; +5V nos 1, 2 e 4; GND nos 25, 27 e 28).

**Resolvido no firmware (D289, decisão do usuário):** a costura deixa o CLK1 do Si5351 desligado e parado em nível baixo (registro 24, `set_clock_disable`) enquanto o núcleo roda, e a leitura recusa (`E_CARTUCHO_IO`) quando o Si5351 não responde. O v1.0 serve sem mudança. Se a bancada reprovar, o plano B é o corte da trilha do dedo 57 e um fio do pino 12 ao GND (`docs/planos/adaptadores-v1.1.md`).

O núcleo `Vectrex.cpp` do OSCR usa o barramento do slot SNES: A0 a A7 em PF, A8 a A15 em PK, D0 a D7 em PC, `/CART` em PH3 (`/Cart`, pino 49), `PB6` em PH5 (`/WR`, pino 54, a troca de banco dos cartuchos de 64 KB) e `R/W` em PH6 (`/RD`, pino 23). O adaptador liga o conector de 36 pinos do cartucho a esses pinos.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 36P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Vectrex.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_vectrex.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. Não vi desenho de adaptador do OSCR para o Vectrex: a tabela vem do núcleo e do `pinmap`.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (36P) |
|---|---|---|---|
| A0 | 17 | PF0 | 17 |
| A1 | 16 | PF1 | 15 |
| A2 | 15 | PF2 | 13 |
| A3 | 14 | PF3 | 11 |
| A4 | 13 | PF4 | 9 |
| A5 | 12 | PF5 | 7 |
| A6 | 11 | PF6 | 5 |
| A7 | 10 | PF7 | 3 |
| A8 | 9 | PK0 | 6 |
| A9 | 8 | PK1 | 8 |
| A10 | 7 | PK2 | 14 |
| A11 | 6 | PK3 | 10 |
| A12 | 37 | PK4 | 29 |
| A13 | 38 | PK5 | 31 |
| A14 | 39 | PK6 | 33 |
| A15 | 40 | PK7 | 16 |
| D0 | 19 | PC0 | 19 |
| D1 | 20 | PC1 | 21 |
| D2 | 21 | PC2 | 23 |
| D3 | 22 | PC3 | 26 |
| D4 | 50 | PC4 | 24 |
| D5 | 51 | PC5 | 22 |
| D6 | 52 | PC6 | 20 |
| D7 | 53 | PC7 | 18 |
| /CART | 49 | PH3 | 32 |
| PB6 | 54 | PH5 | 35 |
| R/W | 23 | PH6 | 30 |

Pinos fixos do conector: +5V nos 2 e 4 (slot 27 e 58, 5 V fixo, sem problema de tensão), GND nos 25, 27 e 28 (slot 5 e 36). Sem ligação ao Mega (o núcleo não os usa): `/HALT` (1), `/NMI` (34), `/IRQ` (36).

### Achado: `/OE` (pino 12 do conector) não chega ao slot SNES daqui

O comentário do núcleo diz "`/OE` (PH1) = SNES CPUCLK" (pino 57 do slot). Neste repositório o pino 57 do slot SNES é o `CPU_Clock_57`, ligado ao **Si5351 CLK1**; o PH1 só está nos slots Mega Drive (B19 `VCLK`) e GBA (`CLK_2`). Então o Mega não consegue dirigir o `/OE` do Vectrex pelo slot SNES. **O núcleo mantém o `/OE` em nível baixo o tempo todo** (`cartOn`: "Set /OE LOW", e nenhuma leitura o muda), então a proposta da D205 era **ligar o pino 12 do conector ao GND no próprio adaptador**. O PCB da comunidade o liga ao pino 57, e a D289 resolve no firmware: o pino 57 fica em nível baixo, o que é elétricamente o mesmo. Isto é uma dedução do código, não está confirmado em cartucho; conferir em bancada (0 V no dedo 57 durante a leitura e um jogo de 4 KB com o CRC32 da base).

Falta o desenho do PCB (conector de 36 posições, 2 fileiras, 2,54 mm, chaveamento e espessura no slot SNES a confirmar).

<a id="adaptador-a2600"></a>

## Adaptador do Atari 2600 para o slot SNES (F-20, D206)

**PCB no repositório:** [`adaptadores/a2600/v1.0/`](../../adaptadores/a2600/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Atari2600.cpp` do OSCR usa só o barramento de endereços e dados do slot SNES: A0 a A7 em PF, A8 a A12 em PK0 a PK4 e D0 a D7 em PC. **Não há sinal de controle**: o cartucho de 2600 não tem `/CE` nem `/OE` (a ROM é selecionada pelo A12), e o núcleo deixa PH0 a PH6 em nível alto sem ligá-los a nada ("Set Control Pins to Output [UNUSED]"). O adaptador liga o conector de 24 pinos do cartucho a esses pinos.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 24P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Atari2600.cpp` (fileira de cima 24 a 13 no lado da etiqueta, de baixo 1 a 12). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_a2600.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. Não vi desenho de adaptador do OSCR para o 2600: a tabela vem do núcleo e do `pinmap`.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (24P) |
|---|---|---|---|
| A0 | 17 | PF0 | 8 |
| A1 | 16 | PF1 | 7 |
| A2 | 15 | PF2 | 6 |
| A3 | 14 | PF3 | 5 |
| A4 | 13 | PF4 | 4 |
| A5 | 12 | PF5 | 3 |
| A6 | 11 | PF6 | 2 |
| A7 | 10 | PF7 | 1 |
| A8 | 9 | PK0 | 22 |
| A9 | 8 | PK1 | 21 |
| A10 | 7 | PK2 | 19 |
| A11 | 6 | PK3 | 20 |
| A12 | 37 | PK4 | 18 |
| D0 | 19 | PC0 | 9 |
| D1 | 20 | PC1 | 10 |
| D2 | 21 | PC2 | 11 |
| D3 | 22 | PC3 | 13 |
| D4 | 50 | PC4 | 14 |
| D5 | 51 | PC5 | 15 |
| D6 | 52 | PC6 | 16 |
| D7 | 53 | PC7 | 17 |

Pinos fixos do conector: +5V no 23 (slot 27 e 58, 5 V fixo; **sem problema de tensão**) e GND nos 12 e 24 (slot 5 e 36). Nenhum outro pino do conector é usado.

Falta o desenho do PCB (conector de 24 posições, 2 fileiras, 2,54 mm, chaveamento e espessura no slot SNES a confirmar). Cartuchos com mapper de RAM ou com `writeData` (3E, E7, FA, FE, X07 e outros) escrevem no cartucho pelo barramento de dados: o 2600 não tem pino de escrita, o OSCR usa o endereço para isso, então o adaptador não precisa de `/WE`.

<a id="adaptador-a5200"></a>

## Adaptador do Atari 5200 para o slot SNES (F-20, D209)

**PCB no repositório:** [`adaptadores/a5200/v1.0/`](../../adaptadores/a5200/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Atari5200.cpp` do OSCR usa o barramento do slot SNES: A0 a A7 em PF, A8 a A13 em PK0 a PK5 e D0 a D7 em PC, mais dois selects: `/4000` (PH5, ROM em $4000-$7FFF) e `/8000` (PH6, ROM em $8000-$BFFF). Os dois ficam em PH5 e PH6, que no slot SNES são os pinos 54 e 23. O núcleo deixa PH0, PH1, PH3 e PH4 em nível alto sem ligá-los a nada.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 36P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Atari5200.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_atari.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. Não vi desenho de adaptador do OSCR para o 5200: a tabela vem do núcleo e do `pinmap`.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector |
|---|---|---|---|
| A0 | 17 | PF0 | 19 |
| A1 | 16 | PF1 | 20 |
| A2 | 15 | PF2 | 17 |
| A3 | 14 | PF3 | 21 |
| A4 | 13 | PF4 | 22 |
| A5 | 12 | PF5 | 16 |
| A6 | 11 | PF6 | 15 |
| A7 | 10 | PF7 | 27 |
| A8 | 9 | PK0 | 29 |
| A9 | 8 | PK1 | 31 |
| A10 | 7 | PK2 | 33 |
| A11 | 6 | PK3 | 35 |
| A12 | 37 | PK4 | 34 |
| A13 | 38 | PK5 | 32 |
| D0 | 19 | PC0 | 1 |
| D1 | 20 | PC1 | 2 |
| D2 | 21 | PC2 | 3 |
| D3 | 22 | PC3 | 4 |
| D4 | 50 | PC4 | 5 |
| D5 | 51 | PC5 | 6 |
| D6 | 52 | PC6 | 7 |
| D7 | 53 | PC7 | 8 |
| /4000 | 54 | PH5 | 10 |
| /8000 | 23 | PH6 | 9 |

Pinos fixos do conector: +5V no 26 (slot 27 e 58, 5 V fixo; **sem problema de tensão**) e GND nos 12, 13, 14, 23, 24 e 25 (slot 5 e 36). `INTERLOCK` (18 e 36) e `AUD` (30) ficam sem ligação no adaptador: o `INTERLOCK` é só a ponte que o próprio cartucho faz entre os pinos 18 e 36, e o OSCR não lê áudio. Os pinos 11 e 28 não são ligados (N/C).

Falta o desenho do PCB (conector de 36 posições, 2 fileiras, 2,54 mm, chaveamento e espessura no slot SNES a confirmar). O cartucho do 5200 tem de 4 a 40 KB: o campo `prg` do protocolo informa o tamanho nos mappers que pedem (padrão: 4, 8, 16 ou 32 KB); o mapper do Bounty Bob (2) troca de banco lendo endereços e o do dois chips (1) não precisa de tamanho.

<a id="adaptador-a7800"></a>

## Adaptador do Atari 7800 para o slot SNES (F-20, D209)

**PCB no repositório:** [`adaptadores/a7800/v1.0/`](../../adaptadores/a7800/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** o `Atari.7800.Adapter.v0.2` bate com a tabela (27 de 27 linhas, com o `HALT` no pino 26 do slot). O conector tem 18 posições por fileira: os 2 pinos de cada ponta do cartucho ficam depois de uma posição vazia, como o núcleo manda ("USE 36P CONNECTOR"). O `7800.zip` (versão anterior) não liga o `HALT`: serve para os cartuchos que não o usam.

O núcleo `Atari7800.cpp` do OSCR usa o barramento do slot SNES: A0 a A7 em PF, A8 a A15 em PK0 a PK7 e D0 a D7 em PC, mais `R/W` (PH6), `HALT` (PH0) e o relógio `CLK`. Com `clockgen = true` (o caso desta placa) o relógio de 2 MHz vem da saída CLK1 do Si5351, que no slot SNES é o pino 57 ("CPU clock"); sem o Si5351 o núcleo usa PH1 como saída, mas PH1 não chega ao slot, então **o 7800 exige o módulo Si5351 instalado**. `HALT` e `R/W` ficam em PH0 e PH6, pinos 26 e 23 do slot. A escrita de bancos (`writeData` e `bankSwitch`) usa o `R/W` e o `CLK`: o PAL16 do cartucho SuperGame trava o endereço com 8 pulsos de `CLK`.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 32P 2.54mm pitch (USE 36P CONNECTOR)" no começo de `firmware/oscr/src/cores/Atari7800.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_atari.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. Não vi desenho de adaptador do OSCR para o 7800: a tabela vem do núcleo e do `pinmap`.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector |
|---|---|---|---|
| A0 | 17 | PF0 | 26 |
| A1 | 16 | PF1 | 25 |
| A2 | 15 | PF2 | 24 |
| A3 | 14 | PF3 | 23 |
| A4 | 13 | PF4 | 22 |
| A5 | 12 | PF5 | 21 |
| A6 | 11 | PF6 | 20 |
| A7 | 10 | PF7 | 19 |
| A8 | 9 | PK0 | 12 |
| A9 | 8 | PK1 | 11 |
| A10 | 7 | PK2 | 9 |
| A11 | 6 | PK3 | 10 |
| A12 | 37 | PK4 | 8 |
| A13 | 38 | PK5 | 15 |
| A14 | 39 | PK6 | 16 |
| A15 | 40 | PK7 | 17 |
| D0 | 19 | PC0 | 27 |
| D1 | 20 | PC1 | 28 |
| D2 | 21 | PC2 | 29 |
| D3 | 22 | PC3 | 3 |
| D4 | 50 | PC4 | 4 |
| D5 | 51 | PC5 | 5 |
| D6 | 52 | PC6 | 6 |
| D7 | 53 | PC7 | 7 |
| R/W | 23 | PH6 | 1 |
| HALT | 26 | PH0 | 2 |
| CLK | 57 | - | 32 |

Pinos fixos do conector: +5V no 13 (slot 27 e 58, 5 V fixo; **sem problema de tensão**) e GND nos 14 e 30 (slot 5 e 36). `IRQ` (31) e `AUD` (18) ficam sem ligação.

Falta o desenho do PCB (conector de 32 posições em 2 fileiras de 16, 2,54 mm, o quadro do núcleo manda usar um de 36; chaveamento e espessura no slot SNES a confirmar).

<a id="adaptador-a8bit"></a>

## Adaptador do Atari 8 bits (400/800/XL/XE) para o slot SNES (F-20, D210)

**PCB no repositório:** [`adaptadores/a8bit/v1.0/`](../../adaptadores/a8bit/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** bate com a tabela (26 de 26 linhas). O PCB de sakman55 liga o `RD4` (`A`) ao pino 26 do slot (PH0) e o `RD5` (14) ao pino 18 (PH4), como o comentário do núcleo; o núcleo os deixa como entrada e não os lê, então não atrapalha.

O núcleo `Atari8.cpp` do OSCR usa o barramento do slot SNES: A0 a A7 em PF, A8 a A12 em PK0 a PK4 e D0 a D7 em PC, mais os selects `/S4` (PH6, ROM em $8000-$9FFF), `/S5` (PH3, ROM em $A000-$BFFF), `R/W` (PH5) e `/CCTL` (PL0, o bloco de controle $D500 que troca de banco). Conector do cartucho de 30 pinos (15 por lado, pinos `A` a `S` no lado da etiqueta e 1 a 15 no lado de baixo).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Left Slot Cartridge Pinout, 30P 2.54mm pitch" no começo de `firmware/oscr/src/cores/Atari8.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_atari8_lynx.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. Não vi desenho de adaptador do OSCR: a tabela vem do núcleo e do `pinmap`. Nos cartuchos do slot direito (8 KB) o `/S4` deles vem no pino 12, que no conector esquerdo é o `/S5`: o núcleo já trata isso (`atari8right`, lê com o `/S5`), então o mesmo adaptador serve.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector |
|---|---|---|---|
| A0 | 17 | PF0 | 5 |
| A1 | 16 | PF1 | 4 |
| A2 | 15 | PF2 | 3 |
| A3 | 14 | PF3 | 2 |
| A4 | 13 | PF4 | C |
| A5 | 12 | PF5 | D |
| A6 | 11 | PF6 | E |
| A7 | 10 | PF7 | F |
| A8 | 9 | PK0 | H |
| A9 | 8 | PK1 | J |
| A10 | 7 | PK2 | P |
| A11 | 6 | PK3 | N |
| A12 | 37 | PK4 | K |
| D0 | 19 | PC0 | 10 |
| D1 | 20 | PC1 | 9 |
| D2 | 21 | PC2 | 8 |
| D3 | 22 | PC3 | L |
| D4 | 50 | PC4 | 6 |
| D5 | 51 | PC5 | 7 |
| D6 | 52 | PC6 | 11 |
| D7 | 53 | PC7 | M |
| /S4 | 23 | PH6 | 1 |
| /S5 | 49 | PH3 | 12 |
| R/W | 54 | PH5 | R |
| /CCTL | 41 | PL0 | 15 |
| PHI2 | 57 | - | S |

Pinos fixos do conector: +5V no `13` (slot 27 e 58, 5 V fixo; **sem problema de tensão**) e GND no `B` (slot 5 e 36). `RD4` (`A`) e `RD5` (`14`) são entradas que o núcleo configura mas **não lê**: ficam sem ligação no adaptador. Nada mais é usado. O `PHI2` (pino `S`) está na tabela como `-` (Si5351, pino 57).

### PHI2 (D213)

O `PHI2` (pino `S`, o relógio do 6502, 1,79 MHz) vai ao **pino 57 do slot SNES**, que é o CLK1 do Si5351 (o mesmo que o 7800 usa). O núcleo pulsa PH1 na troca de banco (`bankSwitch`), mas PH1 não chega ao slot; no lugar disso a costura do firmware programa o CLK1 em 1,7897725 MHz (relógio NTSC) enquanto lê um cartucho que troca de banco (XE de 32, 64 e 128 KB no slot esquerdo) e o desliga depois. Com o relógio correndo solto o pulso do núcleo é irrelevante: a escrita em `$D5xx` fica de pé por mais de um período (cerca de 1 us contra 0,56 us). **Exige o módulo Si5351 instalado** para 32, 64 e 128 KB (sem ele o firmware recusa a leitura com `E_CARTUCHO_IO`). No de 16 KB o firmware liga o relógio se o Si5351 existir (o Necromancer troca de banco; os de 16 KB comuns não precisam e a leitura não exige o módulo). Cartuchos de 8 KB e o Bounty Bob (40 KB, troca por leitura de endereço) não dependem do `PHI2`. Não conferido em hardware: se o cartucho trocar de banco só em borda de subida isolada, o relógio solto pode precisar de ajuste.

Falta o desenho do PCB (conector de 30 posições, 2,54 mm; o do slot direito usa o mesmo adaptador com os pinos em outra ordem, chaveamento e espessura no slot SNES a confirmar).

<a id="adaptador-lynx"></a>

## Adaptador do Atari Lynx para o slot SNES (F-20, D210)

**PCB no repositório:** [`adaptadores/lynx/v1.0/`](../../adaptadores/lynx/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `AtariLynx.cpp` do OSCR usa o barramento do slot SNES: A0 a A7 em PF, os bits seguintes do endereço em PK e PL, D0 a D7 em PC, `/OE` (PH6, pino 9 do Arduino) e `/WE` (PH5, pino 8 do Arduino; só a gravação de flash escreve). O `/CE` do cartucho fica no GND (o núcleo diz: "CE is tied low, not accessible"). O cartucho do Lynx não é lido pelo slot de 2,54 mm: o adaptador do OSCR ("SNES-Lynx adapter") liga o conector de cartucho do Lynx (34 posições, quadro no núcleo) ao slot SNES.

### Fonte (conferida) e os bits do bloco pelo PCB (D288)

Pinagem do cartucho: o quadro no começo de `firmware/oscr/src/cores/AtariLynx.cpp` (34 pinos). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_atari8_lynx.py` confere o quadro, o `pinmap` e as portas que o núcleo escreve. O desenho é o de partlyhuman (`adaptadores/lynx/v1.0/`, CC BY 4.0), conferido contra os gerbers com `tools/adaptador_conferencia.py` (D288).

**Só entram na tabela os sinais cuja ligação o núcleo confirma.** `setAddr` faz `PORTF = addr`, `PORTK = addr >> 8` e `PORTL = (addr >> 16) & 0xF`, e o comentário do núcleo diz "A11 doesn't exist" e "AUDIN connected to L3". Os bits 11 a 18 do endereço do núcleo são o **número do bloco** (256 blocos), e o quadro do cartucho nomeia as linhas de bloco `A12` a `A19`: **qual linha do cartucho recebe qual bit** (PK3 a PK7 e PL0 a PL3) e se `A19` (pino 22) e `AUDIN` (pino 32) vão ambos a PL3 não está no código, e eu não inventei: ficaram em aberto até a conferência do PCB de partlyhuman (D288), que liga os bits em ordem, A12 ao PK3 até A19 ao PL2, e `AUDIN` ao PL3, como diz o comentário do núcleo.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector |
|---|---|---|---|
| A0 | 17 | PF0 | 17 |
| A1 | 16 | PF1 | 11 |
| A2 | 15 | PF2 | 12 |
| A3 | 14 | PF3 | 13 |
| A4 | 13 | PF4 | 15 |
| A5 | 12 | PF5 | 16 |
| A6 | 11 | PF6 | 14 |
| A7 | 10 | PF7 | 18 |
| A8 | 9 | PK0 | 28 |
| A9 | 8 | PK1 | 29 |
| A10 | 7 | PK2 | 30 |
| A12 | 6 | PK3 | 26 |
| A13 | 37 | PK4 | 25 |
| A14 | 38 | PK5 | 24 |
| A15 | 39 | PK6 | 23 |
| A16 | 40 | PK7 | 19 |
| A17 | 41 | PL0 | 20 |
| A18 | 42 | PL1 | 21 |
| A19 | 43 | PL2 | 22 |
| D0 | 19 | PC0 | 7 |
| D1 | 20 | PC1 | 5 |
| D2 | 21 | PC2 | 3 |
| D3 | 22 | PC3 | 2 |
| D4 | 50 | PC4 | 4 |
| D5 | 51 | PC5 | 6 |
| D6 | 52 | PC6 | 8 |
| D7 | 53 | PC7 | 9 |
| /OE | 23 | PH6 | 10 |
| /WE | 54 | PH5 | 27 |
| AUDIN | 44 | PL3 | 32 |

Pinos fixos: GND no 1 (slot 5 e 36); `VCC` nos 31 e 33 (slot 27 e 58, 5 V fixo; **sem problema de tensão**). O `SWVCC` (34) **fica sem ligação no PCB de partlyhuman** (D288); o que ele pede não está no código do núcleo, e a bancada dirá se algum cartucho precisa dele no VCC.

<a id="adaptador-jaguar"></a>

## Adaptador do Atari Jaguar para o slot SNES (F-20, D211; SER no PJ0, D281)

**PCB no repositório:** [`adaptadores/jaguar/v1.0/`](../../adaptadores/jaguar/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** o PCB de Cephiros (três 74HC595 em SOIC-16, as duas ROMs e a EEPROM no conector do cartucho) bate com a tabela em 14 dos 15 sinais. **O `SER` (pino 14 do primeiro 74HC595) vai ao pino 31 do slot SNES**, que não tem ligação nas placas daqui (nem no HW5; `pinmap.md`), e a dois pads THT de 1,5 mm (fio para o PE3); **o pino 4 do slot fica sem ligação**. Com o v1.0: um fio de um desses pads ao dedo 4. A v1.1 leva o `SER` ao dedo 4 no cobre (D281).

O núcleo `AtariJaguar.cpp` do OSCR lê 32 bits por vez e **gera o endereço com 74HC595 em cascata** (3 bytes deslocados por `shiftOutFAST`), então o adaptador do Jaguar leva os dois chips de ROM (U1 nos bits 0 a 15 e U2 nos bits 16 a 31 do dado) e os registradores de deslocamento. A leitura de ROM está no firmware (D211). Nenhum slot da placa tinha todos os pinos que o núcleo usa; **o fork tirou o `SER` do PE3 e o pôs no PJ0, pino 4 do slot SNES** (D281, decisão do usuário: só firmware, sem mudar as placas).

### Fonte (conferida) e o SER no PJ0

Portas e sinais: o quadro "HARDWARE PROFILE" e o código de `firmware/oscr/src/cores/AtariJaguar.cpp` (`cartOn`, `shiftOutFAST`, `readData`). Pinos do slot: `boards/16_and_8_bits/docs/pinmap.md`. `python3 tools/check_adaptador_jaguar.py` confere a tabela abaixo e o conflito. **Não há pinagem do conector do cartucho do Jaguar no núcleo** (só portas), então a coluna do conector do cartucho não existe aqui: falta o desenho do adaptador do OSCR (não está em `vendor/oscr/`).

Sinais no slot SNES (todos os que o núcleo usa, com o fork):

| Sinal | Porta AVR | Pinos do slot SNES |
|---|---|---|
| D0 a D7 (ROM U1, bits 0-7) | PF0 a PF7 | 17, 16, 15, 14, 13, 12, 11, 10 |
| D8 a D15 (ROM U1, bits 8-15) | PK0 a PK7 | 9, 8, 7, 6, 37, 38, 39, 40 |
| D16 a D23 (ROM U2, bits 0-7) | PL0 a PL7 | 41, 42, 43, 44, 45, 46, 47, 48 |
| D24 a D31 (ROM U2, bits 8-15) | PC0 a PC7 | 19, 20, 21, 22, 50, 51, 52, 53 |
| SER do 74HC595 (fork, D281) | PJ0 | 4 |
| SRCLR do 74HC595 | PE4 | 32 |
| SRCLK do 74HC595 | PE5 | 33 |
| RCLK do 74HC595 | PG5 | 2 |
| OEH | PH3 | 49 |
| OEL | PH4 | 18 |
| CE | PH5 | 54 |
| WE | PH6 | 23 |
| EEPDO (EEPROM, entrada) | PA5 | 61 |
| EEPSK (EEPROM) | PA6 | 3 |
| EEPCS (EEPROM) | PA7 | 34 |

**Por que o SER mudou de porta:** o núcleo do upstream escreve o `SER` do 74HC595 em PE3 (`PORTE |= (1 << 3)`), que só chega ao slot Mega Drive (pino B15, `EDCLK`), e o slot Mega Drive não tem PL7 (D23 do Jaguar): nenhum slot tinha os dois. O comentário do próprio núcleo diz `ADDR (PE3-PJ0)` e `DATA (SER/DS) PIN 14 = PE3 PJ0`, sem dizer qual dos dois; no `pinmap` (esquemático, `ods` e `six_slot_adapter`) o pino 4 do SNES é PJ0. Sob `OSCR_DUMPER`, as macros `SER_SET`/`SER_CLEAR` escrevem no PORTJ bit 0 e o `cartOn` põe o PJ0 como saída (o `DDRE` do upstream fica: o PE3 não chega ao slot SNES). O adaptador liga o `SER` (pino 14 do primeiro 74HC595) ao **pino 4** do slot SNES.

Ainda falta, para desenhar o adaptador: a pinagem do conector do cartucho do Jaguar (o núcleo só dá portas, e o desenho do adaptador do OSCR não está em `vendor/oscr/`).

<a id="adaptador-arcadia"></a>

## Adaptador do Emerson Arcadia 2001 para o slot SNES (F-20, D215)

**PCB no repositório:** [`adaptadores/arcadia/v1.0/`](../../adaptadores/arcadia/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Arcadia2001.cpp` do OSCR usa o barramento do slot SNES só para leitura: A0 a A7 em PF, A8 a A13 em PK (A14 e A15 ficam sem uso), D0 a D7 em PC. Os pinos de controle (`PH0`, `PH1`, `PH3` a `PH6`) e `TIME` (PJ0) vão a nível alto e **não chegam ao cartucho**; os endereços A16 a A23 (PL) e os dados PA ficam sem ligação. O cartucho é de 5 V (o slot SNES é 5 V fixo em todas as placas), então não há problema de tensão. O adaptador não foi desenhado: falta o PCB (conector de 30 posições, 2 fileiras, 2,54 mm, chaveamento a confirmar).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 30P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Arcadia2001.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_arcadia.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (30P) |
|---|---|---|---|
| A0 | 17 | PF0 | 6 |
| A1 | 16 | PF1 | 8 |
| A2 | 15 | PF2 | 10 |
| A3 | 14 | PF3 | 12 |
| A4 | 13 | PF4 | 14 |
| A5 | 12 | PF5 | 16 |
| A6 | 11 | PF6 | 18 |
| A7 | 10 | PF7 | 20 |
| A8 | 9 | PK0 | 22 |
| A9 | 8 | PK1 | 24 |
| A10 | 7 | PK2 | 26 |
| A11 | 6 | PK3 | 28 |
| A12 | 37 | PK4 | 30 |
| A13 | 38 | PK5 | 1 |
| D0 | 19 | PC0 | 13 |
| D1 | 20 | PC1 | 17 |
| D2 | 21 | PC2 | 15 |
| D3 | 22 | PC3 | 3 |
| D4 | 50 | PC4 | 5 |
| D5 | 51 | PC5 | 7 |
| D6 | 52 | PC6 | 9 |
| D7 | 53 | PC7 | 11 |

Pinos fixos do conector: +5V no 4 (slot 27 e 58, 5 V fixo), GND nos 2, 25 e 27 (slot 5 e 36). Sem ligação (NC no quadro): 19, 21, 23 e 29.

### Pontos a conferir com o cartucho na mão

- O quadro do núcleo rotula o pino 1 como `A13 (A12)` e o pino 30 como `A12 (/EN)`: as duas linhas são endereço no barramento e o **A12 faz o papel de habilitar (`/EN`)** a ROM, em placas diferentes de cartucho. O núcleo conduz A0 a A13, então o pino 1 vai ao PK5 (A13) e o pino 30 ao PK4 (A12), como na tabela. Se algum cartucho ligar o pino 1 ao A12 em vez do A13, a leitura de 4 KB ou mais sai trocada; só se vê no hardware.
- A ROM é lida em `$0000-$0FFF` e `$2000-$2FFF` (2 KB por trecho): o console enxerga assim o cartucho, e o `readROM` do OSCR segue essa ordem.

<a id="adaptador-rca2"></a>

## Adaptador do RCA Studio II para o slot SNES (F-20, D216)

**PCB no repositório:** [`adaptadores/rca2/v1.0/`](../../adaptadores/rca2/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `RCAStudio2.cpp` do OSCR usa o barramento do slot SNES só para leitura. O Studio II tem 8 linhas de endereço multiplexadas: o núcleo põe o byte alto de A8 a A15 em PF (PORTF), trava com **TPA** (PH6), e depois põe o byte baixo (A0 a A7) em PF; os dados D0 a D7 entram por PC. O **/MRD** (PH3) abre a leitura. O resto dos pinos de controle (`PH0`, `PH1`, `PH4`, `PH5`) e `TIME` (PJ0) vão a nível alto e **não chegam ao cartucho**; PK, PL e PA ficam sem ligação. O cartucho é de 5 V (o slot SNES é 5 V fixo em todas as placas). O adaptador não foi desenhado: falta o PCB (conector de 22 posições, 3,96 mm, chaveamento a confirmar).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 22P 3.96mm pitch connector" no começo de `firmware/oscr/src/cores/RCAStudio2.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_rca2.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (22P) |
|---|---|---|---|
| A0 | 17 | PF0 | 11 |
| A1 | 16 | PF1 | 12 |
| A2 | 15 | PF2 | 13 |
| A3 | 14 | PF3 | 14 |
| A4 | 13 | PF4 | 16 |
| A5 | 12 | PF5 | 17 |
| A6 | 11 | PF6 | 18 |
| A7 | 10 | PF7 | 20 |
| D0 | 19 | PC0 | 10 |
| D1 | 20 | PC1 | 9 |
| D2 | 21 | PC2 | 8 |
| D3 | 22 | PC3 | 5 |
| D4 | 50 | PC4 | 4 |
| D5 | 51 | PC5 | 3 |
| D6 | 52 | PC6 | 2 |
| D7 | 53 | PC7 | 1 |
| /MRD | 49 | PH3 | 21 |
| TPA | 23 | PH6 | 19 |

Pinos fixos do conector: +5V no 15 (slot 27 e 58, 5 V fixo), GND no 7 (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **ROMCS (22) e ROM_DISABLE (6) não são conduzidos pelo núcleo.** O quadro os lista, mas o `readROM` do OSCR só mexe em /MRD e TPA. Se o cartucho precisar de ROMCS em nível ativo para colocar dados no barramento, o adaptador tem que prendê-lo (GND ou +5 V, conforme a polaridade do cartucho) e deixar ROM_DISABLE no nível que não desabilita a ROM. A polaridade não está no núcleo: **PENDENTE**, só se vê com o cartucho.
- O quadro rotula `/MRD (PH3) - SNES /CS` e `TPA (PH6) - SNES /RD`: nesta tabela o /MRD vai ao pino 49 (PH3) e o TPA ao pino 23 (PH6) do slot, como no pinmap.
- O `readROM` do OSCR lê só `$0400` a `$07FF` (1 KB no índice 1; 512 bytes no índice 0). O menu do OSCR rotula os dois índices como "1" e "2", mas lê 512 B e 1 KB. Cartuchos de 2 KB (mapeados até `$0BFF`) saem truncados em 1 KB; corrigir isso exigiria mexer no núcleo (D216).

<a id="adaptador-pyuuta"></a>

## Adaptador do Tomy Pyuuta para o slot SNES (F-20, D217)

**PCB no repositório:** [`adaptadores/pyuuta/v1.0/`](../../adaptadores/pyuuta/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `TomyPyuuta.cpp` do OSCR usa o barramento do slot SNES só para leitura. O endereço de 16 bits sai por PF (A0 a A7 do slot, byte baixo) e PK (A8 a A15, byte alto); os dados D0 a D7 entram por PC. **/DBIN** (PH4) abre a leitura e **/CS0** (PH3) e **/CS1** (PH6) escolhem a janela: /CS0 em `$8000-$BFFF` (8 e 16 KB), /CS1 em `$4000-$7FFF` (os 16 KB a mais dos cartuchos de 32 KB, jogos 3D). O `/RESET` (PH0) é levado a nível alto pelo núcleo. O resto dos pinos de controle (`PH1`, `PH5`) e `TIME` (PJ0) vão a nível alto e **não chegam ao cartucho**; PL e PA ficam sem ligação. O cartucho é de 5 V (o slot SNES é 5 V fixo em todas as placas). O adaptador não foi desenhado: falta o PCB (conector de 36 posições, 2,54 mm, duas fileiras, chaveamento a confirmar).

### Ordem dos bits (a armadilha deste sistema)

O Pyuuta usa a numeração do TMS9995: **A0 é o bit mais significativo e A15 o menos; D0 é o bit mais significativo do byte e D7 o menos**. O núcleo põe o endereço `addr` em PF/PK e lê o dado em PC com o bit 0 como o menos significativo. Por isso a fiação do adaptador **inverte** a ordem: o pino A15 do cartucho vai a PF0 e o A0 a PK7; D7 vai a PC0 e D0 a PC7. A tabela abaixo já está nessa ordem. O comentário do núcleo diz o mesmo ("PCB ADAPTER WIRED FOR DIFFERENCE").

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 36P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/TomyPyuuta.cpp` (duas colunas: pinos pares à esquerda, ímpares à direita). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_pyuuta.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (36P) |
|---|---|---|---|
| A0 | 40 | PK7 | 31 |
| A1 | 39 | PK6 | 27 |
| A2 | 38 | PK5 | 25 |
| A3 | 37 | PK4 | 24 |
| A4 | 6 | PK3 | 30 |
| A5 | 7 | PK2 | 28 |
| A6 | 8 | PK1 | 26 |
| A7 | 9 | PK0 | 22 |
| A8 | 10 | PF7 | 20 |
| A9 | 11 | PF6 | 18 |
| A10 | 12 | PF5 | 16 |
| A11 | 13 | PF4 | 14 |
| A12 | 14 | PF3 | 12 |
| A13 | 15 | PF2 | 10 |
| A14 | 16 | PF1 | 23 |
| A15 | 17 | PF0 | 8 |
| D0 | 53 | PC7 | 17 |
| D1 | 52 | PC6 | 15 |
| D2 | 51 | PC5 | 13 |
| D3 | 50 | PC4 | 11 |
| D4 | 22 | PC3 | 9 |
| D5 | 21 | PC2 | 7 |
| D6 | 20 | PC1 | 5 |
| D7 | 19 | PC0 | 3 |
| /CS0 | 49 | PH3 | 35 |
| /CS1 | 23 | PH6 | 21 |
| /DBIN | 18 | PH4 | 29 |
| /RESET | 26 | PH0 | 4 |

Pinos fixos do conector: +5V no 19 (slot 27 e 58, 5 V fixo), GND no 1 e no 2 (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **Pinos que o núcleo não conduz:** J1-6 (6), /WE/CPUCLK (32), SOUND (33), /INT4 /EC (34) e CRUIN (36). Só a leitura de ROM não precisa deles; se o cartucho depender de algum (por exemplo CPUCLK para o decodificador), o adaptador tem que prendê-lo no nível certo. **PENDENTE**, depende do cartucho.
- A janela `$8000-$9FFF` (/CS0) vale para todos os tamanhos. O cartucho de 16 KB lê `$A000-$BFFF` também em /CS0, o de 32 KB lê `$4000-$7FFF` em /CS1.
- A sondagem do firmware (32 bytes de `$8000` com /DBIN e /CS0 baixos) só separa slot vazio de cartucho: a ROM do Pyuuta não tem assinatura.

<a id="adaptador-supervision"></a>

## Adaptador do Watara Supervision para o slot SNES (F-20, D218)

**PCB no repositório:** [`adaptadores/supervision/v1.0/`](../../adaptadores/supervision/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** bate com a tabela (31 de 31 sinais, com L0 a L3). O PCB de sakman55 também liga os pinos de link **L0 (20), L1 (24), L2 (23) e L3 (19)** aos pinos **42, 43, 44 e 45 do slot (PL1 a PL4)**, os bits 17 a 20 do endereço do núcleo: é a ligação da variante MAGNUM, que a nota abaixo deixa em aberto para os cartuchos de 512 KB. O VCC (40) vai direto ao 5 V do slot: precisa do regulador de 3,3 V.

O núcleo `Supervision.cpp` do OSCR usa o barramento do slot SNES só para leitura. O endereço sai por PF (A0 a A7), PK (A8 a A15) e PL (`addr >> 16`, o A16 em PL0); os dados D0 a D7 entram por PC. **/RD** (PH6) fica baixo durante a leitura e **/WR** (PH5) fica alto o tempo todo. Os outros pinos de controle (`PH0`, `PH1`, `PH3`, `PH4`) e `TIME` (PJ0) vão a nível alto e **não chegam ao cartucho**. O adaptador não foi desenhado: falta o PCB (conector de 40 posições, 2,5 mm, duas fileiras, chaveamento a confirmar).

### Tensão: 3,3 V (mesmo problema do Neo Geo Pocket, D203)

O núcleo pede 3,3 V (`setVoltage(k3V3)`), apesar de o quadro do cartucho rotular o pino 40 como "+5V". O VCC do slot SNES é **5 V fixo em todas as placas**: ligar o pino 40 direto a ele contraria o núcleo e pode estragar o cartucho. O adaptador precisa do próprio regulador de 3,3 V (LDO), alimentado pelo 5 V do slot (27 e 58) e ligado ao pino 40 do conector. **PENDENTE:** confirmar a tensão real do cartucho (o console usa pilhas e o rótulo do quadro diz 5 V; a decisão do núcleo é 3,3 V).

**Feito (D303):** [`adaptadores/supervision/v1.1/`](../../adaptadores/supervision/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 40P 2.5mm pitch connector" no começo de `firmware/oscr/src/cores/Supervision.cpp` (duas colunas: pinos 1 a 20 à esquerda, 40 a 21 à direita). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_supervision.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (40P) |
|---|---|---|---|
| A0 | 17 | PF0 | 2 |
| A1 | 16 | PF1 | 3 |
| A2 | 15 | PF2 | 4 |
| A3 | 14 | PF3 | 5 |
| A4 | 13 | PF4 | 6 |
| A5 | 12 | PF5 | 7 |
| A6 | 11 | PF6 | 8 |
| A7 | 10 | PF7 | 9 |
| A8 | 9 | PK0 | 10 |
| A9 | 8 | PK1 | 11 |
| A10 | 7 | PK2 | 12 |
| A11 | 6 | PK3 | 13 |
| A12 | 37 | PK4 | 14 |
| A13 | 38 | PK5 | 15 |
| A14 | 39 | PK6 | 16 |
| A15 | 40 | PK7 | 17 |
| A16 | 41 | PL0 | 18 |
| D0 | 19 | PC0 | 34 |
| D1 | 20 | PC1 | 33 |
| D2 | 21 | PC2 | 32 |
| D3 | 22 | PC3 | 31 |
| D4 | 50 | PC4 | 30 |
| D5 | 51 | PC5 | 29 |
| D6 | 52 | PC6 | 28 |
| D7 | 53 | PC7 | 27 |
| /RD | 23 | PH6 | 1 |
| /WR | 54 | PH5 | 35 |
| L0 | 42 | PL1 | 20 |
| L1 | 43 | PL2 | 24 |
| L2 | 44 | PL3 | 23 |
| L3 | 45 | PL4 | 19 |
| GND | 5 e 36 | - | 21 e 22 |
| VCC | 27 e 58 | - | 40 |

Pinos fixos do conector: VCC no 40 (3,3 V do LDO do adaptador, ver acima), GND no 22 e PWR GND no 21 (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **A17 a A19 não estão no quadro do cartucho; os pinos de link (L0 a L3, conector 20, 24, 23 e 19) estão na tabela como o v1.0 os liga (PL1 a PL4).** O `readROM` do OSCR lê 512 KB com `addr >> 16` indo até 7 (PL0 a PL2), mas o quadro só tem **A16**. O comentário do núcleo diz que só a variante MAGNUM levou L0 a L3 ao cartucho como bits extras de banco. Como os cartuchos de 512 KB trocam de banco, e por quais pinos, é **PENDENTE**: depende do cartucho. Os de 32 e 64 KB não usam isso.
- Os pinos `nc` (25, 26, 36 a 39) ficam sem ligação.
- A leitura de 32 KB começa em `$8000`; a de 64 KB e a de 512 KB, em `$0000`. A sondagem do firmware lê 32 bytes de `$8000` e só separa slot vazio de cartucho.

<a id="adaptador-pv1000"></a>

## Adaptador do Casio PV-1000 para o slot SNES (F-20, D219)

**PCB no repositório:** [`adaptadores/pv1000/v1.0/`](../../adaptadores/pv1000/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `CasioPV1000.cpp` do OSCR usa o barramento do slot SNES só para leitura. O endereço de 16 bits sai por PF (A0 a A7, byte baixo) e PK (A8 a A15, byte alto); os dados D0 a D7 entram por PC, sem inversão de bits (ordem normal). **/RD** (PH6) abre a leitura e **/CS1** (PH4) ou **/CS2** (PH3) escolhem a ROM: /CS1 para o cartucho de 8 KB, /CS2 para o de 16 KB (o `readROM` baixa um deles por vez e lê `$0000` em diante). **/WR** (PH5) fica alto o tempo todo. `PH0` e `PH1` (também altos) e `TIME` (PJ0) **não chegam ao cartucho**; PL e PA ficam sem ligação. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de 36 posições em duas fileiras de 18, 2,54 mm; o quadro do núcleo chama de "36P 2.54mm pitch").

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 36P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/CasioPV1000.cpp` (fileira B, a da frente, à esquerda; fileira A, a de trás, à direita). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_pv1000.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (36P) |
|---|---|---|---|
| A0 | 17 | PF0 | B10 |
| A1 | 16 | PF1 | A10 |
| A2 | 15 | PF2 | B09 |
| A3 | 14 | PF3 | A09 |
| A4 | 13 | PF4 | B08 |
| A5 | 12 | PF5 | A08 |
| A6 | 11 | PF6 | B07 |
| A7 | 10 | PF7 | A07 |
| A8 | 9 | PK0 | B06 |
| A9 | 8 | PK1 | A06 |
| A10 | 7 | PK2 | B05 |
| A11 | 6 | PK3 | A05 |
| A12 | 37 | PK4 | B04 |
| A13 | 38 | PK5 | A04 |
| A14 | 39 | PK6 | B03 |
| A15 | 40 | PK7 | A03 |
| D0 | 19 | PC0 | B14 |
| D1 | 20 | PC1 | A14 |
| D2 | 21 | PC2 | B13 |
| D3 | 22 | PC3 | A13 |
| D4 | 50 | PC4 | B12 |
| D5 | 51 | PC5 | A12 |
| D6 | 52 | PC6 | B11 |
| D7 | 53 | PC7 | A11 |
| /CS1 | 18 | PH4 | B15 |
| /CS2 | 49 | PH3 | A15 |
| /RD | 23 | PH6 | A16 |
| /WR | 54 | PH5 | B16 |

Pinos fixos do conector: +5V em B01 e B18 (slot 27 e 58, 5 V fixo), GND em A01 e A18 (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **Pinos que o núcleo não conduz:** CON (B17) e /IORQ (A17), mais os dois NC (B02 e A02). Só a leitura de ROM não precisa deles; se o cartucho depender de /IORQ ou de CON (por exemplo para desabilitar a ROM), o adaptador tem que prendê-los no nível certo. **PENDENTE**, depende do cartucho.
- O núcleo pressupõe ROM de 8 KB só com /CS1 e de 16 KB só com /CS2, e lê `$0000` em diante nos dois casos. Cartucho com RAM extra ou outro mapeamento não é coberto.
- A sondagem do firmware (32 bytes de `$0000`, primeiro com /CS1 baixo e, se vier vazio, com /CS2 baixo) só separa slot vazio de cartucho: a ROM do PV-1000 não tem assinatura. Fica a conferir se os dois /CS juntos num cartucho de 8 KB causam conflito de barramento (a sondagem só baixa um por vez).
- O PV-2000 usa o mesmo cartucho no quadro do núcleo (título "PV-1000/PV-2000"), mas só o PV-1000 foi levado em conta.

<a id="adaptador-astrocade"></a>

## Adaptador do Bally Astrocade para o slot SNES (F-20, D223)

**PCB no repositório:** [`adaptadores/astrocade/v1.0/`](../../adaptadores/astrocade/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `BallyAstrocade.cpp` do OSCR usa o barramento do slot SNES só para leitura. O endereço sai por PF (A0 a A7) e PK (A8 a A12; o núcleo escreve o byte alto inteiro em PK, mas A13 a A15 ficam sempre em 0 e não chegam ao cartucho); os dados D0 a D7 entram por PC, em ordem normal. **/ENABLE** (PH3) abre a leitura: o `readData` do núcleo o baixa, espera 5 NOP, lê PC e o sobe. `PH0`, `PH1`, `PH4`, `PH5`, `PH6` e `TIME` (PJ0) ficam altos e **não chegam ao cartucho**; PL e PA ficam sem ligação. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de 26 posições numa fileira, 2,54 mm segundo o quadro do núcleo, "26P 2.54mm pitch connector").

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 26P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/BallyAstrocade.cpp`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_astrocade.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (26P) |
|---|---|---|---|
| A0 | 17 | PF0 | 9 |
| A1 | 16 | PF1 | 8 |
| A2 | 15 | PF2 | 7 |
| A3 | 14 | PF3 | 6 |
| A4 | 13 | PF4 | 5 |
| A5 | 12 | PF5 | 4 |
| A6 | 11 | PF6 | 3 |
| A7 | 10 | PF7 | 2 |
| A8 | 9 | PK0 | 24 |
| A9 | 8 | PK1 | 23 |
| A10 | 7 | PK2 | 20 |
| A11 | 6 | PK3 | 19 |
| A12 | 37 | PK4 | 22 |
| D0 | 19 | PC0 | 10 |
| D1 | 20 | PC1 | 11 |
| D2 | 21 | PC2 | 12 |
| D3 | 22 | PC3 | 14 |
| D4 | 50 | PC4 | 15 |
| D5 | 51 | PC5 | 16 |
| D6 | 52 | PC6 | 17 |
| D7 | 53 | PC7 | 18 |
| /ENABLE | 49 | PH3 | 21 |

Pinos fixos do conector: +5V no 25 (slot 27 e 58, 5 V fixo), GND no 1, no 13 e no 26 (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **Passo e chaveamento do conector:** o quadro do núcleo diz 26 posições a 2,54 mm numa fileira; medir no cartucho antes de escolher o conector. O lado "BOTTOM"/"TOP" do quadro define a face do cartucho que encosta em cada fileira de contatos.
- O núcleo lê `$0000` em diante com /ENABLE baixo e não aciona outro sinal: cartucho que dependa de outro pino (por exemplo um chip select vindo do console) não é coberto. A tabela não tem nenhum pino que o núcleo deixe sem conduzir.
- O `readROM` lê 2, 4 ou 8 KB (tabela `BALLY` do núcleo): o PC sempre informa o tamanho (`--prg 2|4|8`). Um cartucho menor que o tamanho pedido sai espelhado; um maior sai truncado.
- A sondagem do firmware (32 bytes de `$0000`) só separa slot vazio de cartucho; o fork não confere assinatura nem cabeçalho.

<a id="adaptador-channelf"></a>

## Adaptador do Fairchild Channel F para o slot SNES (F-20, D224)

**PCB no repositório:** [`adaptadores/channelf/v1.0/`](../../adaptadores/channelf/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O cartucho do Channel F **não tem barramento de endereço**: o F8 (CPU do console) pede cada byte por um código ROMC de 5 bits e o chip de memória do cartucho (3851 PSU ou equivalente) guarda o contador de programa por dentro. O núcleo `ChannelF.cpp` do OSCR imita o console: o código ROMC sai por **PF0 a PF4** (ROMC0 a ROMC4, nos pinos A0 a A4 do slot SNES), o relógio **PHI** por PH3 (pino /CS do slot), **WRITE** por PH5 (/WR) e os dados D0 a D7 entram por PC, em ordem normal. **/INTREQ** (PH4, pino /IRQ do slot) fica alto. A leitura é `setROMC(8)` (zera o PC0), `setREAD` e `readData` em sequência; o `readROM` procura o cabeçalho (`$55` seguido de `$08`, `$2B`, `$AA` ou `$BB`) em até `$4800` leituras e grava daí. `PH0`, `PH1`, `PH6` e `TIME` (PJ0) ficam altos e **não chegam ao cartucho**; PK, PL e PA ficam sem ligação. O adaptador não foi desenhado: falta o PCB (conector de 22 contatos, 2,54 mm, numa largura de 27 posições segundo o quadro do núcleo, "22P (27P Width) 2.54mm pitch connector").

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout" no começo de `firmware/oscr/src/cores/ChannelF.cpp` e a lista "CONTROL PINS" logo abaixo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_channelf.py` confere o quadro, o pinmap e as portas que o núcleo usa.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (22P) |
|---|---|---|---|
| ROMC0 | 17 | PF0 | 6 |
| ROMC1 | 16 | PF1 | 7 |
| ROMC2 | 15 | PF2 | 8 |
| ROMC3 | 14 | PF3 | 10 |
| ROMC4 | 13 | PF4 | 12 |
| D0 | 19 | PC0 | 3 |
| D1 | 20 | PC1 | 4 |
| D2 | 21 | PC2 | 9 |
| D3 | 22 | PC3 | 11 |
| D4 | 50 | PC4 | 14 |
| D5 | 51 | PC5 | 16 |
| D6 | 52 | PC6 | 17 |
| D7 | 53 | PC7 | 18 |
| PHI | 49 | PH3 | 13 |
| /INTREQ | 18 | PH4 | 5 |
| WRITE | 54 | PH5 | 15 |

Pinos fixos do conector: VDD (+5V) no 19 e no 20 (slot 27 e 58, 5 V fixo), GND no 1 e no 2 (slot 5 e 36). NC no 21. **VGG (+12V) no 22: o slot SNES não tem 12 V** (ver abaixo).

### Pontos a conferir com o cartucho na mão

- **VGG de +12 V (pino 22):** o quadro do núcleo mostra o pino, mas o núcleo não fala dele e nenhuma placa do projeto tem 12 V. Os 3851 PSU originais são NMOS e podem precisar do VGG; ROMs de cartuchos posteriores talvez não. **PENDENTE:** medir num cartucho; se precisar, o adaptador leva um conversor elevador de 5 V para 12 V (corrente a medir).
- **Pino /INTREQ:** o núcleo o põe como saída em nível alto (PH4). No console, /INTREQ é saída do cartucho (pedido de interrupção para o F8); com o PSU puxando o pino para baixo há disputa de nível. Um resistor em série (1 kΩ) no adaptador evita corrente alta. **PENDENTE**, conferir com o cartucho.
- O `readROM` do núcleo **não liga o cartucho** (nem o menu do OSCR o faz antes): a costura chama `cartOn` antes e `cartOff` depois. O `read16K` liga sozinho.
- **Achado no núcleo original:** `setROMSize` descarta a escolha do menu (`OSCR::UI::menu(...)` sem atribuir a `romSize`), então no OSCR o tamanho só muda pela base de dados. Aqui o PC sempre informa o tamanho (`--prg 2|3|4|6`) e a costura põe o índice direto.
- O `readROM` trata dois casos especiais: o Hangman de 3 KB (pula 1 KB de SRAM) e os de 4 KB (pula a BIOS a cada bloco). Cartucho fora desses casos e com tamanho errado sai truncado ou com lixo; o modo `--mapper 1` ("Read 16K" do OSCR) lê 16 KB brutos para comparar.
- A sondagem do firmware repete a procura do cabeçalho do `readROM`: sem cabeçalho o dump no modo 0 é recusado (`ERRO 0x0007`), o modo 1 segue.

<a id="adaptador-odyssey2"></a>

## Adaptador do Magnavox Odyssey 2 / Philips Videopac para o slot SNES (F-20, D226)

**PCB no repositório:** [`adaptadores/odyssey2/v1.0/`](../../adaptadores/odyssey2/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Odyssey2.cpp` do OSCR usa o barramento do slot SNES. O endereço sai por PF (A0 a A7) e PK (A8 a A13); os dados D0 a D7 entram por PC, em ordem normal. **/PSEN** (PH6) abre a leitura: o `readData` do núcleo o baixa, espera 5 NOP, lê PC e o sobe. **CS3** (PH3) fica baixo o tempo todo; **T0** (PH0) fica alto. A troca de banco dos cartuchos de 12 e 16 KB (Videopac+) é uma escrita do número do banco (invertido) no endereço `$80` com **/CS1** (PH4) e **/WR** (PH5) baixos (`bankSwitch` do núcleo). `PH1` e `TIME` (PJ0) ficam altos e **não chegam ao cartucho**; PA e PL ficam sem ligação. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de 30 posições em duas fileiras de 15, 3,96 mm segundo o quadro do núcleo, "30P 3.96mm pitch connector").

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 30P 3.96mm pitch connector" no começo de `firmware/oscr/src/cores/Odyssey2.cpp` (igual ao `legacy/Cart_Reader/ODY2.ino`), com a lista CONTROL PINS (T0 no RESET, CS3 no /CS, /CS1 no /IRQ, /WR no /WR e /PSEN no /RD do slot SNES). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_odyssey2.py` confere o quadro, a lista CONTROL PINS, o pinmap e as portas que o núcleo usa.

O conector tem a fileira da frente numerada de 1 a 15 e a de trás com letras (A a R, sem I, O e Q). Os rótulos com parênteses do quadro (`A10 (P22)`, `A9 (P21)`) dão o nome do pino do 8048 no console; vale o primeiro nome.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (30P) |
|---|---|---|---|
| A0 | 17 | PF0 | G |
| A1 | 16 | PF1 | H |
| A2 | 15 | PF2 | J |
| A3 | 14 | PF3 | K |
| A4 | 13 | PF4 | L |
| A5 | 12 | PF5 | M |
| A6 | 11 | PF6 | P |
| A7 | 10 | PF7 | N |
| A8 | 9 | PK0 | R |
| A9 | 8 | PK1 | 15 |
| A10 | 7 | PK2 | 10 |
| A11 | 6 | PK3 | 14 |
| P10 | 37 | PK4 | 13 |
| P11 | 38 | PK5 | 12 |
| D0 | 19 | PC0 | 2 |
| D1 | 20 | PC1 | 3 |
| D2 | 21 | PC2 | 4 |
| D3 | 22 | PC3 | 5 |
| D4 | 50 | PC4 | 6 |
| D5 | 51 | PC5 | 7 |
| D6 | 52 | PC6 | 8 |
| D7 | 53 | PC7 | 9 |
| T0 | 26 | PH0 | 1 |
| CS3 | 49 | PH3 | E |
| /CS1 | 18 | PH4 | 11 |
| /WR | 54 | PH5 | A |
| /PSEN | 23 | PH6 | F |

Pinos fixos do conector: +5V no D (slot 27 e 58, 5 V fixo), GND no B e no C (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **P10 e P11 (dedução, não está no quadro):** o quadro não diz onde P10 e P11 entram no slot SNES. O núcleo lê os cartuchos de 4 e 8 KB em janelas de 2 KB em `$0400`, `$1400`, `$2400` e `$3400`, isto é, mudando os bits 12 e 13 do endereço (PK4 e PK5), que não aparecem em nenhum outro pino do quadro; no console, P10 e P11 são justamente os bits da porta 1 do 8048 que trocam o banco de 2 KB desses cartuchos. Daí P10 = A12 (PK4, pino 37 do slot) e P11 = A13 (PK5, pino 38). **Confirmar com o adaptador do OSCR ou com um cartucho de 8 KB** (com a ordem trocada, o dump de 8 KB sai com as duas janelas do meio trocadas e o CRC32 não confere no No-Intro).
- **A10 (pino 10):** a maioria dos cartuchos não o liga (nota do quadro); só o Videopac 31 (Musician) e o 40 (4 in 1 Row) o usam, e é para eles o `--mapper 1`, que lê 4 KB contínuos de `$0000`.
- **T0 (pino 1):** o núcleo o conduz em nível alto o tempo todo. Se algum cartucho usar T0 como saída, um resistor em série (1 kΩ) no adaptador evita a disputa.
- **Passo e chaveamento:** o quadro diz 3,96 mm em duas fileiras de 15; medir no cartucho antes de escolher o conector (conector de borda para placa de 3,96 mm, como o de cartuchos de Famicom antigos).
- A sondagem do firmware (32 bytes de `$0400`) só separa slot vazio de cartucho; o fork não confere assinatura nem cabeçalho. O PC sempre informa o tamanho (`--prg 2|4|8|12|16`).

<a id="adaptador-pokemini"></a>

## Adaptador do Pokémon Mini para o slot SNES (F-20, D227)

**PCB no repositório:** [`adaptadores/pokemini/v1.0/`](../../adaptadores/pokemini/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** bate com a tabela (24 de 24 linhas). O conector do console tem 33 posições em uma fileira, com as duas faces do cartucho alternadas; a posição sem número do quadro do núcleo (`--`, entre A7 e A8) é um pad sem ligação. O VCC (A1, A7, B1) vai direto ao 5 V do slot: precisa do regulador de 3,3 V.

O núcleo `PokemonMini.cpp` do OSCR usa o barramento do slot SNES só para leitura. O cartucho tem o endereço **multiplexado e travado no próprio cartucho**: o `readData` do núcleo põe A10 a A17 em PF e A18 a A20 em PK0 a PK2 e dá um pulso em **HALE** (PH0); depois põe A0 a A7 em PF e A8 e A9 em PK0 e PK1 e sobe **LALE** (PH4). Com LALE alto, sobe **OE** (PH6), espera 5 NOP, lê D0 a D7 em PC e desce OE e LALE. **CS** (PH3) fica alto o tempo todo (os sinais de controle do cartucho são ativos em nível alto); **WE** (PH5) fica baixo. `PH1`, `TIME` (PJ0), PA e PL vão a nível alto e **não chegam ao cartucho**. A leitura tem sempre 512 KB (o núcleo: "ALL ROMS ARE 512K"). O adaptador não foi desenhado: falta o PCB.

### Tensão: 3,3 V (mesmo problema do Neo Geo Pocket e do Supervision, D203 e D218)

O núcleo pede 3,3 V (`setVoltage(k3V3)`) e o quadro do cartucho rotula os três VCC como "VCC (3.3V)". O VCC do slot SNES é **5 V fixo em todas as placas**: ligar os VCC do cartucho direto a ele pode estragar o cartucho. O adaptador precisa do próprio regulador de 3,3 V (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores), alimentado pelo 5 V do slot (27 e 58) e ligado aos pinos B1, A1 e A7 do conector. Os sinais do Mega são de 5 V em qualquer caso (D140), como anotado para o Neo Geo Pocket.

**Feito (D303):** [`adaptadores/pokemini/v1.1/`](../../adaptadores/pokemini/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 32P 0.5mm pitch" no começo de `firmware/oscr/src/cores/PokemonMini.cpp` (fileira de cima B1 a B17, de baixo A1 a A15), com a lista CONTROL PINS (HALE no RESET, CS no /CS, LALE no /IRQ, WE no /WR e OE no /RD do slot SNES). O comentário do `cartOn` do núcleo troca os nomes (`LALE(PH0)`, `HALE(PH4)`), mas os `#define` e a lista CONTROL PINS dizem HALE = PH0 e LALE = PH4, e é isso que o código faz. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_pokemini.py` confere o quadro, a lista CONTROL PINS, o pinmap e as portas que o `readData` usa.

Nos rótulos `A0/A10` a `A9/A19`, o primeiro nome é o bit que vai na fase de LALE e o segundo o da fase de HALE; o A20 só existe na fase de HALE e vai no A10 do slot (PK2), como diz o núcleo.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (32P) |
|---|---|---|---|
| A0/A10 | 17 | PF0 | B7 |
| A1/A11 | 16 | PF1 | A6 |
| A2/A12 | 15 | PF2 | B6 |
| A3/A13 | 14 | PF3 | A5 |
| A4/A14 | 13 | PF4 | B5 |
| A5/A15 | 12 | PF5 | A4 |
| A6/A16 | 11 | PF6 | B4 |
| A7/A17 | 10 | PF7 | A3 |
| A8/A18 | 9 | PK0 | B3 |
| A9/A19 | 8 | PK1 | A2 |
| A20 | 7 | PK2 | B2 |
| D0 | 19 | PC0 | B10 |
| D1 | 20 | PC1 | A9 |
| D2 | 21 | PC2 | B11 |
| D3 | 22 | PC3 | A10 |
| D4 | 50 | PC4 | B12 |
| D5 | 51 | PC5 | A11 |
| D6 | 52 | PC6 | B13 |
| D7 | 53 | PC7 | A12 |
| HALE | 26 | PH0 | B8 |
| CS | 49 | PH3 | A14 |
| LALE | 18 | PH4 | B9 |
| WE | 54 | PH5 | B15 |
| OE | 23 | PH6 | B14 |
| GND | 5 e 36 | - | A8, A15 e B17 |
| VCC | 27 e 58 | - | A1, A7 e B1 |

Pinos fixos do conector: VCC no B1, no A1 e no A7 (3,3 V do LDO do adaptador, ver acima); GND no A8, no A15 e no B17 (slot 5 e 36). Sem ligação: IRQ (A13) e CARD_N (B16), que o núcleo não usa.

### Pontos a conferir com o cartucho na mão

- **Conector:** o quadro diz "32P 0.5mm pitch" para o cartucho e "33P 1.0mm pitch" para o conector SMD do console; medir a borda do cartucho antes de escolher a peça. A borda tem a fileira de cima e a de baixo deslocadas (o "--" entre A7 e A8 no quadro).
- **CARD_N (B16):** pelo nome, é a detecção de cartucho do console; o núcleo não o lê. Deixar sem ligação até medir no cartucho.
- **Sinais ativos em nível alto:** CS, OE e WE do cartucho são o contrário do slot SNES (/CS, /RD, /WR). O núcleo já os conduz assim; o adaptador liga direto, sem inversor.
- A sondagem do firmware (32 bytes de `$2100`, o primeiro endereço que o console lê do cartucho) só separa slot vazio de cartucho; o fork não confere assinatura. O save do Pokémon Mini fica no console, não no cartucho.

<a id="adaptador-vsmile"></a>

## Adaptador do V.Smile para o slot SNES (F-20, D228)

**PCB no repositório:** [`adaptadores/vsmile/v1.0/`](../../adaptadores/vsmile/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `VSmile.cpp` do OSCR usa o barramento do slot SNES só para leitura, em palavras de 16 bits. O `read_rom_word` do núcleo põe o endereço de palavra em PF (A1 a A8), PK (A9 a A16) e PL0 a PL5 (A17 a A22), espera 1 µs, sobe **CSB2** (PH4), desce **CSB1** (PH6) e **OE** (PH3), lê D0 a D7 em PC e D8 a D15 em PA e sobe OE e CSB1. O segundo chip dos cartuchos de 6 MB é lido com CSB2 baixo e CSB1 alto (`read_rom2_word`); o segundo chip dos V.Motion de 16 MB, com CSB1 e CSB2 baixos (`read_rom3_word`). Os sinais de controle são ativos em nível baixo. O `cartOn` põe PH3, PH4 e PH6 como saída e os outros bits de PH como entrada com pull-up; PL6 e PL7 também ficam como entrada. O tamanho vem sempre do PC: 4, 6, 8 ou 16 MB (tabela `romSizes` do núcleo). O adaptador não foi desenhado: falta o PCB.

### Tensão: 3,3 V (mesmo problema do Neo Geo Pocket, do Supervision e do Pokémon Mini, D203, D218 e D227)

O núcleo pede 3,3 V (`setVoltage(k3V3)`). O VCC do slot SNES é **5 V fixo em todas as placas**: ligar os VCC do cartucho direto a ele pode estragar o cartucho. O adaptador precisa do próprio regulador de 3,3 V (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores), alimentado pelo 5 V do slot (27 e 58) e ligado aos pinos 24, 25 e 27 do conector. Os sinais do Mega são de 5 V em qualquer caso (D140), como anotado para o Neo Geo Pocket.

**Feito (D303):** [`adaptadores/vsmile/v1.1/`](../../adaptadores/vsmile/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge pinout, 48P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/VSmile.cpp` (pinos 25 a 48 do lado da frente, 1 a 24 do lado de trás), com a lista de portas logo abaixo (D0-D7 em PORTC, D8-D15 em PORTA, A1-A8 em PORTF, A9-A16 em PORTK, A17-A22 em PORTL). As portas de controle vêm dos `#define` de `firmware/oscr/include/cores/VSmile.h` (OE no /CART, CSB1 no /RD e CSB2 no /IRQ do slot SNES). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES); D8 a D15 usam os pinos PA0 a PA7 do slot SNES (28, 59, 29, 60, 30, 61, 3 e 34). `python3 tools/check_adaptador_vsmile.py` confere o quadro, os `#define`, o pinmap e as portas que o núcleo usa.

O cartucho não tem A0: o endereço é de palavra. O `read_rom_word` monta a palavra com PC no byte alto (`(PINC << 8) | PINA`), e o `readROM` grava o byte alto primeiro; no arquivo, os bytes pares vêm de D0 a D7 e os ímpares de D8 a D15.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (48P) |
|---|---|---|---|
| A1 | 17 | PF0 | 12 |
| A2 | 16 | PF1 | 13 |
| A3 | 15 | PF2 | 38 |
| A4 | 14 | PF3 | 14 |
| A5 | 13 | PF4 | 39 |
| A6 | 12 | PF5 | 15 |
| A7 | 11 | PF6 | 40 |
| A8 | 10 | PF7 | 16 |
| A9 | 9 | PK0 | 42 |
| A10 | 8 | PK1 | 18 |
| A11 | 7 | PK2 | 43 |
| A12 | 6 | PK3 | 19 |
| A13 | 37 | PK4 | 44 |
| A14 | 38 | PK5 | 20 |
| A15 | 39 | PK6 | 45 |
| A16 | 40 | PK7 | 21 |
| A17 | 41 | PL0 | 37 |
| A18 | 42 | PL1 | 41 |
| A19 | 43 | PL2 | 17 |
| A20 | 44 | PL3 | 46 |
| A21 | 45 | PL4 | 22 |
| A22 | 46 | PL5 | 47 |
| D0 | 19 | PC0 | 31 |
| D1 | 20 | PC1 | 30 |
| D2 | 21 | PC2 | 29 |
| D3 | 22 | PC3 | 4 |
| D4 | 50 | PC4 | 5 |
| D5 | 51 | PC5 | 6 |
| D6 | 52 | PC6 | 7 |
| D7 | 53 | PC7 | 32 |
| D8 | 28 | PA0 | 35 |
| D9 | 59 | PA1 | 34 |
| D10 | 29 | PA2 | 33 |
| D11 | 60 | PA3 | 8 |
| D12 | 30 | PA4 | 9 |
| D13 | 61 | PA5 | 10 |
| D14 | 3 | PA6 | 36 |
| D15 | 34 | PA7 | 11 |
| OE | 49 | PH3 | 2 |
| CSB1 | 23 | PH6 | 48 |
| CSB2 | 18 | PH4 | 28 |
| GND | 5 e 36 | - | 3 e 23 |
| VCC | 27 e 58 | - | 24, 25 e 27 |

Pinos fixos do conector: VCC no 24, no 25 e no 27 (3,3 V do LDO do adaptador, ver acima); GND no 3 e no 23 (slot 5 e 36).

**PENDENTE (só na bancada): WE (1) e RAMCS (26).** O v1.0 de sakman55 deixa os dois **sem ligação** (conferido no cobre dos gerbers) e a v1.1 daqui faz o mesmo (D303). O núcleo não conduz nenhum dos dois e o quadro não diz o que fazer com eles. Pelo nome, são a escrita e a seleção da RAM do cartucho; deixados soltos, podem flutuar e ligar a RAM no barramento durante a leitura. Candidatos: WE no /WR do slot (54, PH5), que o `cartOn` deixa como entrada com pull-up (nível alto, inativo); RAMCS no VCC do adaptador por um resistor. Só vale a pena se algum cartucho com RAM der leitura instável.

### Pontos a conferir com o cartucho na mão

- **WE e RAMCS:** ver acima.
- **Conector:** o quadro diz 48 pinos a 2,54 mm, com uma divisão entre os pinos 14/38 e 15/39 (a linha `|---------|` no quadro); medir a borda do cartucho antes de escolher a peça.
- **Tamanho:** o cartucho não informa. Pela base do OSCR (`legacy/sd/vsmilecart.txt`), 67 de 74 jogos têm 8 MB; os de 6 MB (Alphabet Park Adventure, Care Bears) têm dois chips; os de 16 MB são do V.Motion (Cars 2, Shrek Forever After, Super WHY!, Toy Story 3).
- A sondagem do firmware (16 palavras do início do primeiro chip) só separa slot vazio de cartucho; o fork não confere assinatura. O V.Smile não tem save no cartucho.

<a id="adaptador-msx"></a>

## Adaptador do MSX para o slot SNES (F-20, D230)

**PCB no repositório:** [`adaptadores/msx/v1.0/`](../../adaptadores/msx/v1.0/README.md) (original do OSCR, sem mudança, conferido na D261; F-21, D285).

O núcleo `MSX.cpp` do OSCR usa o barramento do slot SNES em bytes: endereço A0 a A15 em PF e PK, dados D0 a D7 em PC. O `cartOn` deixa **/SLTSL** (PH3) baixo o tempo todo (cartucho selecionado) e **/RESET** (PH0) alto; o `readData` põe o endereço, desce **/RD** (PH6), lê PC e sobe /RD; o `writeData` (troca de banco dos mappers e escrita da SRAM) põe o dado em PC e dá um pulso em **/WR** (PH5). Os chip selects **/CS1** ($4000 a $7FFF), **/CS2** ($8000 a $BFFF) e **/CS12** ($4000 a $BFFF) vão em PL0, PL1 e PL2 (A16, A17 e A18 do slot SNES); **/MERQ** vai em PH4 e só desce nos mappers HAL Note, MSX-DOS2 e Super Lode Runner. Os sinais de controle são ativos em nível baixo. O cartucho não diz o mapper nem o tamanho: vêm sempre do PC (faixas em `firmware/oscr/include/dumper/MsxCore.h`). O adaptador não foi desenhado aqui; o do OSCR (abaixo) serve sem mudança.

### Tensão: 5 V

O núcleo pede 5 V (`setVoltage(k5V)`), o mesmo VCC fixo do slot SNES: o +5V do cartucho (45 e 47) vai direto ao 5 V do slot (27 e 58), sem regulador. Os +12V (48) e -12V (50) não existem na placa e ficam sem ligação: nenhum dos mappers do núcleo os usa.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 50P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/MSX.cpp` (pinos pares do lado da frente, ímpares do lado de trás), com a lista "CONTROL PINS" logo abaixo (sinal do MSX, porta AVR e pino do slot SNES). As portas de controle vêm do `cartOn` e dos `#define` do mesmo arquivo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_msx.py` confere o quadro, a lista de controle, o pinmap e as portas que o núcleo usa. **Cruzada com o PCB do OSCR** (`MSX.Adapter.zip`, "MSX Plug-in v0.2, 05-28-2023", link em `docs/historico/pesquisa-comunidade.md`; D261): as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 32 linhas da tabela; o CLOCK (42) vai ao pino 57 do slot SNES; +5V (45 e 47) ao 27 e ao 58; GND (41 e 43) ao 36 (o 5 pelo plano de terra, que o script não segue). O PCB é passivo (fotos: só o conector de borda AMP/TE 5530843-5, alternativa Sullins EBC25DCWN, sem resistor).

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (50P) |
|---|---|---|---|
| A0 | 17 | PF0 | 28 |
| A1 | 16 | PF1 | 27 |
| A2 | 15 | PF2 | 30 |
| A3 | 14 | PF3 | 29 |
| A4 | 13 | PF4 | 32 |
| A5 | 12 | PF5 | 31 |
| A6 | 11 | PF6 | 22 |
| A7 | 10 | PF7 | 21 |
| A8 | 9 | PK0 | 24 |
| A9 | 8 | PK1 | 17 |
| A10 | 7 | PK2 | 20 |
| A11 | 6 | PK3 | 19 |
| A12 | 37 | PK4 | 23 |
| A13 | 38 | PK5 | 26 |
| A14 | 39 | PK6 | 25 |
| A15 | 40 | PK7 | 18 |
| D0 | 19 | PC0 | 34 |
| D1 | 20 | PC1 | 33 |
| D2 | 21 | PC2 | 36 |
| D3 | 22 | PC3 | 35 |
| D4 | 50 | PC4 | 38 |
| D5 | 51 | PC5 | 37 |
| D6 | 52 | PC6 | 40 |
| D7 | 53 | PC7 | 39 |
| /RESET | 26 | PH0 | 15 |
| /SLTSL | 49 | PH3 | 4 |
| /MERQ | 18 | PH4 | 12 |
| /WR | 54 | PH5 | 13 |
| /RD | 23 | PH6 | 14 |
| /CS1 | 41 | PL0 | 1 |
| /CS2 | 42 | PL1 | 2 |
| /CS12 | 43 | PL2 | 3 |

Pinos fixos do conector: +5V no 45 e no 47 (slot 27 e 58); GND no 41 e no 43 (slot 5 e 36). **CLOCK (42) no pino 57 do slot SNES** (CLK1 do Si5351), ver abaixo.

Sem ligação: RSV (5 e 16), /WAIT (7, saída do cartucho que o núcleo não lê), /INT (8), /BUSDIR (10), SW1 (44), SW2 (46), +12V (48), SOUNDIN (49) e -12V (50).

**CLOCK (42): pino 57 do slot SNES, CLK1 do Si5351 (D230, como o PHI2 do Atari 8 bits na D213).** A lista do núcleo diz "CLOCK(PH1) - SNES CPUCLK", mas nas nossas placas (e no HW5) o pino 57 do slot SNES (CPU clock) vem do **Si5351 CLK1**, e o PH1 não chega ao slot SNES (vai ao Mega Drive B19 e ao NES 2). O núcleo só põe PH1 como saída em nível alto. O Si5351 é parte fixa das placas (decisão do usuário, 2026-11-27, D231): a costura do firmware programa o CLK1 em 3,579545 MHz (o relógio do Z80 do MSX) enquanto o núcleo lê ou grava, e o desliga depois. A maioria dos cartuchos de ROM não usa o clock; os de som (SCC, FM) podem usar.

**/IORQ (11), /M1 (9) e /RFSH (6): sem ligação, como no PCB do OSCR (D261).** Os gerbers não têm trilha nesses pinos (nem em 5, 7, 8, 10, 16, 44, 46, 48, 49 e 50), e não há resistor no adaptador. São entradas do cartucho que o núcleo não conduz. Os cartuchos de ROM e os mappers de banco do núcleo decodificam pela memória (/SLTSL, /RD, /WR, /CS1, /CS2, /MERQ), não por porta de E/S; quem usa /IORQ é o chip de som de E/S (o OPLL do FM-PAC nas portas `$7C`/`$7D`), que a leitura não toca. Se um cartucho na bancada mostrar leitura instável com esses pinos soltos, o remédio é um pull-up de 10 kΩ para o +5V em cada um; até lá o adaptador segue o do OSCR.

### Pontos a conferir com o cartucho na mão

- **CLOCK:** conferir no osciloscópio os 3,58 MHz no pino 42 do conector.
- **Conector:** 50 pinos a 2,54 mm (quadro do núcleo); medir a borda do cartucho antes de escolher a peça.
- **Mapper e tamanho:** o cartucho não informa. A base do OSCR (`database/oscr/json/msx.json`) traz o mapper e o índice do tamanho de cada jogo, sem CRC32.
- **SRAM:** só os mappers ASCII8, ASCII16, Game Master 2, HAL Note, Koei e PAC/FM-PAC têm save; o tamanho também vem do PC. A gravação nunca rodou em hardware: fazer backup do save antes.
- A sondagem do firmware (`setCS` do núcleo e 32 bytes de $4000) só separa slot vazio de cartucho; o cabeçalho "AB" é só informativo (nome `MSX` ou `MSX (SEM AB)` no `DETECT`).

<a id="adaptador-trs80"></a>

## Adaptador do TRS-80 Color Computer para o slot SNES (F-20, D248)

**PCB no repositório:** [`adaptadores/trs80/v1.0/`](../../adaptadores/trs80/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** o PCB de sakman55 liga o `E` (pino 6 do conector) ao **pino 57 do slot** (CLK1 do Si5351), não ao +5V que a D248 pedia. O resto bate com a tabela (28 de 28 linhas).

O núcleo `TRS80.cpp` do OSCR usa o barramento do slot SNES só para leitura (mais uma escrita de troca de banco). O endereço de 16 bits sai por PF (A0 a A7) e PK (A8 a A15); os dados D0 a D7 entram por PC, em ordem normal. **/CTS** (PH3) seleciona a ROM em `$C000-$FFFF`: o `readData` do núcleo o baixa, espera 5 NOP, lê PC e o sobe. **/SCS** (PH4) dá o segundo chip do Mind-Roll (32 KB, lido em `$8000`) e, com **R/W** (PH5) baixo, a escrita do número do banco em `$FF40` no Predator (64 KB) e no RoboCop (128 KB): o latch 74LS175 do cartucho trava D0 a D3. O `readROM` pulsa **/RESET** (PH0) por 100 ms antes de ler (o /RESET zera o latch). `PH6`, `TIME` (PJ0), PL e PA ficam altos e **não chegam ao cartucho**. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de borda de 40 posições, 2,54 mm, duas faces: ímpares em cima, pares embaixo).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 40P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/TRS80.cpp` (duas colunas: ímpares à esquerda, pares à direita) e a lista "CONTROL PINS" logo abaixo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_trs80.py` confere o quadro, a lista de controles, o `readData` do núcleo e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (40P) |
|---|---|---|---|
| A0 | 17 | PF0 | 19 |
| A1 | 16 | PF1 | 20 |
| A2 | 15 | PF2 | 21 |
| A3 | 14 | PF3 | 22 |
| A4 | 13 | PF4 | 23 |
| A5 | 12 | PF5 | 24 |
| A6 | 11 | PF6 | 25 |
| A7 | 10 | PF7 | 26 |
| A8 | 9 | PK0 | 27 |
| A9 | 8 | PK1 | 28 |
| A10 | 7 | PK2 | 29 |
| A11 | 6 | PK3 | 30 |
| A12 | 37 | PK4 | 31 |
| A13 | 38 | PK5 | 37 |
| A14 | 39 | PK6 | 38 |
| A15 | 40 | PK7 | 39 |
| D0 | 19 | PC0 | 10 |
| D1 | 20 | PC1 | 11 |
| D2 | 21 | PC2 | 12 |
| D3 | 22 | PC3 | 13 |
| D4 | 50 | PC4 | 14 |
| D5 | 51 | PC5 | 15 |
| D6 | 52 | PC6 | 16 |
| D7 | 53 | PC7 | 17 |
| /RESET | 26 | PH0 | 5 |
| /CTS | 49 | PH3 | 32 |
| /SCS | 18 | PH4 | 36 |
| R/W | 54 | PH5 | 18 |

Pinos fixos do conector: +5V no 9 (slot 27 e 58, 5 V fixo), GND no 33 e no 34 (slot 5 e 36).

**E (6): pino 57 do slot, CLK1 do Si5351 parado em nível alto (D289).** A lista do núcleo diz "E(PH1) - SNES CPUCLK", mas nas nossas placas o pino 57 do slot SNES (CPU clock) é o CLK1 do Si5351 e o PH1 não chega ao slot (vai ao Mega Drive B19 e ao GBA). O núcleo segura o E em nível alto o tempo todo (`cartOn`) e só o baixa por um NOP dentro do `bankSwitch`. A ROM não usa o E na leitura (só o /CTS). No latch dos cartuchos com banco, o CP do 74LS175 fica baixo só com R/W baixo, /SCS baixo e E alto: com o E fixo em alto o CP sobe quando o núcleo sobe o /SCS, com o dado ainda no barramento, e o banco trava do mesmo jeito. É uma dedução do código e do comentário do núcleo, como o `/OE` do Vectrex (D205): conferir em bancada com o Predator ou o RoboCop (os quatro bancos têm que sair diferentes). A D248 prendia o E ao +5V no adaptador; o PCB da comunidade o liga ao pino 57, e a D289 (decisão do usuário) resolve no firmware: a costura deixa o CLK1 desligado e parado em nível alto enquanto o núcleo roda e o devolve ao nível baixo no fim. O alto do Si5351 é o VDDO do módulo, 3,3 V, acima do VIH de 2,0 V da lógica 74LS (conferir em bancada: cerca de 3,3 V no dedo 57). A leitura de 64 e 128 KB recusa (`E_CARTUCHO_IO`) quando o Si5351 não responde; até 32 KB a ROM não usa o E. Plano B, se a bancada reprovar: corte da trilha do dedo 57 e fio do pino 6 ao +5V (`docs/planos/adaptadores-v1.1.md`).

### Pontos a conferir com o cartucho na mão

- **Pinos que o núcleo não conduz:** NC (1 e 2), /HALT (3), /NMI (4), Q (7), /CART (8), SND (35) e /SLENB (40). Os cartuchos ligam /CART ao Q (partida automática no console); sem o Q nada muda na leitura. Se algum cartucho depender do Q para o decodificador, o adaptador tem que prendê-lo no nível certo. **PENDENTE**, depende do cartucho.
- **Tamanho:** o cartucho não informa. A maioria tem de 2 a 16 KB; 32 KB é o Mind-Roll, 64 KB o Predator e 128 KB o RoboCop. Ler a mais repete a ROM (espelho) e o CRC32 não bate com a base.
- A sondagem do firmware (32 bytes de `$C000` com o `readData` do núcleo) só separa slot vazio de cartucho: a ROM do CoCo não tem assinatura fixa.

<a id="adaptador-vic20"></a>

## Adaptador do Commodore VIC-20 para o slot SNES (F-20, D256)

**PCB no repositório:** [`adaptadores/vic20/v1.0/`](../../adaptadores/vic20/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** bate com a tabela (26 de 26 linhas). O PCB de sakman55 também liga o `/RESET` (`X`) ao pino 26 do slot (PH0), que o núcleo deixa em nível alto: o cartucho fica fora do reset, sem efeito na leitura.

O núcleo `VIC20.cpp` do OSCR usa o barramento do slot SNES só para leitura. O endereço sai por PF (A0 a A7) e PK0 a PK5 (A8 a A13; o VIC-20 só usa 14 bits); os dados D0 a D7 entram por PC, em ordem normal. Cada bloco de 8 KB do mapa de memória tem o seu seletor, e o `readROM` do núcleo baixa só o do bloco que está lendo: **/BLK1** (PH3, `$2000-$3FFF`), **/BLK2** (PH4, `$4000-$5FFF`), **/BLK3** (PH5, `$6000-$7FFF`) e **/BLK5** (PH6, `$A000-$BFFF`). O `readData` do núcleo põe o endereço, espera 5 NOP e lê PC. `/RESET` do slot (PH0), PH1, `TIME` (PJ0), PL (A16 a A23) e PA ficam altos e **não chegam ao cartucho**. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de borda de 44 posições, passo de 3,96 mm, duas faces: 1 a 22 na frente, A a Z atrás, sem G, I, O e Q).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 44P 3.96mm pitch connector" no começo de `firmware/oscr/src/cores/VIC20.cpp` (duas colunas: frente com números, trás com letras) e a lista "CONTROL PINS" logo abaixo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_vic20.py` confere o quadro, a lista de controles, o `readData` do núcleo e o pinmap. O OSCR publicou um adaptador (`Commodore.VIC-20.Adapter.zip`, link em `docs/historico/pesquisa-comunidade.md`); ainda não foi baixado para cruzar com esta tabela.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (44P) |
|---|---|---|---|
| A0 | 17 | PF0 | B |
| A1 | 16 | PF1 | C |
| A2 | 15 | PF2 | D |
| A3 | 14 | PF3 | E |
| A4 | 13 | PF4 | F |
| A5 | 12 | PF5 | H |
| A6 | 11 | PF6 | J |
| A7 | 10 | PF7 | K |
| A8 | 9 | PK0 | L |
| A9 | 8 | PK1 | M |
| A10 | 7 | PK2 | N |
| A11 | 6 | PK3 | P |
| A12 | 37 | PK4 | R |
| A13 | 38 | PK5 | S |
| D0 | 19 | PC0 | 2 |
| D1 | 20 | PC1 | 3 |
| D2 | 21 | PC2 | 4 |
| D3 | 22 | PC3 | 5 |
| D4 | 50 | PC4 | 6 |
| D5 | 51 | PC5 | 7 |
| D6 | 52 | PC6 | 8 |
| D7 | 53 | PC7 | 9 |
| /BLK1 | 49 | PH3 | 10 |
| /BLK2 | 18 | PH4 | 11 |
| /BLK3 | 54 | PH5 | 12 |
| /BLK5 | 23 | PH6 | 13 |

Pinos fixos do conector: +5V no 21 (slot 27 e 58, 5 V fixo), GND no 1, no 22, no A e no Z (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **Pinos que o núcleo não conduz:** /RAM1, /RAM2 e /RAM3 (14 a 16), VR/W (17), CR/W (18), IRQ (19), NC (20 e Y), IO2 (T), IO3 (U), PHI2 (V), /NMI (W) e /RESET (X). Cartucho só de ROM não precisa deles. Se algum cartucho tiver lógica ligada ao CR/W ou ao PHI2 (RAM de expansão, por exemplo), o adaptador tem que prender o CR/W em nível alto (leitura). **PENDENTE**, depende do cartucho.
- **Mapa e tamanho:** o cartucho não informa. O padrão de 8 KB é `$A000` (mapa 7) e o de 16 KB é `$6000` + `$A000` (mapa 5); os outros mapas e tamanhos estão na lista do `docs/referencia/protocolo.md`. Mapa errado lê um bloco vazio (o `DETECT` mostra `status` 1).
- A sondagem do firmware (32 bytes do primeiro bloco, com o `/BLK` dele baixo) só separa slot vazio de cartucho; a assinatura "A0CBM" em `$A004` (partida automática) aparece no `name`, mas não é obrigatória.

<a id="adaptador-c64"></a>

## Adaptador do Commodore 64 para o slot SNES (F-20, D257)

**PCB no repositório:** [`adaptadores/c64/v1.0/`](../../adaptadores/c64/v1.0/README.md) (original do OSCR, sem mudança, conferido na D259; F-21, D285).

O núcleo `Commodore64.cpp` do OSCR lê o cartucho pelo barramento do slot SNES. O endereço sai por PF (A0 a A7) e PK (A8 a A15); os dados D0 a D7 entram por PC, em ordem normal (e saem por PC nas escritas de troca de banco). Os seletores da ROM saem pelas linhas de banco do SNES: **/ROML** (PL0, slot 41, `$8000-$9FFF`) e **/ROMH** (PL1, slot 42, `$A000-$BFFF` ou `$E000-$FFFF` no Ultimax); **/IO1** (PL2, `$DE00-$DEFF`) e **/IO2** (PL3, `$DF00-$DFFF`) só baixam nas escritas de troca de banco (`bankSwitch`). **R/W** sai pelo /RD do SNES (PH6) e **/RESET** pelo /RESET (PH0). **/GAME** (PH3, o /CS do SNES) e **/EXROM** (PH4, o /IRQ) são **entradas**: o `readROM` lê os dois (`readPorts`) para saber se o cartucho é Normal ou Ultimax. **PHI2:** com o Si5351 (`clockgen = true` no `user.ini`), o `cartOn` do núcleo liga a saída **CLK1 a 1 MHz** e é ela que chega ao pino 57 do slot SNES (CPU clock); o PH1 que o núcleo pulsa no `bankSwitch` não vai ao slot SNES. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O adaptador não foi desenhado: falta o PCB (conector de borda de 44 posições, passo de 2,54 mm, duas faces: 1 a 22 na frente, A a Z atrás, sem G, I, O e Q).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 44P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Commodore64.cpp` (duas colunas: frente com números, trás com letras) e a lista "CONTROL PINS" logo abaixo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_c64.py` confere o quadro, a lista de controles, o `readData`, os `#define` de ROML, ROMH, IO1 e IO2, a CLK1 do `cartOn`, o pinmap e o pull-up do /IRQ do slot. **Cruzada com o PCB do OSCR** (`Commodore.64.Adapter.zip`, link em `docs/historico/pesquisa-comunidade.md`; D259): as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 33 linhas da tabela; os pinos 4, 6, 12, 13 e D não têm trilha; +5V (2 e 3) vai ao 27 e ao 58, GND (1, 22, A e Z) ao 5 e ao 36. O PCB do OSCR é **passivo** (fotos do zip: só o conector de 44 posições, EDAC 395-044-521-201, sem resistor nem outra peça).

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (44P) |
|---|---|---|---|
| A0 | 17 | PF0 | Y |
| A1 | 16 | PF1 | X |
| A2 | 15 | PF2 | W |
| A3 | 14 | PF3 | V |
| A4 | 13 | PF4 | U |
| A5 | 12 | PF5 | T |
| A6 | 11 | PF6 | S |
| A7 | 10 | PF7 | R |
| A8 | 9 | PK0 | P |
| A9 | 8 | PK1 | N |
| A10 | 7 | PK2 | M |
| A11 | 6 | PK3 | L |
| A12 | 37 | PK4 | K |
| A13 | 38 | PK5 | J |
| A14 | 39 | PK6 | H |
| A15 | 40 | PK7 | F |
| D0 | 19 | PC0 | 21 |
| D1 | 20 | PC1 | 20 |
| D2 | 21 | PC2 | 19 |
| D3 | 22 | PC3 | 18 |
| D4 | 50 | PC4 | 17 |
| D5 | 51 | PC5 | 16 |
| D6 | 52 | PC6 | 15 |
| D7 | 53 | PC7 | 14 |
| /RESET | 26 | PH0 | C |
| PHI2 | 57 | CLK1 | E |
| R/W | 23 | PH6 | 5 |
| /GAME | 49 | PH3 | 8 |
| /EXROM | 18 | PH4 | 9 |
| /ROML | 41 | PL0 | 11 |
| /ROMH | 42 | PL1 | B |
| /IO1 | 43 | PL2 | 7 |
| /IO2 | 44 | PL3 | 10 |

Pinos fixos do conector: +5V no 2 e no 3 (slot 27 e 58, 5 V fixo), GND no 1, no 22, no A e no Z (slot 5 e 36).

### Pontos a conferir com o cartucho na mão

- **/GAME e /EXROM: sem resistor no adaptador (D259).** No C64 as duas linhas têm pull-up na placa-mãe e o cartucho só as aterra; o `cartOn` do núcleo põe PH3 e PH4 como entrada sem pull-up interno. O `readROM` só pergunta se é Ultimax (`readPorts() == 2`: /EXROM alto e /GAME baixo), e para isso basta o pull-up do /EXROM, que **já está na placa**: o pino 18 do slot SNES (/IRQ, PH4) tem 1 kΩ para o 5V em todas as placas com slot SNES (R2; no OSCR é o R1 do `six_slot_adapter`, `pinmap.md`). O /GAME (pino 49, PH3) fica sem pull-up, como no OSCR: com o /EXROM baixo (cartucho Normal) o valor dele não muda a decisão, e no Ultimax o cartucho o aterra. Corrente no cartucho que aterra o /EXROM: 5 mA pelo 1 kΩ.
- **Pinos que o núcleo não conduz:** /IRQ (4), DOTCLK (6), BA (12), /DMA (13) e /NMI (D) ficam soltos, como no PCB do OSCR (sem trilha nesses pinos). Cartuchos de "freezer" (Action Replay, Final Cartridge III, Super Snapshot) puxam /NMI e /IRQ; soltos, não atrapalham a leitura.
- **PHI2 livre a 1 MHz:** no OSCR com o Si5351 o PHI2 corre sozinho, e o `bankSwitch` escreve sem sincronizar com a borda dele. Os cartuchos que travam o banco na borda do PHI2 (Ocean, Magic Desk, Fun Play e outros) dependem de a escrita pegar uma borda; o OSCR faz igual. **PENDENTE**, só a bancada diz.
- **Mapper e tamanho:** o cartucho não informa. `--game NOME` (CLI) e o campo de busca da GUI preenchem os dois pela base (D258). `database/oscr/json/c64.json` traz o mapper e o índice do tamanho de cada jogo (índice da tabela `romSizes` do núcleo: 0 = 4 KB, 1 = 8, 3 = 16, 5 = 32, 6 = 64, 7 = 128, 8 = 256, 9 = 512). O C64-FORTH (12 KB, índice 2) não é aceito como 12: o `readROM` lê 16 KB com esse índice; leia com 16.
- A sondagem do firmware (32 bytes com ROML baixo em `$8000` e 32 com ROMH baixo em `$A000`, ou `$E000` no Ultimax) só separa slot vazio de cartucho; a assinatura "CBM80" em `$8004` (partida automática) e o modo Ultimax aparecem no `name`, mas não são obrigatórios.

<a id="adaptador-jammer"></a>

## Adaptador do Bandai Little Jammer para o slot SNES (F-20, D263)

**PCB no repositório:** [`adaptadores/jammer/v1.0/`](../../adaptadores/jammer/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `LittleJammer.cpp` do OSCR lê a ROM por endereçamento direto, sem troca de banco: o endereço de byte sai por PF (A-1 a A6), PK (A7 a A14) e PL (A15 a A20), ou seja, as linhas A0 a A21 do slot SNES; os dados D0 a D7 entram por PC. O `readData` põe o endereço, baixa **/CE** (PH3) e **/OE** (PH6), lê PC e sobe os dois. **/RESET** (PH0) e **/WE** (PH5) ficam altos o tempo todo (o núcleo não grava). `PH1`, `PH4`, `TIME` (PJ0), PL6, PL7 e PA ficam altos e **não chegam ao cartucho**. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo em todas as placas, sem regulador no adaptador). O tamanho vem sempre do PC: 1, 2 ou 4 MB (a base `database/oscr/json/lj.json` traz o índice de cada jogo; o pino 23, A20, só importa nos de 4 MB). O adaptador não foi desenhado aqui: o da comunidade do OSCR (`jammer` em `docs/historico/pesquisa-comunidade.md`) entra na F-21.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 48P 1.25mm pitch connector" no começo de `firmware/oscr/src/cores/LittleJammer.cpp` (um pino por linha, do lado esquerdo ao direito) e a lista "CONTROL PINS" logo abaixo. O formato é o do WonderSwan, do Pocket Challenge V2 e do Little Jammer Pro, **com outra ligação**: não use o adaptador de um no outro. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_jammer.py` confere o quadro, a lista de controles, o `readData` do núcleo e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (48P) |
|---|---|---|---|
| A-1 | 17 | PF0 | 2 |
| A0 | 16 | PF1 | 3 |
| A1 | 15 | PF2 | 4 |
| A2 | 14 | PF3 | 5 |
| A3 | 13 | PF4 | 6 |
| A4 | 12 | PF5 | 7 |
| A5 | 11 | PF6 | 8 |
| A6 | 10 | PF7 | 9 |
| A7 | 9 | PK0 | 10 |
| A8 | 8 | PK1 | 11 |
| A9 | 7 | PK2 | 12 |
| A10 | 6 | PK3 | 13 |
| A11 | 37 | PK4 | 14 |
| A12 | 38 | PK5 | 15 |
| A13 | 39 | PK6 | 16 |
| A14 | 40 | PK7 | 17 |
| A15 | 41 | PL0 | 18 |
| A16 | 42 | PL1 | 19 |
| A17 | 43 | PL2 | 20 |
| A18 | 44 | PL3 | 21 |
| A19 | 45 | PL4 | 22 |
| A20 | 46 | PL5 | 23 |
| D0 | 19 | PC0 | 26 |
| D1 | 20 | PC1 | 27 |
| D2 | 21 | PC2 | 28 |
| D3 | 22 | PC3 | 29 |
| D4 | 50 | PC4 | 30 |
| D5 | 51 | PC5 | 31 |
| D6 | 52 | PC6 | 32 |
| D7 | 53 | PC7 | 33 |
| /WE | 54 | PH5 | 34 |
| /RESET | 26 | PH0 | 35 |
| /CE | 49 | PH3 | 36 |
| /OE | 23 | PH6 | 37 |

Pinos fixos do conector: +5V no 24 e no 25 (slot 27 e 58, 5 V fixo), GND no 1, no 38, no 47 e no 48 (slot 5 e 36). Sem ligação: NC do 39 ao 46.

### Pontos a conferir com o cartucho na mão

- **Conector:** 48 pinos a 1,25 mm (quadro do núcleo), o mesmo do WonderSwan; medir a borda do cartucho antes de escolher a peça.
- **Tamanho:** o cartucho não informa. Ler a mais repete a ROM (espelho) e o CRC32 não bate; a base `lj.json` não tem CRC32, só o nome e o tamanho.
- **/RESET e /WE altos:** o núcleo nunca os baixa; conferir que o cartucho responde com o /RESET alto desde o `cartOn`.
- A sondagem do firmware (32 bytes de 0 com o `readData` do núcleo) só separa slot vazio de cartucho: a ROM não tem assinatura que o núcleo confira.

<a id="adaptador-vb"></a>

## Adaptador do Nintendo Virtual Boy para o slot SNES (F-20, D264)

**PCB no repositório:** [`adaptadores/vb/v1.0/`](../../adaptadores/vb/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D264; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `VirtualBoy.cpp` do OSCR lê a ROM em palavras de 16 bits: o endereço de palavra sai por PF (A1 a A8), PK (A9 a A16) e PL (A17 a A23), ou seja, as linhas A0 a A22 do slot SNES; os dados D0 a D7 entram por PC e **D8 a D15 por PA**, que chega ao slot SNES pelos pinos de fora (28, 59, 29, 60, 30, 61, 3 e 34). O `readWord` baixa **/CE** (PH3, a ROM) e **/OE** (PH6); a SRAM de 8 KB usa **/CS1** (PH4) baixo, **CS2** (PH0) alto e **/WE0** (PH5) na escrita, com o byte em PA. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo, sem regulador no adaptador). O `checkCart` acha o jogo pelo serial do cabeçalho (tamanho e save); o PC só impõe o tamanho de um cartucho que o OSCR não conhece. O CLK (PH1) não é usado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 60P 2.00mm pitch connector" no começo de `firmware/oscr/src/cores/VirtualBoy.cpp` (ímpares em cima, pares embaixo) e a lista "CONTROL PINS" logo abaixo. O quadro não diz em que bit de PA vai cada um de D8 a D15: a tabela segue o `readWord` (PA vira o byte alto) **e foi cruzada com o PCB do OSCR** (`Nintendo.VirtualBoy.Adapter.zip`, "VirtualBoy Plug-in v0.2, 08-05-2022", link em `docs/historico/pesquisa-comunidade.md`; D264): as ligações dos gerbers de cobre, extraídas com `tools/gerber_net.py` e mapeadas pela posição (dedos de cima 1 a 31 e de baixo 32 a 62; conector com os pares na fileira de baixo, 60 à esquerda, como nas fotos), **batem com as 44 linhas da tabela**. GND (1, 2, 33, 59 e 60) vai ao 5 e ao 36; dos +5V só o 8 tem trilha até o 27 e o 58 (o 36, o 53 e o 54 não têm trilha nos gerbers; o script não segue polígonos). O PCB é passivo, com o conector montado à mão com pinos Harwin M50-390 (2×30, 2,00 mm × 1,6 mm; guia de montagem em PDF no zip). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_vb.py` confere o quadro, a lista de controles, o `readWord` e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (60P) |
|---|---|---|---|
| A1 | 17 | PF0 | 29 |
| A2 | 16 | PF1 | 27 |
| A3 | 15 | PF2 | 25 |
| A4 | 14 | PF3 | 23 |
| A5 | 13 | PF4 | 21 |
| A6 | 12 | PF5 | 19 |
| A7 | 11 | PF6 | 17 |
| A8 | 10 | PF7 | 15 |
| A9 | 9 | PK0 | 18 |
| A10 | 8 | PK1 | 20 |
| A11 | 7 | PK2 | 22 |
| A12 | 6 | PK3 | 24 |
| A13 | 37 | PK4 | 26 |
| A14 | 38 | PK5 | 28 |
| A15 | 39 | PK6 | 30 |
| A16 | 40 | PK7 | 32 |
| A17 | 41 | PL0 | 34 |
| A18 | 42 | PL1 | 13 |
| A19 | 43 | PL2 | 11 |
| A20 | 44 | PL3 | 16 |
| A21 | 45 | PL4 | 14 |
| A22 | 46 | PL5 | 12 |
| A23 | 47 | PL6 | 10 |
| D0 | 19 | PC0 | 39 |
| D1 | 20 | PC1 | 43 |
| D2 | 21 | PC2 | 47 |
| D3 | 22 | PC3 | 51 |
| D4 | 50 | PC4 | 50 |
| D5 | 51 | PC5 | 46 |
| D6 | 52 | PC6 | 42 |
| D7 | 53 | PC7 | 38 |
| D8 | 28 | PA0 | 37 |
| D9 | 59 | PA1 | 41 |
| D10 | 29 | PA2 | 45 |
| D11 | 60 | PA3 | 49 |
| D12 | 30 | PA4 | 52 |
| D13 | 61 | PA5 | 48 |
| D14 | 3 | PA6 | 44 |
| D15 | 34 | PA7 | 40 |
| CS2 | 26 | PH0 | 7 |
| /CE | 49 | PH3 | 31 |
| /CS1 | 18 | PH4 | 6 |
| /WE0 | 54 | PH5 | 3 |
| /OE | 23 | PH6 | 35 |

Pinos fixos do conector: +5V no 8, no 36, no 53 e no 54 (slot 27 e 58, 5 V fixo; ligar os quatro); GND no 1, no 2, no 33, no 59 e no 60 (slot 5 e 36). Sem ligação: nc (4, 5, 9 e 55 a 58), como no PCB do OSCR.

### Pontos a conferir com o cartucho na mão

- **Conector:** 2×30 a 2,00 mm, sem peça pronta: o OSCR monta com pinos Harwin M50-390 e guias de PCB (PDF no zip).
- **Hyper Fighting (4 MB):** o endereçamento é de cima para baixo e só sai certo com todas as linhas de endereço ligadas (A23 incluso); o `readROM` lê as últimas 2 M palavras abaixo de `$1000000` (D264).
- **Ordem dos bytes:** o `readROM` grava o byte alto (PA) primeiro, como o OSCR legado; conferir o CRC32 com a base `vb.json` no primeiro dump.
- **SRAM:** só nos jogos que o `checkCart` conhece com save (8 KB). A gravação nunca rodou em hardware: fazer backup antes.

<a id="adaptador-intv"></a>

## Adaptador do Mattel Intellivision para o slot SNES (F-20, D265)

**PCB no repositório:** [`adaptadores/intellivision/v1.0/`](../../adaptadores/intellivision/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D265; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O cartucho do Intellivision não tem linhas de endereço: o barramento é multiplexado, com o endereço e o dado nas mesmas 16 linhas **DB0 a DB15**, e o ciclo é comandado por três sinais do processador (BDIR, BC1 e BC2). O núcleo `Intellivision.cpp` do OSCR põe o endereço em PC (DB0 a DB7) e **PA (DB8 a DB15)**, dá o comando BAR, depois NACT e DTB, e lê a palavra de volta pelas mesmas portas. PA chega ao slot SNES pelos pinos de fora (28, 59, 29, 60, 30, 61, 3 e 34), como no Virtual Boy. **BDIR** vai no PH6, **BC1** no PH4, **BC2** no PH5 e **/MSYNC** no PH3 (o mapper 4, USCF Chess, lê o primeiro trecho com /MSYNC baixo). O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo, sem regulador no adaptador). RESET (PH0) e MCLK (PH1) não vão ao cartucho (ficam em GND dentro dele). O PF, o PK e o PL ficam em nível alto e não são usados.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 44P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/Intellivision.cpp` (pares em cima, ímpares embaixo) e a lista "CONTROL PINS" logo abaixo; o núcleo diz que BDIR, BC1 e BC2 só vão nos pinos ímpares. A tabela **foi cruzada com o PCB do OSCR** (`Mattel.Intellivision.Adapter.zip`, gerbers de 21/06/2022, link em `docs/historico/pesquisa-comunidade.md`; D265): as ligações dos gerbers de cobre, extraídas com `tools/gerber_net.py` e mapeadas pela posição (dedos do SNES em cima 1 a 31 e embaixo 32 a 62; conector de borda montado em straddle, pares na face de cima e ímpares na de baixo, 43 e 44 do lado do pino 1 do SNES), **batem com as 20 linhas da tabela**, com o +5V (43) no 27 e no 58 e os GND (1, 2, 20, 22, 24, 26, 28 e 44) no 5 e no 36. Os pinos pares de BDIR, BC1 e BC2 e os outros sinais do console ficam sem trilha, como diz o núcleo. O PCB é passivo, com o conector EDAC 395-044-521-201 (2×22, 2,54 mm). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). `python3 tools/check_adaptador_intv.py` confere o quadro, a lista de controles, o `readData` e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (44P) |
|---|---|---|---|
| DB0 | 19 | PC0 | 33 |
| DB1 | 20 | PC1 | 31 |
| DB2 | 21 | PC2 | 27 |
| DB3 | 22 | PC3 | 21 |
| DB4 | 50 | PC4 | 17 |
| DB5 | 51 | PC5 | 13 |
| DB6 | 52 | PC6 | 9 |
| DB7 | 53 | PC7 | 5 |
| DB8 | 28 | PA0 | 7 |
| DB9 | 59 | PA1 | 11 |
| DB10 | 29 | PA2 | 15 |
| DB11 | 60 | PA3 | 19 |
| DB12 | 30 | PA4 | 23 |
| DB13 | 61 | PA5 | 25 |
| DB14 | 3 | PA6 | 29 |
| DB15 | 34 | PA7 | 35 |
| /MSYNC | 49 | PH3 | 3 |
| BC1 | 18 | PH4 | 41 |
| BC2 | 54 | PH5 | 39 |
| BDIR | 23 | PH6 | 37 |

Pinos fixos do conector: +5V no 43 (slot 27 e 58, 5 V fixo); GND no 1, no 2, no 20, no 22, no 24, no 26, no 28 e no 44 (slot 5 e 36). Sem ligação, como no PCB do OSCR: CBLNK (4), EXT AUD (6), EXT VID (8), MCLK (10), RESET (12), SR1 (14), VOICE (16 e 18), /BUSAK (30) e os pares de BC1, BC2 e BDIR (32, 34, 36, 38, 40 e 42).

### Pontos a conferir com o cartucho na mão

- **Conector:** borda de 44 contatos a 2,54 mm (EDAC 395-044-521-201 nos protótipos do OSCR), montado em straddle na borda do PCB.
- **Mapper e tamanho:** o cartucho não diz nenhum dos dois; vêm do PC ou da busca na base `int.json`. Com o par errado o arquivo sai com trechos vazios ou repetidos.
- **Tempo do barramento:** o `readData` espera cinco NOPs (cerca de 312 ns) entre os comandos; conferir o CRC32 com a base no primeiro dump.
- **WSML Baseball (mapper 1, 48 KB):** o núcleo troca o banco do ECS com uma escrita (`ecsBank`); é a única escrita no cartucho.

<a id="adaptador-pce"></a>

## Adaptador do PC Engine / TurboGrafx-16 para o slot SNES (F-20, D267)

**PCB no repositório:** [`adaptadores/pce/v1.0/`](../../adaptadores/pce/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D267; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `PCEngine.cpp` do OSCR usa o barramento do próprio slot SNES, sem nada multiplexado: **A0 a A7 em PF, A8 a A15 em PK e A16 a A19 em PL0 a PL3**, **/CS no PL4**, D0 a D7 em PC, **RD no PH3** (o pino 49 do slot, o /CART do SNES), **WR no PH5**, RESET no PH0 e /IRQ no PH4 (entrada com pull-up). O `cartOn` deixa PL5, PL6 e PL7 como entradas com pull-up e o `set_address` não mexe neles: as três posições ligadas a eles ficam em nível alto. O cartão é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo, sem regulador no adaptador). O PG1 (reset do CIC) fica alto no `cartOn` e não vai ao cartão. O modo **HuCard** inverte a ordem dos bits do dado em software (`read_byte`), o **TurboChip** lê como vem: a placa corrigida liga D0 a D7 na ordem, e os cartões japoneses (HuCard) são lidos no modo HuCard.

### Fonte (conferida)

O núcleo não tem quadro de pinagem: a tabela saiu **dos gerbers dos PCBs da comunidade** na discussão `sanni/cartreader#345` ("Made SEGA MARK3 to MD adapter and PCE adapter GERBER data for V3", lida em 2026-11-29), com `tools/gerber_net.py` e o mapeamento pela posição (dedos do SNES em cima 1 a 31 e embaixo 32 a 62, da esquerda para a direita, pulando os dois entalhes; o 5 e o 36 dão GND e o 27 e o 58 dão +5V, o que confirma o sentido). Três arquivos:

- `PCE_adapter_GERBER.zip` (Ryurron, 2022-03-14, SHA-256 `b73361158ce4f2d7aa40844489abf6a322553afa3e03f3d3bc215f7c5dd6a5a6`): **D0 a D7 invertidos** (posições 16 a 24 ligadas a D7 até D0). A discussão registra o efeito: com esse PCB o HuCard só lia no modo "TurboChip" (higashis, 2022-04-29).
- `PCE_adapter_GERBER_2.zip` (higashis, 2022-04-30, "I fixed it", SHA-256 `cf269feaf02bd4f6f78084f46b58c80edb6778b4d98645f9c7910b4998663a91`): a correção. **As 38 posições batem com a tabela abaixo**, com o GND (21) ligado por trilha ao 5 e ao 36.
- `PCE_GERBER_220823.zip` (SAVE-THE-HERO, 2022-08-23, CC BY 4.0, "tested OK" em 2022-10-04, SHA-256 `4207ec3c111520e893beee814517c13d3dfc55f1032fce944a891cc47097f2e1`): **as mesmas 37 ligações por trilha**; o GND (21) vai pelo plano de terra, que o script não segue.

A conferência também cruzou cada posição com o `pinmap.md` do slot SNES e com as portas que o núcleo usa (`cartOn`, `pin_read_write`, `set_address`, `read_byte`, `write_byte`): todo pino ligado é um que o núcleo conduz ou lê. O conector é o de **38 contatos** do console (furos de 1,0 mm em duas fileiras defasadas, 1,27 mm entre posições vizinhas); a numeração da tabela é a **posição no PCB**, 1 = o furo da esquerda com o PCB visto de cima e os dedos do SNES para baixo (o do +5V); a numeração oficial do HuCard não foi conferida e não é usada aqui. `python3 tools/check_adaptador_pce.py` confere a tabela contra o pinmap e o núcleo; com `--gerbers DIR` (os gerbers do higashis) refaz a extração. Os nomes dos sinais são os do uso no núcleo (por exemplo, RD é a linha que o núcleo leva a 0 para ler); PL5, PL6 e PL7 são só o nome da porta.

| Sinal | Pino do slot SNES | Porta AVR | Posição no conector (38) |
|---|---|---|---|
| /IRQ | 18 | PH4 | 2 |
| RESET | 26 | PH0 | 3 |
| PL5 | 46 | PL5 | 4 |
| WR | 54 | PH5 | 5 |
| A18 | 43 | PL2 | 6 |
| A17 | 42 | PL1 | 7 |
| A14 | 39 | PK6 | 8 |
| A13 | 38 | PK5 | 9 |
| A8 | 9 | PK0 | 10 |
| A9 | 8 | PK1 | 11 |
| A11 | 6 | PK3 | 12 |
| RD | 49 | PH3 | 13 |
| A10 | 7 | PK2 | 14 |
| /CS | 45 | PL4 | 15 |
| D0 | 19 | PC0 | 16 |
| D1 | 20 | PC1 | 17 |
| D2 | 21 | PC2 | 18 |
| D3 | 22 | PC3 | 19 |
| D4 | 50 | PC4 | 20 |
| D5 | 51 | PC5 | 22 |
| D6 | 52 | PC6 | 23 |
| D7 | 53 | PC7 | 24 |
| A0 | 17 | PF0 | 25 |
| A1 | 16 | PF1 | 26 |
| A2 | 15 | PF2 | 27 |
| A3 | 14 | PF3 | 28 |
| A4 | 13 | PF4 | 29 |
| A5 | 12 | PF5 | 30 |
| A6 | 11 | PF6 | 31 |
| A7 | 10 | PF7 | 32 |
| A12 | 37 | PK4 | 33 |
| A15 | 40 | PK7 | 34 |
| A16 | 41 | PL0 | 35 |
| A19 | 44 | PL3 | 36 |
| PL6 | 47 | PL6 | 37 |
| PL7 | 48 | PL7 | 38 |

Pinos fixos: +5V na posição 1 (slot 27 e 58, 5 V fixo); GND na 21 (slot 5 e 36). Todas as 38 posições têm ligação.

### Pontos a conferir com o cartão na mão

- **Conector:** o de 38 contatos do PC Engine (a discussão cita o da JT Studios e o de um adaptador da GAMEBANK-web); PCB de 1,2 mm, como os outros do slot SNES.
- **Modo:** HuCard japonês no modo HuCard e TurboChip americano no TurboChip, com a placa corrigida. Se o CRC32 não bater com a base `pce.json`, tente o outro modo: a placa pode ser a de dados invertidos.
- **Tamanho:** o `detect_rom_size` do núcleo acha 16, 32, 128, 256, 384, 512, 768 ou 1024 KB pelo espelhamento e reconhece o Street Fighter II' (2560 KB, com troca de banco), o Populous, o Dinoforce e a Super System Card 3.0; se o CRC32 não bater, `--prg 1024` força o tamanho, como no menu do OSCR.
- **Tennokoe Bank:** a leitura e a gravação desligam as interrupções e destravam a RAM com a sequência do núcleo; nunca rodou.
- **Repro de flash (HuCard regravável, D305):** o `rom-write` usa o `WR` (PH5) do slot; num repro, conferir que ele chega ao /WE da flash antes da primeira gravação.

<a id="adaptador-ws"></a>

## Adaptador do Bandai WonderSwan para o slot SNES (F-20, D268)

**PCB no repositório:** [`adaptadores/ws/v1.0/`](../../adaptadores/ws/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**Conferência (D288):** bate com a tabela em 43 das 44 linhas. O `CLK` (C47) não vai direto a um dedo: passa por um jumper de solda de 3 pads, com o pino 1 do slot (CLK0 do Si5351) de um lado e o **pino 33 (PE5)** do outro. **Fechar o jumper do lado do pino 33** (o fork usa o PE5, D268); do lado do pino 1 o cartucho recebe o relógio do Si5351. O VDD (C24, C25) vai direto ao 5 V do slot, como a nota abaixo diz: precisa do regulador de 3,3 V.

O núcleo `WonderSwan.cpp` do OSCR (WonderSwan, WonderSwan Color e Benesse Pocket Challenge V2) usa o barramento do slot SNES com **dados de 16 bits**: o endereço de byte sai por PF (A-1 a A6), PK (A7 a A14) e PL0 a PL3 (A15 a A18), D0 a D7 entram por PC e **D8 a D15 por PA** (as linhas PA0 a PA7 do slot, que no SNES são o barramento B). Os controles: **/RST** no PH0, **/CART** no PH3, **/MMC** no PH4 (acesso às portas do MMC, com /CART baixo junto), **/WE** no PH5, **/OE** no PH6, **CLK** no PE5 (o núcleo gera os 384 kHz do console em software, `pulseCLK`), **/IO** no PE4 (entrada com pull-up; o MMC de 2003 responde nele durante o destrave) e **INT** no PG5 (entrada com pull-up, alarme do relógio). PL4 a PL7 saem do `cartOn` como saídas (em nível baixo, pelo `PORTL = (addr >> 16) & 0x0F`) e **não chegam ao cartucho**. O cartucho tem MMC: o `cartOn` faz o destrave do MMC2003 e confere o cabeçalho do fim da ROM antes de qualquer leitura; a ROM é lida em bancos de 64 KB pela porta `$C2`, a SRAM em bancos de 64 KB pela porta `$C1` (8 bits, em D0 a D7) e a EEPROM serial pelas portas `$C4` a `$C8` do MMC.

**CLK no PE5:** o upstream novo usa o PE3 se `OPTION_WS_ADAPTER_V2` não estiver definida, e o `config.d` dele nunca a define; o `Config.h` legado a liga no HW4 e no HW5 ("USE PE5 as CLK"). O slot SNES das placas daqui (como o do HW5) tem o PE5 no pino 33 e não tem o PE3: o fork usa o PE5 (D268).

### Tensão: 3,3 V (mesmo problema do Neo Geo Pocket, do Supervision, do Pokémon Mini e do V.Smile)

O núcleo pede 3,3 V (`setVoltage(k3V3)`) e o quadro do cartucho rotula C24 e C25 como "VDD (+3.3v)". O VCC do slot SNES é **5 V fixo em todas as placas**: ligar o VDD do cartucho direto a ele pode estragar o cartucho. O adaptador precisa do próprio regulador de 3,3 V (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores), alimentado pelo 5 V do slot (27 e 58) e ligado a C24 e C25. Os sinais do Mega são de 5 V em qualquer caso (D140), como anotado para o Neo Geo Pocket.

**Feito (D303):** [`adaptadores/ws/v1.1/`](../../adaptadores/ws/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge pinout, 48P 1.25mm pitch connector" no começo de `firmware/oscr/src/cores/WonderSwan.cpp` (igual ao do `WS.ino` legado), com os controles tirados do próprio código: `cartOn` (direções e pull-ups), `writeBytePort`/`readBytePort` (`CART(PH3)`, `MMC(PH4)`, `WE(PH5)`, `OE(PH6)`), `unlockMMC2003` (`RST(PH0)`) e `readWord` (`PORTF`, `PORTK`, `PORTL & 0x0F`, `PINA << 8 | PINC`). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES); as placas `snes`, `16_bits` e `completa` têm os mesmos pinos 2, 32 e 33. Não abri o adaptador da comunidade (`ws` em `docs/historico/pesquisa-comunidade.md`, PR `sanni/cartreader#337`): a tabela vem só do núcleo e do pinmap, e o PCB dele entra na F-21. `python3 tools/check_adaptador_ws.py` confere o quadro, os controles no código, o CLK no PE5 e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (48P) |
|---|---|---|---|
| A-1 | 17 | PF0 | C26 |
| A0 | 16 | PF1 | C27 |
| A1 | 15 | PF2 | C28 |
| A2 | 14 | PF3 | C29 |
| A3 | 13 | PF4 | C13 |
| A4 | 12 | PF5 | C12 |
| A5 | 11 | PF6 | C11 |
| A6 | 10 | PF7 | C10 |
| A7 | 9 | PK0 | C6 |
| A8 | 8 | PK1 | C5 |
| A9 | 7 | PK2 | C3 |
| A10 | 6 | PK3 | C4 |
| A11 | 37 | PK4 | C9 |
| A12 | 38 | PK5 | C7 |
| A13 | 39 | PK6 | C8 |
| A14 | 40 | PK7 | C2 |
| A15 | 41 | PL0 | C33 |
| A16 | 42 | PL1 | C32 |
| A17 | 43 | PL2 | C31 |
| A18 | 44 | PL3 | C30 |
| D0 | 19 | PC0 | C23 |
| D1 | 20 | PC1 | C22 |
| D2 | 21 | PC2 | C21 |
| D3 | 22 | PC3 | C20 |
| D4 | 50 | PC4 | C19 |
| D5 | 51 | PC5 | C18 |
| D6 | 52 | PC6 | C17 |
| D7 | 53 | PC7 | C16 |
| D8 | 28 | PA0 | C34 |
| D9 | 59 | PA1 | C35 |
| D10 | 29 | PA2 | C36 |
| D11 | 60 | PA3 | C37 |
| D12 | 30 | PA4 | C38 |
| D13 | 61 | PA5 | C39 |
| D14 | 3 | PA6 | C15 |
| D15 | 34 | PA7 | C14 |
| /RST | 26 | PH0 | C40 |
| /IO | 32 | PE4 | C41 |
| /MMC | 18 | PH4 | C42 |
| /OE | 23 | PH6 | C43 |
| /WE | 54 | PH5 | C44 |
| /CART | 49 | PH3 | C45 |
| INT | 2 | PG5 | C46 |
| CLK | 33 | PE5 | C47 |
| GND | 5 e 36 | - | C1 e C48 |
| VCC | 27 e 58 | - | C24 e C25 |

Pinos fixos do conector: VDD (3,3 V do LDO do adaptador, ver acima) no C24 e no C25; GND no C1 e no C48 (slot 5 e 36). Todos os 48 pinos têm ligação.

### Pontos a conferir com o cartucho na mão

- **Conector:** 48 pinos a 1,25 mm (quadro do núcleo), o mesmo formato do Little Jammer, do Little Jammer Pro e do Pocket Challenge V2, **com outra ligação**: não use o adaptador de um no outro. Medir a borda do cartucho antes de escolher a peça e conferir de que lado fica o C1.
- **Dados de 16 bits:** D8 a D15 vão para PA0 a PA7 (pinos 28, 59, 29, 60, 30, 61, 3 e 34 do slot), espalhados pelas duas fileiras; conferir a ordem com o multímetro antes do primeiro cartucho.
- **Nível de 5 V nos sinais:** o cartucho é de 3,3 V e o Mega conduz 5 V (D140), como no Neo Geo Pocket; medir a corrente do LDO com o cartucho no primeiro teste.
- **Sem cartucho** o `cartOn` tenta 32 vezes destravar o MMC e ler o cabeçalho e termina em erro: o `DETECT` dá `status` 1 e a leitura `ERRO 0x0003`.
- **WonderWitch:** o núcleo reconhece o cartucho e o `readROM` confere o checksum só dos dois últimos bancos; a gravação do sistema operacional é o `rom-write` (D306).

<a id="adaptador-pcw"></a>

## Adaptador do Benesse Pocket Challenge W para o slot SNES (F-20, D269)

**PCB no repositório:** [`adaptadores/pcw/v1.0/`](../../adaptadores/pcw/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido contra os gerbers na D288; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `PocketChallengeW.cpp` do OSCR usa o barramento do slot SNES com o **endereço baixo multiplexado**: o `read_rom_byte` põe A16 a A21 em PL0 a PL5 e A8 a A15 em PK, põe A0 a A7 em PC com **LE** (PH0) alto e baixa o LE (o HC573 do cartucho trava o byte baixo); depois baixa **OE** (PH6), solta PC como entrada com pull-up, espera 5 µs e lê D0 a D7 em PC. As entradas **1A** (PH3) e **1B** (PH4) vão à porta NAND 7W00F do cartucho: as duas altas = ROM; 1A baixo = SRAM (LH5164A); 1B baixo = RAM interna e I/O da CPU, onde o multi-pack troca o banco (escrita em $FFFF). **WE** (PH5) grava a SRAM e o registrador de banco. `PH1` e `TIME` (PJ0) vão a nível alto e **não chegam ao cartucho**; PL6, PL7 e PA também não. O cartucho é de 5 V (`setVoltage(k5V)`; o slot SNES é 5 V fixo, sem regulador no adaptador). O tamanho o núcleo acha sozinho: o `check_multi` lê os valores de troca de banco em $3FFA a $3FFF (multi-pack de etiqueta amarela, 2 ou 4 MB) e o `detect_rom_size` procura o espelho em 1 ou 2 MB (single-pack de 1, 2 ou 4 MB).

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 38P 1.27mm pitch connector" no começo de `firmware/oscr/src/cores/PocketChallengeW.cpp` e a lista "CONTROL PINS" logo abaixo (LE no RST, 1A no /CS, 1B no /IRQ, WE no /WR e OE no /RD do slot SNES). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). Não vi desenho de adaptador da comunidade para o Pocket Challenge W: a tabela vem só do núcleo e do pinmap. `python3 tools/check_adaptador_pcw.py` confere o quadro, a lista de controles, o `read_rom_byte` do núcleo e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (38P) |
|---|---|---|---|
| AD0 | 19 | PC0 | 3 |
| AD1 | 20 | PC1 | 4 |
| AD2 | 21 | PC2 | 5 |
| AD3 | 22 | PC3 | 6 |
| AD4 | 50 | PC4 | 7 |
| AD5 | 51 | PC5 | 8 |
| AD6 | 52 | PC6 | 9 |
| AD7 | 53 | PC7 | 10 |
| A8 | 9 | PK0 | 11 |
| A9 | 8 | PK1 | 12 |
| A10 | 7 | PK2 | 13 |
| A11 | 6 | PK3 | 14 |
| A12 | 37 | PK4 | 15 |
| A13 | 38 | PK5 | 16 |
| A14 | 39 | PK6 | 17 |
| A15 | 40 | PK7 | 18 |
| A16 | 41 | PL0 | 19 |
| A17 | 42 | PL1 | 20 |
| A18 | 43 | PL2 | 21 |
| A19 | 44 | PL3 | 22 |
| A20 | 45 | PL4 | 23 |
| A21 | 46 | PL5 | 24 |
| 1B | 18 | PH4 | 26 |
| 1A | 49 | PH3 | 27 |
| OE | 23 | PH6 | 28 |
| WE | 54 | PH5 | 29 |
| LE | 26 | PH0 | 30 |

Pinos fixos do conector: VCC no 1 e no 33 (slot 27 e 58, 5 V fixo), GND no 2 e no 34 (slot 5 e 36). Sem ligação: 25, 31, 32 e 35 a 38 (NC no quadro; 25, 31 e 32 são pinos da CPU do console, 36 e 37 o VCC da CPU e o GND do console).

### Pontos a conferir com o cartucho na mão

- **Conector:** 38 pinos a 1,27 mm (quadro do núcleo); medir a borda do cartucho e conferir de que lado fica o pino 1 (o quadro desenha o lado de cima do cartucho à esquerda e a borda à direita).
- **SRAM:** o núcleo lê e grava sempre 32 KB (0 a $7FFF), mas a LH5164A é de 8 KB (64 Kbit): o arquivo pode vir com o mesmo conteúdo quatro vezes. O cartucho não diz se tem SRAM.
- **Multi-pack:** valores de troca de banco que o núcleo não conhece (fora de $28/$2E e $20/$31) viram 4 MB com aviso, como no OSCR; conferir o CRC32 com a base `pcw.json` (80 jogos).
- A sondagem do firmware (32 bytes de 0 com o `read_rom_byte` do núcleo) só separa slot vazio de cartucho.

<a id="adaptador-jammerpro"></a>

## Adaptador do Bandai Little Jammer Pro para o slot SNES (F-20, D272)

**PCB no repositório:** [`adaptadores/jammerpro/v1.0/`](../../adaptadores/jammerpro/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D272; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `LittleJammerPro.cpp` do OSCR lê duas flashes SPI do cartucho (U1 e U2: MX25L4005, MX25L1605, MX25L3205 ou MX25L6405) sem barramento de endereço: cada chip tem /CS, SI (comando e endereço, um bit por vez) e oito saídas PO0 a PO7, e os dois dividem o **SCLK**, que o núcleo pulsa por software. O `readROM` manda o RDID (0x9F) em modo serial e lê a resposta no SO (PO7); se o chip não responde, manda 0x55 (modo paralelo) e lê o ID pelas oito saídas. Depois lê U1 e então U2 num arquivo só: o MX25L4005 em modo serial (512 KB, um bit por pulso no SO), os outros em modo paralelo (2, 4 ou 8 MB, um byte por pulso). O U1 entra por **PF** (as linhas A0 a A7 do slot SNES) e o U2 por **PC** (D0 a D7). Controles do U1: /CS no PK0, SI no PK1, WP#/ACC no PK2 e HOLD# no PH4; do U2: HOLD# no PH0, SI no PH3, WP#/ACC no PH5 e /CS no PH6. S1 a S4 (PK4 a PK7, entradas com pull-up) são ligados ao GND no cartucho e o núcleo não os lê. HOLD# e WP#/ACC ficam altos (o cartucho tem pull-up no HOLD# e pull-down no WP#). `PK3`, `TIME` (PJ0), PL e PA1 a PA7 saem do `cartOn` como saídas altas e **não chegam ao cartucho**.

### Achado: o SCLK do núcleo não chega ao slot SNES (D272)

O núcleo pulsa o SCLK no **PH1** ("SCLK(PH1) - SNES CPUCLK"), e o adaptador da comunidade liga os quatro pinos de SCLK do conector (6, 7, 27 e 28) ao **pino 57** do slot SNES. Aqui o pino 57 é o `CPU_Clock_57`, ligado ao **CLK1 do Si5351** (`boards/16_and_8_bits/docs/pinmap.md`), e o PH1 só está nos slots Mega Drive (B19) e GBA (pino 2), como no HW5 (no esquema do HW5 o D16 vai só ao J3.29 e ao slot GBA; o CLK1 vai ao J4.31). É o mesmo caso do `/OE` do Vectrex (D205), mas aqui o sinal não é fixo: sem ele nada é lido. **Decisão do usuário (2026-12-04): o fork pulsa o SCLK no PA0** (pino 28 do slot SNES, uma das linhas de dados altas que este núcleo deixa sem uso), sob `#if OSCR_DUMPER` (macros `SCLK_LOW`, `SCLK_HIGH` e `SCLK_TOGGLE` do núcleo). O adaptador daqui liga os pinos 6, 7, 27 e 28 do conector ao pino 28 do slot; **o pino 57 fica sem ligação**. O adaptador da comunidade não serve nas placas daqui sem cortar a trilha do pino 57 e ligar um fio ao 28 (e também lhe falta o regulador, ver abaixo).

### Tensão: 3,3 V (mesmo problema do Neo Geo Pocket, do Supervision, do Pokémon Mini, do V.Smile e do WonderSwan)

O núcleo pede 3,3 V (`setVoltage(k3V3)`) e o quadro do cartucho rotula os quatro VCC como "VCC (+3V)". O VCC do slot SNES é **5 V fixo em todas as placas**: ligar os VCC do cartucho direto a ele pode estragar o cartucho. O adaptador precisa do próprio regulador de 3,3 V (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores), alimentado pelo 5 V do slot (27 e 58) e ligado aos pinos 23 a 26 do conector. O adaptador da comunidade liga esses pinos direto ao 27 e ao 58 (o HW5 põe 3,3 V ali pelo VSelect). Os sinais do Mega são de 5 V em qualquer caso (D140), como anotado para o Neo Geo Pocket; as MX25L não toleram 5 V nas entradas pela folha de dados, então este é o adaptador de 3,3 V com mais risco: medir antes do primeiro cartucho.

**Feito (D303):** [`adaptadores/jammerpro/v1.1/`](../../adaptadores/jammerpro/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 48P 1.25mm pitch connector" no começo de `firmware/oscr/src/cores/LittleJammerPro.cpp` (um pino por linha, do lado esquerdo ao direito) e a lista "CONTROL PINS" e "DATA PINS" logo abaixo. O formato é o do WonderSwan, do Pocket Challenge V2 e do Little Jammer, **com outra ligação**: não use o adaptador de um no outro. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). **Cruzada com o PCB da comunidade** (`jammerpro` em `docs/historico/pesquisa-comunidade.md`, `Bandai.Little.Jammer.Pro.Adapter.zip`, SHA-256 `8b3f593c886f2c45c860e79177599217e7d5cde41f250d7e80febacab6acef21`; gerbers `littlejammerpro.GTL` e `.GBL` lidos com `tools/gerber_net.py`, aberturas 10 e 11): todas as ligações batem, menos o SCLK (57 lá, 28 aqui) e o VCC (5 V direto lá, LDO aqui). O conector desse PCB é o de um WonderSwan desmontado ("Cart Connector Info.txt"). `python3 tools/check_adaptador_jammerpro.py` confere o quadro, as listas de controle e dados, o SCLK do fork e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pinos do conector (48P) |
|---|---|---|---|
| U1_WP#/ACC | 7 | PK2 | 5 |
| SCLK | 28 | PA0 | 6, 7, 27, 28 |
| U1_SI | 8 | PK1 | 8, 9 |
| U1_SO/PO7 | 10 | PF7 | 10, 11 |
| U1_PO6 | 11 | PF6 | 12 |
| U1_PO5 | 12 | PF5 | 13 |
| U1_PO4 | 13 | PF4 | 14 |
| U1_PO3 | 14 | PF3 | 15 |
| U1_PO2 | 15 | PF2 | 16 |
| U1_PO1 | 16 | PF1 | 17 |
| U1_PO0 | 17 | PF0 | 18 |
| U1_CS# | 9 | PK0 | 19, 20 |
| U1_HOLD# | 18 | PH4 | 21, 22 |
| U2_SI | 49 | PH3 | 29, 30 |
| U2_SO/PO7 | 53 | PC7 | 31, 32 |
| U2_PO6 | 52 | PC6 | 33 |
| U2_PO5 | 51 | PC5 | 34 |
| U2_PO4 | 50 | PC4 | 35 |
| U2_PO3 | 22 | PC3 | 36 |
| U2_PO2 | 21 | PC2 | 37 |
| U2_PO1 | 20 | PC1 | 38 |
| U2_PO0 | 19 | PC0 | 39 |
| U2_CS# | 23 | PH6 | 40, 41 |
| U2_HOLD# | 26 | PH0 | 42, 43 |
| U2_WP#/ACC | 54 | PH5 | 44 |
| S1 | 37 | PK4 | 3 |
| S2 | 38 | PK5 | 4 |
| S3 | 39 | PK6 | 45 |
| S4 | 40 | PK7 | 46 |
| GND | 5 e 36 | - | 1, 2, 47 e 48 |
| VCC | 27 e 58 | - | 23, 24, 25 e 26 |

Pinos fixos do conector: VCC no 23, no 24, no 25 e no 26 (3,3 V do LDO do adaptador, ver acima); GND no 1, no 2, no 47 e no 48 (slot 5 e 36). Todos os 48 pinos têm ligação. Sem ligação no slot: o pino 57 (CLK1 do Si5351).

### Pontos a conferir com o cartucho na mão

- **Conector:** 48 pinos a 1,25 mm (quadro do núcleo), o mesmo formato do WonderSwan; o da comunidade usa o conector tirado de um WonderSwan. Medir a borda do cartucho e conferir de que lado fica o pino 1.
- **SCLK no PA0:** conferir com o multímetro que os pinos 6, 7, 27 e 28 do conector vão ao pino 28 do slot e que o 57 está solto.
- **Nível de 5 V nos sinais:** o cartucho é de 3,3 V e o Mega conduz 5 V (D140); medir a corrente do LDO com o cartucho no primeiro teste.
- **Tamanho:** o firmware acha os dois chips pelo ID antes de ler (o `DETECT` mostra o tamanho total, de 512 KB a 16 MB). Os cartuchos de teste do OSCR têm só um 25L1605 (2 MB) na PCB B1043-02A; a B1043-03B tem 25L4005 (512 KB) e 25L6405 (8 MB). Sem ID nos dois chips o `DETECT` dá `status` 1; só o U2 com ID dá `status` 4 e a leitura segue (2 MB do U1 pelo modo paralelo, como o OSCR, e depois o U2).
- Não há base de jogos com CRC32 para o Little Jammer Pro: conferir lendo duas vezes (`dump --twice`).

<a id="adaptador-ti99"></a>

## Adaptador do Texas Instruments TI-99/4A para o slot SNES (F-20, D273)

**PCB no repositório:** [`adaptadores/ti99/v1.0/`](../../adaptadores/ti99/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D273; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `TI99.cpp` do OSCR lê duas memórias do cartucho. A **CROM** ($6000-$7FFF) está num barramento comum: o endereço sai por PF (bits 0 a 7) e PK0 a PK4 (bits 8 a 12; $6000 é decodificado no cartucho pelo **/ROMS**, PH6), os dados entram por PC, **/WE** (PH5) faz a troca de banco (escrita em $6000, $6002... ou $6FFE no MBX). Os **GROMs** (3 a 7, 6 KB cada) têm endereço e dado multiplexados em D0 a D7, com o clock **GRC**, a seleção **/GS** (PH3), a direção **DBIN** (PH4), o modo **A14/MO** (PF1) e o **GR** (GROM ready, PL0, entrada). **/RESET** no PH0. O TI-99 numera os bits ao contrário (A0 e D0 são os mais significativos): o adaptador liga A15 ao bit 0 do endereço (PF0) e D7 ao bit 0 do dado (PC0), como no quadro do núcleo ("PCB ADAPTER WIRED FOR DIFFERENCE"). `PJ0`, PL1 a PL6, PK5 a PK7 e PA0 a PA7 saem do `cartOn` como saídas e **não chegam ao cartucho**; o PL7 é o GRC do fork (ver abaixo). O cartucho é de 5 V (`setVoltage(k5V)`).

### Achado: o GRC do núcleo não chega ao slot SNES (D273, D290)

O núcleo pulsa o GRC no **PH1** ("GRC(PH1) - SNES CPUCLK") e o PCB da comunidade liga o pino 27 do conector ao **pino 57** do slot SNES, que aqui (e no HW5) é o CLK1 do Si5351; o PH1 não chega ao slot (mesmo caso do SCLK do Little Jammer Pro, D272). A D273 pôs o GRC no PA0 (pino 28 do slot), mas o PCB da comunidade só tem os 46 dedos do meio (5 a 27 e 36 a 58), sem o 28. **Decisão do usuário (2026-12-07, D290): o fork pulsa o GRC no PL7** (pino 48 do slot, livre neste núcleo, com dedo no PCB e sem ligação), sob `#if OSCR_DUMPER` (macros `GRC_HI`, `GRC_LOW` e `GRC_TOGGLE`). O adaptador daqui liga o pino 27 do conector ao pino 48 do slot; **o pino 57 fica sem ligação**. O v1.0 da comunidade serve com um corte na trilha que chega ao dedo 57 e um fio do dedo 48 à trilha do GRC (`adaptadores/ti99/v1.0/README.md`). Enquanto o núcleo roda, o firmware deixa o CLK1 do Si5351 em alta impedância (D291): um v1.0 sem o corte não põe a saída do PL7 contra a do Si5351. A CROM não usa o GRC; os GROMs não leem sem ele.

### −5 V no pino 29

Os cartuchos de TI-99 pedem −5 V no pino 29 ("TI-99 carts require a negative voltage supply (-5V)", `Cart Connector.txt` do adaptador da comunidade). O PCB da comunidade tem um pad para um módulo conversor (eletechsup DD0315NA, buck-boost positivo para negativo) alimentado pelo 5 V; o adaptador daqui faz o mesmo (módulo ou conversor THT, por exemplo ICL7660 com dois capacitores). Nenhuma placa daqui tem tensão negativa.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 36P 2.54mm pitch connector" no começo de `firmware/oscr/src/cores/TI99.cpp` e a lista "CONTROL PINS" logo abaixo; a ordem dos bits sai do próprio código (`readROM`: `PORTF = addr & 0xFF`, `PORTK = addr >> 8`; `GROM_DATA`/`GROM_ADDR` no PF1 = A14). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). **Cruzada com o PCB da comunidade** (`ti99` em `docs/historico/pesquisa-comunidade.md`, `TI-99.Adapter.zip`, SHA-256 `13ffb8b5526426e952c0f33ffc0e37285300f5bea6bb26e8009e899a6c90aefd`; gerbers `ti99.GTL` e `.GBL` lidos com `tools/gerber_net.py`, aberturas 10 e 11): todas as ligações batem, menos o GRC (57 lá, 48 aqui; o dedo 48 existe no PCB, sem ligação). Conector usado nos protótipos: AMP/TE 5530843-3 (alternativa Sullins EBC18DCWN-S371). `python3 tools/check_adaptador_ti99.py` confere o quadro, a lista de controles, o GRC do fork e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Pino do conector (36P) |
|---|---|---|---|
| A15/OUT | 17 | PF0 | 8 |
| A14 | 16 | PF1 | 23 |
| A13 | 15 | PF2 | 10 |
| A12 | 14 | PF3 | 12 |
| A11 | 13 | PF4 | 14 |
| A10 | 12 | PF5 | 16 |
| A9 | 11 | PF6 | 18 |
| A8 | 10 | PF7 | 20 |
| A7 | 9 | PK0 | 22 |
| A6 | 8 | PK1 | 26 |
| A5 | 7 | PK2 | 28 |
| A4 | 6 | PK3 | 30 |
| A3 | 37 | PK4 | 24 |
| D7 | 19 | PC0 | 3 |
| D6 | 20 | PC1 | 5 |
| D5 | 21 | PC2 | 7 |
| D4 | 22 | PC3 | 9 |
| D3 | 50 | PC4 | 11 |
| D2 | 51 | PC5 | 13 |
| D1 | 52 | PC6 | 15 |
| D0 | 53 | PC7 | 17 |
| RESET | 26 | PH0 | 1 |
| GRC | 48 | PL7 | 27 |
| GS* | 49 | PH3 | 21 |
| DBIN | 18 | PH4 | 25 |
| WE* | 54 | PH5 | 32 |
| ROMS* | 23 | PH6 | 34 |
| GR | 41 | PL0 | 31 |

Pinos fixos do conector: +5V no 19 (slot 27 e 58); GND no 2 e no 35 e Vss no 33 e no 36 (slot 5 e 36); −5V no 29 (conversor do adaptador, ver acima). Sem ligação: CRUCLK* (4) e CRUIN (6), que o núcleo não usa. Sem ligação no slot: o pino 57 (CLK1 do Si5351).

### Pontos a conferir com o cartucho na mão

- **GRC no PL7:** conferir com o multímetro que o pino 27 do conector vai ao pino 48 do slot e que o 57 está solto (no v1.0, depois do corte e do fio).
- **−5 V:** medir o pino 29 antes do primeiro cartucho.
- **Cartucho só de GROM:** "FOR GROM-ONLY BOARDS, TOP PINS DO NOT EXIST" (quadro do núcleo): a CROM lê `FF` e só os GROMs servem.
- **Tamanhos:** o cartucho não diz quais GROMs existem nem o tamanho da CROM; um GROM ausente lê um valor só. Não há base de jogos com CRC32 aqui: conferir lendo duas vezes (`dump --twice`).

<a id="adaptador-loopy"></a>

## Adaptador do Casio Loopy para o slot SNES (F-20, D274)

**PCB no repositório:** [`adaptadores/loopy/v1.0/`](../../adaptadores/loopy/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; entra nos headers do HW5, **não serve nas placas daqui**; F-21, D287) e [`adaptadores/loopy/v1.1/`](../../adaptadores/loopy/v1.1/README.md) (**desenhado aqui para o slot SNES**, 122,0 × 52,0 mm, conferido 46/46 nos gerbers; D304).

O núcleo `CasioLoopy.cpp` do OSCR lê o cartucho de 90 pinos (2,1 mm) num barramento de 16 bits: endereço A0 a A21 espalhado por PK, PA, PC e PL0 a PL3 (`setAddress`), dados D0 a D15 por PK0, PA0, PF, PE4, PE5, PJ0, PJ1, PG5 e mais dois pinos (`getWord`), e os controles **ROMCE** (PL7), **OE** (PL6), **RAMWE** (PH3), **RAMCS1** (PH4) e **RESET** (PF7). A SRAM de save usa o byte baixo (D0 a D7, `readByte` e `writeByte`). O cartucho é de 5 V (`setVoltage(k5V)`). Os dados ficam em big-endian no arquivo, como no cartucho.

### Achado: D5 e D7 do núcleo não chegam ao slot SNES (D274)

O núcleo lê D5 no **PG1** (D40) e D7 no **PG0** (D41). O adaptador oficial do OSCR (`vendor/oscr/legacy/hardware/loopy_adapter`) não encaixa no slot SNES: ele entra nos headers J1 e J2 da placa principal HW5, que levam os pinos do Mega. Nas placas daqui o D40 e o D41 vão só ao PIC do CIC, e nenhum slot os recebe. **Decisão do usuário (2026-12-04): o fork lê D5 no PL5 (D44, pino 46 do slot SNES) e D7 no PL4 (D45, pino 45)**, que este núcleo não usa, sob `#if OSCR_DUMPER` (macros `LOOPY_D5_PIN`, `LOOPY_D7_PIN`, `LOOPY_D5_IN` e `LOOPY_D7_IN`). O adaptador daqui liga o pino 85 do cartucho ao pino 46 do slot e o 86 ao 45.

### Fonte (conferida)

Pinagem do cartucho: o quadro "Cartridge Pinout, 90P 2.1mm pitch connector" no começo de `firmware/oscr/src/cores/CasioLoopy.cpp`; as portas saem do próprio código (`setAddress`, `getWord` e as constantes `LOOPY_*`). Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). **Cruzada com o esquemático do adaptador oficial** (`loopy_adapter.kicad_sch`, netlist exportada com o `kicad-cli`): todos os 44 sinais caem na mesma porta AVR, menos D5 e D7 (D40 e D41 lá); +5V e GND nos mesmos pinos. `python3 tools/check_adaptador_loopy.py` confere o quadro, o código, o pinmap e o esquemático oficial; `--tabela` gera as linhas abaixo.

| Sinal | Pino do slot SNES | Porta AVR | Pino do cartucho (90P) |
|---|---|---|---|
| A0 | 8 | PK1 | 33 |
| A1 | 7 | PK2 | 32 |
| A2 | 59 | PA1 | 78 |
| A3 | 37 | PK4 | 30 |
| A4 | 29 | PA2 | 77 |
| A5 | 41 | PL0 | 70 |
| A6 | 19 | PC0 | 25 |
| A7 | 42 | PL1 | 69 |
| A8 | 20 | PC1 | 24 |
| A9 | 43 | PL2 | 68 |
| A10 | 21 | PC2 | 23 |
| A11 | 44 | PL3 | 67 |
| A12 | 22 | PC3 | 22 |
| A13 | 40 | PK7 | 26 |
| A14 | 34 | PA7 | 71 |
| A15 | 39 | PK6 | 27 |
| A16 | 61 | PA5 | 73 |
| A17 | 3 | PA6 | 72 |
| A18 | 30 | PA4 | 74 |
| A19 | 60 | PA3 | 76 |
| A20 | 38 | PK5 | 28 |
| A21 | 6 | PK3 | 31 |
| D0 | 9 | PK0 | 35 |
| D1 | 28 | PA0 | 81 |
| D2 | 11 | PF6 | 37 |
| D3 | 12 | PF5 | 38 |
| D4 | 14 | PF3 | 40 |
| D5 | 46 | PL5 | 85 |
| D6 | 15 | PF2 | 41 |
| D7 | 45 | PL4 | 86 |
| D8 | 16 | PF1 | 42 |
| D9 | 33 | PE5 | 88 |
| D10 | 17 | PF0 | 44 |
| D11 | 32 | PE4 | 90 |
| D12 | 35 | PJ1 | 82 |
| D13 | 4 | PJ0 | 83 |
| D14 | 13 | PF4 | 39 |
| D15 | 2 | PG5 | 84 |
| ROMCE | 48 | PL7 | 54 |
| OE | 47 | PL6 | 56 |
| RAMWE | 49 | PH3 | 11 |
| RAMCS1 | 18 | PH4 | 9 |
| RESET | 10 | PF7 | 36 |
| CLK | 56 | CLK2 (Si5351) | 60 |
| VCC | 27, 58 | 5 V | 1, 14, 29, 57, 89 |
| GND | 5, 36 | GND | 13, 45, 47, 75 |

Os outros pinos do cartucho ficam sem ligação ("Blank pins have various uses depending on cartridge but are not necessary for dumping", quadro do núcleo; o adaptador oficial também os deixa soltos).

### Pontos a conferir com o cartucho na mão

- **D5 e D7:** conferir com o multímetro que o pino 85 do cartucho vai ao 46 do slot e o 86 ao 45.
- **CLK:** o adaptador oficial liga o pino 60 do cartucho ao CLK2; o núcleo não liga o Si5351 para o Loopy, e o OSCR lê assim mesmo. Manter a ligação, como no oficial.
- **Tamanhos:** o cabeçalho dá a ROM e a SRAM; um cartucho com ponteiros fora do mapa responde status 4 e pede `--prg` (múltiplo de 512 KB). A soma interna do cabeçalho () confere a leitura: soma das palavras big-endian de `$0E000000 + início` até o fim; o OSCR a mostra na tela, aqui não há tela: `dump --twice` compara duas leituras.
- **Ordem dos bytes:** muitos dumps da internet estão em little-endian; o arquivo daqui sai como no cartucho (big-endian), igual ao do OSCR.

<a id="adaptador-supercan"></a>

## Adaptador do Funtech Super A'can para o slot SNES (F-20, D276)

**PCB no repositório:** [`adaptadores/supercan/v1.0/`](../../adaptadores/supercan/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D276; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

**O adaptador da comunidade serve sem mudança.** O OSCR lê o Super A'can com o PCB do PR #715 (`SuperAcanAdapter.zip`, SHA-256 `1a3f512cf09cbde1e4ccfee67b01af801ffe0c275696a11cea1c38aa4abd9bd8`): uma placa de 1,2 mm que entra no slot SNES da HW5 e leva um slot de NES de 72 pinos (2,54 mm) modificado, onde o cartucho entra com a etiqueta para cima ("For building your own Super A'can cartridge slot, go #354", texto do PR). O slot SNES das placas daqui tem a pinagem da HW5, e todos os pinos que o núcleo usa chegam a ele; nada muda no núcleo.

O núcleo `SuperAcan.cpp` usa um barramento de 16 bits: endereço A1 a A23 por PF1 a PF7, PK e PL (`readWord`/`writeWord`; A0 fica sem ligação), dados D0 a D15 por PC e PA, e os controles **/RST** (PH0), **/CS** (PH3), **C27** (PH4), **R/W** (PH5), **/AS** (PH6), **6619_124** (PE4, entrada) e **/CARTIN** (PG5, saída alta só durante a identificação da flash). O `cartOn` liga o Si5351: **CLK1** a 10,738635 MHz (CPU) e **CLK2** a 3,579545 MHz (subportadora; o PCB da comunidade não o leva ao cartucho); o **CLK0** (mestre, 53,69 MHz) fica desligado, mas o PCB o leva ao conector. O cartucho é de 5 V (`setVoltage(k5V)`).

### Fonte (conferida)

Ligações tiradas dos gerbers de cobre do PCB da comunidade (`toplayer.ger` e `bottomlayer.ger`) com `tools/gerber_net.py` (aberturas 11, dedos do slot SNES, e 10, pads do conector): 48 ligações, todas para portas que o núcleo usa, e nenhuma porta do núcleo sem ligação (fora o A0). A orientação dos dedos sai disso mesmo: só com o pino 1 na ponta de x menor da face de cima todos os pads ligados caem em portas do núcleo. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). O núcleo não tem quadro de pinagem do cartucho: a coluna do conector é a **posição no slot de 72 pinos do PCB** (coluna 1 a 36 a partir do lado do pino 1 do SNES; fileira A, a mais perto dos dedos, e B), não uma numeração oficial do cartucho. `python3 tools/check_adaptador_supercan.py` confere a tabela contra o código do núcleo e o pinmap.

| Sinal | Pino do slot SNES | Porta AVR | Posição no conector (72p) |
|---|---|---|---|
| A1 | 16 | PF1 | 16B |
| A2 | 15 | PF2 | 15B |
| A3 | 14 | PF3 | 14B |
| A4 | 13 | PF4 | 13B |
| A5 | 12 | PF5 | 12B |
| A6 | 11 | PF6 | 11B |
| A7 | 10 | PF7 | 10B |
| A8 | 9 | PK0 | 9B |
| A9 | 8 | PK1 | 8B |
| A10 | 7 | PK2 | 7B |
| A11 | 6 | PK3 | 7A |
| A12 | 37 | PK4 | 8A |
| A13 | 38 | PK5 | 9A |
| A14 | 39 | PK6 | 10A |
| A15 | 40 | PK7 | 11A |
| A16 | 41 | PL0 | 12A |
| A17 | 42 | PL1 | 13A |
| A18 | 43 | PL2 | 14A |
| A19 | 44 | PL3 | 15A |
| A20 | 45 | PL4 | 16A |
| A21 | 46 | PL5 | 17A |
| A22 | 47 | PL6 | 18A |
| A23 | 48 | PL7 | 19A |
| D0 | 19 | PC0 | 17B |
| D1 | 20 | PC1 | 18B |
| D2 | 21 | PC2 | 19B |
| D3 | 22 | PC3 | 20B |
| D4 | 50 | PC4 | 21B |
| D5 | 51 | PC5 | 22B |
| D6 | 52 | PC6 | 23B |
| D7 | 53 | PC7 | 24B |
| D8 | 28 | PA0 | 27A |
| D9 | 59 | PA1 | 26A |
| D10 | 29 | PA2 | 25A |
| D11 | 60 | PA3 | 24A |
| D12 | 30 | PA4 | 23A |
| D13 | 61 | PA5 | 22A |
| D14 | 3 | PA6 | 21A |
| D15 | 34 | PA7 | 20A |
| CLK0 | 1 | CLK0 (Si5351) | 33A |
| /CARTIN | 2 | PG5 | 29B |
| C27 | 18 | PH4 | 28B |
| /AS | 23 | PH6 | 26B |
| /RST | 26 | PH0 | 29A |
| 6619_124 | 32 | PE4 | 30B |
| /CS | 49 | PH3 | 27B |
| R/W | 54 | PH5 | 25B |
| CLK1 | 57 | CLK1 (Si5351) | 28A |

**Alimentação:** pelos planos de cobre do PCB, que o `gerber_net.py` não segue; lidos à parte (alívio térmico dos pads em cada plano): **+5V nas posições 6A e 31B** (plano da face de baixo ligado ao pino 58 do slot SNES; o pino 27 liga o da face de cima) e **GND nas posições 6B e 31A** (pinos 5 e 36 do slot). As colunas 5 e 32 não têm pad (chaves do conector). As outras posições ficam sem ligação.

### Pontos a conferir com o cartucho na mão

- **Alimentação:** medir +5V nas posições 6A e 31B e GND nas 6B e 31A antes do primeiro cartucho. O esquemático do cartucho (segunda fonte, abaixo) confirma as quatro posições.
- **Segunda fonte (D311):** o esquemático do cartucho original PCCAR 16003-1B em [splash5/superacan-notes](https://github.com/splash5/superacan-notes) (MIT) bate com todas as linhas da tabela, fora o CLK0 (33A), que fica além dos 52 contatos do cartucho. Contatos 5 a 30 = posições 6B a 31B; 39 a 64 = 6A a 31A. O autor é o mesmo do PCB, mas o esquemático é do cartucho, não do adaptador. `tools/check_adaptador_supercan.py` confere as duas.
- **Si5351:** o CLK1 (pino 57 do slot) tem que estar presente; sem o módulo o `cartOn` segue sem relógio e a leitura falha.
- **Tamanho:** a ROM é achada pela assinatura em $2000 (CRC32 0xA2BC9D7A) e pelo espelho dela a cada 512 KB; sem assinatura, `status` 4 e `--prg`.
- **Save:** a SRAM (32 KB, byte baixo de cada palavra em $EC0000) e o UM6650 (256 bytes) são partes separadas (`--mapper 0` e `1`). Um cartucho sem SRAM lê lixo: o núcleo não detecta se ela existe.
- **Gravação da flash (D277):** o /CARTIN (pino 2 do slot, PG5) fica em nível alto durante a identificação e a gravação; num repro, conferir que ele chega ao cartucho antes do primeiro `rom-write`. **No cartucho original ele está ligado ao GND** (D311): o firmware testa o pino antes e, preso ao GND, não procura flash. Se um repro tiver o /CARTIN direto no GND, a gravação responde que não há flash.

<a id="adaptador-leapster"></a>

## Adaptador do LeapFrog Leapster para o slot SNES (F-20, D278)

**PCB no repositório:** [`adaptadores/leapster/v1.0/`](../../adaptadores/leapster/v1.0/README.md) (original da comunidade, sem mudança, com pacote de pedido para a JLCPCB; conferido na D278; o que falta para as placas daqui está em `adaptadores/README.md`; F-21, D287).

O núcleo `Leapster.cpp` do OSCR lê o cartucho por um barramento de 16 bits: endereço de palavra A0 a A23 por PF, PK e PL, dados D0 a D7 por PC e D8 a D15 por PA (o `read_rom_word` grava o byte de PC primeiro), com **OE** (PH3), **CE** (PH6) e **WE** (PH5). O save fica numa EEPROM I²C (24LC02 ou 24LC16; **WP** no PH0, **SDA** no PH4, **SCL** pulsado por software) ou, só no "Mr. Pencil's Learn to Draw & Write", numa flash 39VF040 de 512 KB lida em modo byte (**FLA_CE** no PJ0; **BYTE**, PE5, é o A-1 desse modo). `PH1`, `PE` (fora o PE5), `PJ1` a `PJ7` e `PG` saem do `cartOn` como entradas ou não chegam ao cartucho; o PG5 é a exceção do fork (abaixo).

### Achado: o SCL do núcleo não chega ao slot SNES (D278)

O núcleo pulsa o SCL da EEPROM no **PH1** ("EEPROM SCL (PH1) - SNES CPUCLK"), e o adaptador da comunidade liga a posição 30A do conector ao **pino 57** do slot SNES, que aqui (e no HW5) é o CLK1 do Si5351; o PH1 não chega ao slot (mesmo caso do SCLK do Little Jammer Pro, D272, e do GRC do TI-99/4A, D273). **Decisão do usuário (2026-12-04): o fork pulsa o SCL no PG5** (pino 2 do slot SNES, livre neste núcleo), sob `#if OSCR_DUMPER` (macros `SCL_HIGH` e `SCL_LOW`; o `cartOn` deixa o PG5 como saída alta). O adaptador daqui liga a posição 30A ao pino 2 do slot; **o pino 57 fica sem ligação**. A ROM e a flash não usam o SCL; só a EEPROM não lê sem ele.

### Tensão: 3,3 V

O núcleo pede 3,3 V (`setVoltage(k3V3)`) e o texto do adaptador da comunidade avisa: "Leapster carts are 3.3V". O VCC do slot SNES é **5 V fixo em todas as placas**: o adaptador precisa do próprio regulador de 3,3 V (LDO THT, por exemplo MCP1700 ou LD1117V33, mais capacitores), alimentado pelo 5 V do slot (27 e 58) e ligado às posições 1A e 1B do conector. O PCB da comunidade liga essas posições direto ao 27 e ao 58 (o HW5 põe 3,3 V ali pelo VSelect). Os sinais do Mega são de 5 V em qualquer caso (D140), como nos outros adaptadores de 3,3 V: medir a corrente do LDO no primeiro cartucho.

**Feito (D303):** [`adaptadores/leapster/v1.1/`](../../adaptadores/leapster/v1.1/README.md), com o regulador de 3,3 V (MCP1700) e o grampo de 220 Ω do `ngp` v1.1. Nunca foi montado.

### Fonte (conferida)

Pinagem do cartucho: o quadro "60P 1.27mm pitch connector" no começo de `firmware/oscr/src/cores/Leapster.cpp` (lado B à esquerda, lado A à direita, posições 1 a 30 com a chave entre a 10 e a 11) e a lista "CONTROL PINS" logo abaixo; endereço e dados pelos comentários do `cartOn`. Pinos do slot e portas: `boards/16_and_8_bits/docs/pinmap.md` (SNES). **Cruzada com o PCB da comunidade** (`leapster` em `docs/historico/pesquisa-comunidade.md`, `Leapster.Adapter.zip`, SHA-256 `8f2273c13c2b76b75cdab64bc936293c0efcbd19622a94180bb0e16bcd0576ab`; gerbers `leap.GTL` e `leap.GBL` dentro do `leap.zip`, lidos com `tools/gerber_net.py`, aberturas 10, dedos do slot SNES, e 11, pads do conector, unindo os pads furados das duas faces): o conector tem duas fileiras de 30 pads em zigue-zague a 0,05", lado A em y 1,642/1,715 e lado B em y 1,787/1,859 (polegadas), posição 1 no x menor e um passo a mais depois da 10 (a chave). Com o pino 1 do slot na ponta de x menor da face de cima, as 48 ligações de sinal batem com o quadro do núcleo, menos o SCL (57 lá, 2 aqui). O conector é o de um Leapster ou Leapster2 desmontado ("Cart Connector Info.txt"). `python3 tools/check_adaptador_leapster.py` confere o quadro, a lista de controle, as portas de endereço e dados, o SCL do fork, o pinmap e as ligações do PCB.

| Sinal | Pino do slot SNES | Porta AVR | Posição no conector (60P) |
|---|---|---|---|
| D0 | 19 | PC0 | 12B |
| D1 | 20 | PC1 | 9A |
| D2 | 21 | PC2 | 6A |
| D3 | 22 | PC3 | 4B |
| D4 | 50 | PC4 | 3A |
| D5 | 51 | PC5 | 5A |
| D6 | 52 | PC6 | 9B |
| D7 | 53 | PC7 | 11B |
| D8 | 28 | PA0 | 10A |
| D9 | 59 | PA1 | 7A |
| D10 | 29 | PA2 | 5B |
| D11 | 60 | PA3 | 3B |
| D12 | 30 | PA4 | 4A |
| D13 | 61 | PA5 | 7B |
| D14 | 3 | PA6 | 10B |
| D15 | 34 | PA7 | 12A |
| A0 | 17 | PF0 | 17B |
| A1 | 16 | PF1 | 18B |
| A2 | 15 | PF2 | 19B |
| A3 | 14 | PF3 | 20A |
| A4 | 13 | PF4 | 21A |
| A5 | 12 | PF5 | 22A |
| A6 | 11 | PF6 | 23A |
| A7 | 10 | PF7 | 24A |
| A8 | 9 | PK0 | 25B |
| A9 | 8 | PK1 | 24B |
| A10 | 7 | PK2 | 23B |
| A11 | 6 | PK3 | 22B |
| A12 | 37 | PK4 | 21B |
| A13 | 38 | PK5 | 19A |
| A14 | 39 | PK6 | 18A |
| A15 | 40 | PK7 | 17A |
| A16 | 41 | PL0 | 16A |
| A17 | 42 | PL1 | 25A |
| A18 | 43 | PL2 | 26A |
| A19 | 44 | PL3 | 26B |
| A20 | 45 | PL4 | 27B |
| A21 | 46 | PL5 | 27A |
| A22 | 47 | PL6 | 14A |
| A23 | 48 | PL7 | 15A |
| OE | 49 | PH3 | 13A |
| WE | 54 | PH5 | 28B |
| CE | 23 | PH6 | 16B |
| BYTE | 33 | PE5 | 13B |
| FLA_CE | 4 | PJ0 | 15B |
| EEP_WP | 26 | PH0 | 29A |
| EEP_SCL | 2 | PG5 | 30A |
| EEP_SDA | 18 | PH4 | 29B |
| GND | 5 e 36 | - | 2A, 11A, 28A, 6B e 20B |
| VCC | 27 e 58 | - | 1A e 1B |

Posições fixas do conector: VCC em 1A e 1B (3,3 V do LDO do adaptador, ver acima); GND em 2A, 11A, 28A, 6B e 20B (slot 5 e 36; no PCB da comunidade 2A, 11A e 6B chegam por trilha e 28A e 20B não têm trilha, o que sugere o plano de terra, que o `gerber_net.py` não segue: conferir); sem ligação em 8A, 2B, 8B, 14B e 30B (marcadas "nc" no quadro). Sem ligação no slot: o pino 57 (CLK1 do Si5351).

### Pontos a conferir com o cartucho na mão

- **Conector:** 60 posições a 1,27 mm, tirado de um console (o PCB da comunidade não usa peça de catálogo). Conferir de que lado fica a posição 1 antes de soldar.
- **SCL no PG5:** conferir com o multímetro que a posição 30A vai ao pino 2 do slot e que o 57 está solto.
- **GND em 28A e 20B:** medir continuidade com o pino 5 do slot.
- **Tamanho:** o cartucho não informa; o PC escolhe 4, 8 ou 16 MB (o "Set Size" do OSCR). O `DETECT` acha o marcador "LEAP" na palavra 0 ou na $A2 (`status` 0) e mostra o título da tabela do cabeçalho; sem marcador e com dados, `status` 4; tudo igual, `status` 1. Ler duas vezes (`dump --twice`) e ler com o tamanho seguinte: uma ROM menor se repete.
- **EEPROM:** o núcleo lê sempre 2048 bytes (a 24LC02 se repete a cada 256). A gravação espera 50 ms por byte, como o OSCR: cerca de 2 minutos. Sem ACK da EEPROM em 20 ms o comando para com `E_CARTUCHO_IO`.
- **Flash de save:** só com o ID 0xBFD7 (39VF040); outro ID dá `E_SEM_SAVE`, como o menu do OSCR, que nem tenta.

<a id="adaptador-cps3"></a>
## Adaptador do Capcom CPS3 para o slot Mega Drive (F-20, D280)

**PCB no repositório:** [`adaptadores/cps3/v1.0/`](../../adaptadores/cps3/v1.0/README.md) (placa de ligação desenhada aqui, 103,0 × 92,0 mm, conferida nos gerbers por `tools/check_adaptador_cps3.py --gerbers`; a placa de herzmx continua necessária; D304).

O núcleo `CPS3.cpp` do OSCR usa as rotinas de `Flash.cpp` (o programador de flash) com o barramento inteiro: endereço A0 a A7 em PF, A8 a A15 em PK, A16 a A23 em PL e A24 e A25 em PJ0 e PJ1; dados D0 a D7 em PC e D8 a D15 em PA; controle em PH0 (`RST`), PH1 (`/OE`), PH3 (`BYTE`), PH4 (`/WE`), PH5 (`CKIO_CPU`), PH6 (`/CE` do cartucho, `CER_CST`), PE3 (`/CE` do lado LSB do SIMM de 64 Mbit), PE4 (`/CE` do SIMM de 32/128 Mbit), PG5 (`/CE` do lado MSB do SIMM de 64 Mbit) e PG1 (`RST_CPUC`, a CPU do cartucho). Três partes, uma por vez: a BIOS do cartucho (flash de 8 bits, MBM29F400 no modo byte), o SIMM de 32/128 Mbit (2x8 bits em 4 bancos, que o adaptador escolhe pelo A21 e A22 num LS139) e o SIMM de 64 Mbit (4x8 bits, 32 bits que o adaptador divide em duas metades de 16 com LS245).

### Fonte (conferida)

O adaptador da comunidade é o **herzmx/CPS3-OSCR-Adapter** (KiCad, gerbers e BOM; CC BY-SA 4.0; esquemático `CPS3-OSCR.kicad_sch`, SHA-256 cc78457f…0bee61). Ele **não encaixa em slot**: tem duas fileiras de pinos com os nomes dos pinos do Mega (`CART-SLOT-TOP-ROW`, 38 pinos, e `BOTOM-SLOT-ROW`, 36 pinos; A0 a A15, D0 a D53, CLK0 a CLK2, RESET, VCC e GND), para o conector do OSCR que leva o Mega inteiro. As placas daqui não têm esse conector, mas o **slot Mega Drive** leva quase todos os sinais que o núcleo usa (é o slot com PH1, PE3, PA e PL; o slot SNES não tem PH1, PE3 nem PG1). Então o adaptador daqui é uma **placa de ligação**: borda de Mega Drive (64 contatos, 2,54 mm) de um lado, as duas fileiras do herzmx do outro, cada pino do herzmx ligado ao contato do slot que carrega o mesmo pino do Mega.

| Sinal | Pino do Mega | Porta | Fileira do herzmx (C = de cima, B = de baixo) | Pino do slot Mega Drive |
|---|---|---|---|---|
| A0 | A0 | PF0 | C4 | A17 |
| A1 | A1 | PF1 | C5 | A15 |
| A2 | A2 | PF2 | C6 | A13 |
| A3 | A3 | PF3 | C7 | A11 |
| A4 | A4 | PF4 | C8 | A9 |
| A5 | A5 | PF5 | C9 | A7 |
| A6 | A6 | PF6 | C10 | A5 |
| A7 | A7 | PF7 | C11 | A3 |
| A8 | A8 | PK0 | C12 | B4 |
| A9 | A9 | PK1 | C13 | B5 |
| A10 | A10 | PK2 | C14 | A4 |
| A11 | A11 | PK3 | C15 | A6 |
| A12 | A12 | PK4 | C16 | A8 |
| A13 | A13 | PK5 | C17 | A10 |
| A14 | A14 | PK6 | C18 | A12 |
| A15 | A15 | PK7 | C19 | A14 |
| A16 | D49 | PL0 | B20 | A16 |
| A17 | D48 | PL1 | B21 | B6 |
| A18 | D47 | PL2 | B22 | B7 |
| A19 | D46 | PL3 | B23 | B8 |
| A20 | D45 | PL4 | B24 | B9 |
| A21 | D44 | PL5 | B25 | B10 |
| A22 | D43 | PL6 | B26 | B11 |
| A24 | D15 | PJ0 | B10 | B31 |
| A25 | D14 | PJ1 | B11 | B18 |
| D0 | D37 | PC0 | C20 | A20 |
| D1 | D36 | PC1 | C21 | A23 |
| D2 | D35 | PC2 | C22 | A26 |
| D3 | D34 | PC3 | C23 | A29 |
| D4 | D33 | PC4 | C24 | A28 |
| D5 | D32 | PC5 | C25 | A25 |
| D6 | D31 | PC6 | C26 | A22 |
| D7 | D30 | PC7 | C27 | A19 |
| D8 | D22 | PA0 | B12 | A21 |
| D9 | D23 | PA1 | B13 | A24 |
| D10 | D24 | PA2 | B14 | A27 |
| D11 | D25 | PA3 | B15 | A30 |
| D12 | D26 | PA4 | B16 | B25 |
| D13 | D27 | PA5 | B17 | B24 |
| D14 | D28 | PA6 | B18 | B23 |
| D15 | D29 | PA7 | B19 | B22 |
| RST | D17 | PH0 | C28 | B27 |
| OE | D16 | PH1 | C29 | B19 |
| BYTE | D6 | PH3 | C30 | B17 |
| WE | D7 | PH4 | C31 | B29 |
| CKIO_CPU | D8 | PH5 | C32 | B28 |
| CE_CART | D9 | PH6 | C33 | B16 |
| CE64LSB | D5 | PE3 | B4 | B15 |
| CE128 | D2 | PE4 | B5 | B12 |
| CE64MSB | D4 | PG5 | B9 | B26 |

**Fora do slot Mega Drive, ligados na placa de ligação:**
- `A23` (D42, PL7, fileira B 27): **GND**. O slot Mega Drive não tem PL7. O maior endereço que o núcleo põe no barramento é 0x7FFFFF (16 MB de SIMM em palavras de 16 bits; banco `<< 21` até 3), então o A23 fica sempre em 0: ligar ao GND é o mesmo.
- `RST_CPUC` (D40, PG1, fileira B 8): **GND**. O slot Mega Drive não tem PG1 (nas placas daqui o PG1 é o reset do CIC do SNES). O `cartOn` do núcleo o põe em nível baixo e nada mais o muda: a CPU do cartucho fica em reset o tempo todo, como com o GND.
- `VCC` (C 1 e B 36): 5 V do slot (A2 e A31). **O seletor de tensão do slot Mega Drive (placas v1.1 com seletor) tem que estar em 5 V**: as flashes Fujitsu do CPS3 são de 5 V.
- `GND` (C 38 e B 1): GND do slot (A1, A18 e A32).
- Sem ligação: D0 e D1 (a serial do Mega), D3, D41, D13, D38, D20 e D21 (I²C do Si5351), D50 a D53, CLK0 a CLK2 e RESET. O núcleo não usa nenhum deles.

### Pontos a conferir com a placa na mão

- Que o herzmx não usa nenhum dos pinos "sem ligação" acima (o núcleo não os aciona, mas o esquemático tem rótulos `CLK0` a `CLK2` e `RESET` nas fileiras).
- Continuidade de cada linha da tabela, do contato da borda ao pino do herzmx, antes do primeiro cartucho.
- Que a placa de ligação não deixa o A23 e o RST_CPUC soltos.

<a id="adaptador-gg"></a>
## Adaptadores do Game Gear para os slots Mega Drive e Master System (D302)

**PCBs no repositório:** [`adaptadores/gg/v1.0/`](../../adaptadores/gg/v1.0/README.md) (dois originais da comunidade, sem mudança). Conferidos por `tools/check_adaptador_sega.py --gerbers`.

O núcleo `SMS.cpp` do OSCR lê o Game Gear em dois modos, e **cada placa só serve para um deles**:

| Placa | Slot | Modo do núcleo | Opção |
|---|---|---|---|
| `gg-JLCPCB_rev2_.zip` (SAVE-THE-HERO) | Mega Drive | `GGRetrode` (dados em PA) | `--mapper 1` |
| `SMS-to-GG-AdapterGerber.zip` (StarshadeRETRO) | Master System | `GGRetron` (dados em PC) | `--mapper 0` (o padrão) |

### Fonte (conferida)

Pinagem do cartucho (45 contatos): imagem `gg-cart.png` de <https://www.smspower.org/Development/CartridgeSlot>, baixada em 2026-12-18. Pinos do slot: `boards/megadrive_sms/docs/pinmap.md`. Ligações: tiradas dos gerbers.

### Placa do slot Mega Drive (`gg-JLCPCB_rev2_.zip`)

**Os dedos B16 (PH6) e B17 (PH3) estão unidos no `/CE` do cartucho.** O upstream, no modo Retrode, deixa o PH3 como saída em nível baixo o tempo todo e o PH6 em nível alto entre os acessos: duas saídas do Mega em curto. Pelos limites do datasheet do ATmega2560 (0,9 V a 20 mA e 4,2 V a 20 mA) isso passa de uns 59 mA, acima do máximo de 40 mA por pino (cálculo, não medido). O fork faz o PH3 acompanhar o PH6 no modo Retrode (D302), o que resolve o `--mapper 1`. No `--mapper 0`, o padrão do Game Gear, o PH3 é o A15 e a briga continua: **isolar o dedo B17 antes de usar** (passo a passo no README da placa). Com o B17 isolado, o PH6 aciona o `/CE` sozinho.

| Sinal | Pino do slot | Porta | Pino do cartucho |
|---|---|---|---|
| A0 | A17 | PF0 | 12 |
| A1 | A15 | PF1 | 11 |
| A2 | A13 | PF2 | 10 |
| A3 | A11 | PF3 | 9 |
| A4 | A9 | PF4 | 8 |
| A5 | A7 | PF5 | 7 |
| A6 | A5 | PF6 | 6 |
| A7 | A3 | PF7 | 5 |
| A8 | B4 | PK0 | 31 |
| A9 | B5 | PK1 | 30 |
| A10 | A4 | PK2 | 25 |
| A11 | A6 | PK3 | 29 |
| A12 | A8 | PK4 | 4 |
| A13 | A10 | PK5 | 32 |
| A14 | A12 | PK6 | 33 |
| A15 | A14 | PK7 | 28 |
| D0 | A21 | PA0 | 13 |
| D1 | A24 | PA1 | 14 |
| D2 | A27 | PA2 | 15 |
| D3 | A30 | PA3 | 19 |
| D4 | B25 | PA4 | 20 |
| D5 | B24 | PA5 | 21 |
| D6 | B23 | PA6 | 22 |
| D7 | B22 | PA7 | 23 |
| /WR | B10 | PL5 | 3 |
| /CE | B16 | PH6 | 24 |
| /CE | B17 | PH3 | 24 |
| /RD | B11 | PL6 | 26 |
| /RESET | A2, A31 | VCC | 39 |
| VCC | A2, A31 | VCC | 2, 35 |
| GND | A1, A18, A32 | GND | 16, 17, 18 |

Sem ligação: 1 (+34 V), 27 (`/M0-7`), 34, 36 a 38, 40 a 45.

### Placa do slot Master System (`SMS-to-GG-AdapterGerber.zip`)

Dedos ímpares (1 a 49) na face de baixo e pares na de cima (a do título), com o contato 1 à direita olhando a face de cima. Serve nas placas com slot Master System (`megadrive_sms`, `8_bits` e `completa`). A placa tem também um conector de 45 pads (passo de 0,5 mm) ligado pino a pino ao do cartucho.

| Sinal | Pino do slot | Porta | Pino do cartucho |
|---|---|---|---|
| A0 | 25 | PF0 | 12 |
| A1 | 26 | PF1 | 11 |
| A2 | 27 | PF2 | 10 |
| A3 | 28 | PF3 | 9 |
| A4 | 29 | PF4 | 8 |
| A5 | 30 | PF5 | 7 |
| A6 | 31 | PF6 | 6 |
| A7 | 32 | PF7 | 5 |
| A8 | 8 | PK0 | 31 |
| A9 | 9 | PK1 | 30 |
| A10 | 12 | PK2 | 25 |
| A11 | 10 | PK3 | 29 |
| A12 | 33 | PK4 | 4 |
| A13 | 7 | PK5 | 32 |
| A14 | 6 | PK6 | 33 |
| A15 | 36 | PH3 | 28 |
| D0 | 24 | PC0 | 13 |
| D1 | 23 | PC1 | 14 |
| D2 | 22 | PC2 | 15 |
| D3 | 18 | PC3 | 19 |
| D4 | 17 | PC4 | 20 |
| D5 | 16 | PC5 | 21 |
| D6 | 15 | PC6 | 22 |
| D7 | 14 | PC7 | 23 |
| /WR | 2 | PH5 | 3 |
| /CE | 13 | PL1 | 24 |
| /RD | 4 | PH6 | 26 |
| /M0-7 | 11 | PH3 | 27 |
| /RESET | 46 | PH0 | 39 |
| /TV | 1, 35 | VCC | 43 |
| VCC | 1, 35 | VCC | 2, 35 |
| GND | 19, 20, 21 | GND | 16, 17, 18, 41 |

Ligados a pinos do slot que as placas daqui não usam: `/M8-B` (34, pino 5), `/M1` (36, pino 37), `/IORQ` (37, pino 38), `/RFSH` (38, pino 39) e `CLK` (40, pino 47). Sem ligação: 1 (+34 V), 42, 44 e 45.

### Pontos a conferir com a placa na mão

- **Tensão em 5 V** nas placas com seletor.
- Placa do slot Mega Drive: sem continuidade entre o dedo B17 e o pino 24 depois de isolado.
- Placa do slot Master System: continuidade do contato 1 (5 V) e dos contatos 19 a 21 (GND), para não encaixar ao contrário.

<a id="adaptador-sms"></a>
## Adaptador do Mark III e do SG-1000 para o slot Mega Drive (D302)

**PCB no repositório:** [`adaptadores/sms/v1.0/`](../../adaptadores/sms/v1.0/README.md) (original da comunidade, sem mudança). Conferido por `tools/check_adaptador_sega.py --gerbers`.

Cartucho japonês de 44 contatos (Mark III, Master System japonês, SG-1000). Usa os modos Raphnet do núcleo `SMS.cpp` (dados em PC): `--mapper 0`, o padrão, tanto em `-s sms` quanto em `-s sg1000`. **Não usar o modo Retrode (`--mapper 1`)**: ele espera `/WR` e `/RD` em PL5 e PL6, que aqui vão a resistores.

### Fonte (conferida)

Pinagem do cartucho: <https://www.smspower.org/Development/CartridgeSlot> (tabela do lado B e imagem `japan-cart.png`), consultada em 2026-12-18. Na serigrafia da placa os pinos pares são o lado A (A1 = 2, A22 = 44) e os ímpares o lado B (B1 = 1, B22 = 43). Na <https://github.com/sanni/cartreader/discussions/345>: a montagem é **uma ponte de solda em R3 e em R4** e os outros abertos (SAVE-THE-HERO); um usuário leu SG-1000 pelo modo "SG-1000 raphnet" do OSCR (PsyK0p4T).

### Tabela (com R4 em ponte)

| Sinal | Pino do slot | Porta | Pino do cartucho |
|---|---|---|---|
| A0 | A17 | PF0 | 2 |
| A1 | A15 | PF1 | 4 |
| A2 | A13 | PF2 | 6 |
| A3 | A11 | PF3 | 8 |
| A4 | A9 | PF4 | 10 |
| A5 | A7 | PF5 | 12 |
| A6 | A5 | PF6 | 14 |
| A7 | A3 | PF7 | 16 |
| A8 | B4 | PK0 | 18 |
| A9 | B5 | PK1 | 20 |
| A10 | A4 | PK2 | 22 |
| A11 | A6 | PK3 | 24 |
| A12 | A8 | PK4 | 26 |
| A13 | A10 | PK5 | 28 |
| A14 | A12 | PK6 | 35 |
| A15 | B17 | PH3 | 37 |
| D0 | A20 | PC0 | 30 |
| D1 | A23 | PC1 | 32 |
| D2 | A26 | PC2 | 34 |
| D3 | A29 | PC3 | 36 |
| D4 | A28 | PC4 | 38 |
| D5 | A25 | PC5 | 40 |
| D6 | A22 | PC6 | 42 |
| D7 | A19 | PC7 | 44 |
| /RD | B16 | PH6 | 9 |
| /WR | B28 | PH5 | 11 |
| /MREQ | B6 | PL1 | 19 |
| VCC | A2, A31 | VCC | 1 |
| GND | A1, A18, A32 | GND | 41, 43 |

- O pino 37 (B19) é `A15` na imagem do SMS Power e `/EXM2` na coluna do Mark III do texto da mesma página.
- **R4** liga o `/MREQ` (19) ao PL1 (B6): sem a ponte, o cartucho não recebe a seleção.
- **R3** liga o `/CSCN4` (3) a um nó que só sai da placa por R1 (5 V) ou R2 (PH0, B27); com R1 e R2 abertos o pino 3 fica solto.
- R5 a R8 prendem B9, B10, B11, B30 e B32 ao 5 V ou ao GND e ficam abertos: o modo Raphnet não usa nenhum deles.
- Dois pads a mais, sem referência na serigrafia, ligam B11 ao GND (par de um componente de 4 pads, não identificado): deixar vazio.

### Pontos a conferir com a placa na mão

- **Tensão em 5 V** nas placas com seletor.
- Continuidade de R4 (B6 ao pino 19) e nenhuma entre 5 V e GND.
