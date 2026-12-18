# Adaptadores da comunidade: o que muda depois da conferência (F-21, D288)

Especificação e plano das mudanças que a conferência pino a pino da D288 (`tools/adaptador_conferencia.py`) apontou, mais as que já se sabiam (D203, D218, D227, D228, D268, D272, D273, D278, D281). **Estado:** F1, F2 e F3 feitas no firmware (D289, decisão do usuário de 2026-12-07); decisões do usuário da seção 7 tomadas (D289, D290); F4 feita (D291); bloco H1 e piloto `ngp` feitos (D301), layout aprovado pelo usuário em 2026-12-18; etapa 7 feita (D302); etapa 5 feita (D303); fora deste plano, o `loopy` v1.1 (slot SNES, 5 V) e o `cps3` v1.0 (slot Mega Drive) também foram desenhados (D304). Nada rodou em hardware. As decisões do usuário estão na seção 7 (D289, D290).

Filosofia da F-21, que vale aqui: o **v1.0** é o PCB original sem mudança, quando ele funciona com as nossas placas; a **v1.1** só existe onde o v1.0 não serve. Por isso o plano tenta primeiro o firmware e a montagem, e só depois o cobre.

## 1. Resumo

| Adaptador | Achado | O v1.0 com o firmware de hoje | Conserto proposto |
|---|---|---|---|
| `vectrex` | `/OE` (pino 12 do conector) no **pino 57** do slot (CLK1 do Si5351), não no GND | provavelmente lê: o CLK1 desligado fica em nível baixo pelo padrão do registro 24 do Si5351, mas o firmware nunca escreve esse registro e não confere se o módulo existe | **F1** (firmware, decidido), sem v1.1; **V1** só se a bancada reprovar |
| `trs80` | `E` (pino 6) no **pino 57**, não no +5V | lê os cartuchos sem banco (a ROM não usa o `E`); nos com banco (Predator, RoboCop) o `E` fica baixo e o latch 74LS175 não trava | **F2** (firmware, decidido), sem v1.1; **V2** só se a bancada reprovar |
| `jaguar` | `SER` (pino 14 do primeiro 74HC595) no **pino 31** do slot (sem ligação aqui) e em dois pads THT; dedo 4 solto | não lê (o `SER` fica solto) | **M1**: um fio de um dos pads ao dedo 4. Sem v1.1 (sem licença, D286) |
| `ws` | `CLK` (C47) num jumper de solda de 3 pads entre o pino 1 (CLK0 do Si5351) e o 33 (PE5) | lê com o jumper do lado do 33, **mas o VDD vai ao 5 V** | **M2** (montagem) e **H1** (3,3 V), que dispensa o jumper |
| `ti99` | `GRC` (pino 27 do conector) no **pino 57**; o PCB tem só os 46 dedos do meio (5 a 27 e 36 a 58), **sem o dedo 28** | lê a CROM; não lê os GROMs (o `GRC` está no PA0, pino 28, que o PCB não alcança) | **F4** (decidido, D290): `GRC` no PL7, pino 48; v1.0 com corte e fio |
| `jammerpro` | `SCLK` (pinos 6, 7, 27 e 28 do conector) no **pino 57**; sem o dedo 28; VCC no 5 V | **não usar**: 5 V no VCC de flashes de 3,3 V | **H1** com o `SCLK` no dedo 28 (62 dedos) |
| `leapster` | `SCL` da EEPROM (30A) no **pino 57**; o PCB tem o dedo 2; VCC no 5 V | **não usar**: 5 V no VCC | **H1** com o `SCL` no dedo 2 |
| `ngp`, `supervision`, `pokemini`, `vsmile` | VCC do cartucho direto no 5 V do slot | **não usar** com cartucho original | **H1** |
| `gg` (`gg-JLCPCB_rev2_`) | dedos B16 (PH6) e B17 (PH3) unidos no `/CE` | lê com `--mapper 1`; com `--mapper 0` (o padrão) duas saídas do Mega ficam em curto | feito (D302): o PH3 acompanha o PH6 no modo Retrode do fork; **isolar o dedo B17** (README do v1.0) |

Os outros 16 adaptadores do slot SNES batem com o plano sem mudança (D288) e não entram aqui.

## 2. Firmware

Todas as mudanças ficam na costura (`firmware/oscr/src/dumper/`), sem tocar nos núcleos do OSCR, no mesmo molde do `a8Clock` (D213) e do `msxClock` (D230), que já programam o CLK1 por núcleo. **Feito (D289):** F1, F2 e F3, pela função `holdPin57` de `Dumper.cpp`; o `runCoreImpl` devolve o CLK1 ao nível baixo depois de todo núcleo que o deixou alto. A biblioteca Etherkit Si5351 já tem `set_clock_disable(clk, SI5351_CLK_DISABLE_LOW | _HIGH | _HI_Z)`, que escreve o registro 24.

**F1. Vectrex: `/OE` baixo pelo CLK1 parado.** Em `vecRead`, antes do `cartOn`: conferir o Si5351 (`a8ClockPresent()`); sem ele, recusar com erro em vez de ler com o `/OE` solto. Com ele: `set_clock_disable(SI5351_CLK1, SI5351_CLK_DISABLE_LOW)` e `output_enable(SI5351_CLK1, 0)`. O mesmo na sondagem do `DETECT`. Saída do Si5351 em nível baixo é o que o adaptador já recebe no OSCR HW5, onde o pino 57 também é o CLK1 (`pinmap.md`).

**F2. TRS-80: `E` alto pelo CLK1 parado.** Em `trsRead` e na sondagem: o mesmo teste do Si5351, depois `set_clock_disable(SI5351_CLK1, SI5351_CLK_DISABLE_HIGH)` e `output_enable(SI5351_CLK1, 0)`; no fim, de volta a `SI5351_CLK_DISABLE_LOW`. O alto do módulo é o VDDO, 3,3 V: acima do VIH de 2,0 V da lógica 74LS dos cartuchos com banco, mas é dedução; conferir em bancada. Com o `E` fixo em alto o banco trava na subida do `/SCS` (análise da D248).

**F3. Estado padrão do CLK1 escrito, não herdado.** Depois do `ClockGen::initialize()` da costura, gravar `SI5351_CLK_DISABLE_LOW` no CLK1 (e no CLK0 e CLK2), para não depender do conteúdo de fábrica do chip nem do núcleo anterior. É o que F1 pressupõe e o que deixa o pino 57 num nível conhecido para todos os adaptadores que o tocam.

**F4 (decidida, D290; feita, D291). TI-99: `GRC` num pino que o PCB alcança.** O `cartOn` do `TI99.cpp` deixa PL1 a PL7 como saída alta sem uso ("Set Unused PORTL Pins HIGH except GR(PL0)"), e os dedos 42 a 48 existem no PCB e não estão ligados. Proposta: `GRC` no **PL7 (pino 48)** pelas macros `GRC_HI`, `GRC_LOW` e `GRC_TOGGLE` sob `OSCR_DUMPER` (hoje no PA0, D273). O v1.0 passa a servir com um corte na trilha do dedo 57 e um fio do dedo 48 à trilha do `GRC`. Alternativa sem corte: CLK1 em `SI5351_CLK_DISABLE_HI_Z` enquanto o núcleo roda, e só o fio. Substitui o PA0 da D273 (decisão do usuário, D290). **Feito (D291):** macros no PL7; a costura também põe o CLK1 em alta impedância enquanto o núcleo roda (`floatPin57`), para um v1.0 sem o corte não pôr o PL7 contra o Si5351; o passo a passo do corte e do fio está em `adaptadores/ti99/v1.0/README.md`.

Testes: `pc-tests` não alcançam o Si5351 (é I²C real); o que dá para testar no PC é a ordem das chamadas por um falso da biblioteca, se valer a pena. Medir flash e RAM e registrar numa decisão nova.

## 3. Montagem do v1.0 (só documentação)

**M1. Jaguar (feito, D298):** um fio do pad do header "To MD" da placa principal (à direita, acima do dedo 31) ao dedo 4 do slot. O PCB é um painel: o outro pad THT do `SER`, "To SNES", fica na placa de expansão do Mega Drive, que se destaca e não é usada (o dedo 4 não tem ligação no PCB; o pino 31 do slot não tem ligação nas nossas placas, então a trilha até ele pode ficar). Foto ou desenho no `adaptadores/jaguar/v1.0/README.md`, com o teste: continuidade do pino 14 do primeiro 74HC595 ao dedo 4.

**M2. WonderSwan (feito, D298):** fechar o jumper do `CLK` do lado do pino 33 (PE5, D268), nunca do pino 1. Vale enquanto não houver a v1.1; com o VDD no 5 V, o v1.0 só serve para teste com 3,3 V externo (opção 3 da D203).

**Vectrex e TRS-80, se F1 ou F2 reprovarem na bancada:** corte da trilha que chega ao dedo 57 e fio do pino 12 ao GND (Vectrex) ou do pino 6 ao +5V (TRS-80). Fica escrito no README do v1.0 como plano B.

## 4. Hardware v1.1

### 4.1 Regras comuns

- **Desenho do zero em KiCad 9**, em `adaptadores/<chave>/v1.1/` (projeto, gerbers, pacote de pedido e README da versão, como as placas). A tabela de ligações é a do plano (`docs/planos/adaptadores.md`); a geometria do conector do cartucho e do contorno sai dos gerbers do v1.0 (coordenadas dos pads pela ferramenta da D288), e a borda com os dedos segue o molde do sakman55 (passo de 2,5 mm, recortes entre as posições 4 e 5 e 29 e 30). 46 dedos quando bastam os pinos 5 a 27 e 36 a 58; 62 quando o adaptador usa os pinos 1 a 4 ou 28 a 31.
- **Licença:** sakman55 permitiu modificar com crédito (D286); o `ngp` é do OSCR (CC BY 4.0). O `ws` (splash5) e o `jaguar` (Cephiros) não têm licença nem permissão (D286). **Decisão do usuário (D290):** o `ws` ganha a v1.1 com regulador mesmo assim, com crédito ao splash5 no silkscreen e no README; o `jaguar` fica no v1.0 com o fio (M1), sem v1.1.
- JLCPCB, 2 camadas, **1,2 mm** (a espessura que entra no slot SNES), HASL; THT, menos o conector do cartucho quando o original já é SMD.
- Silkscreen em português: sistema, "3,3 V" onde for o caso, versão e data; crédito ao autor do original e à licença; "+" no lado positivo dos polarizados.
- **Verificação:** `tools/adaptador_conferencia.py` nos gerbers da v1.1 tem que dar 100 % da tabela do plano e passar nas regras novas da seção 5. `fontes.json` e `adaptadores/README.md` ganham a linha da v1.1.

### 4.2 H1: bloco de 3,3 V (ngp, supervision, pokemini, vsmile, ws, jammerpro, leapster)

- **Regulador:** LDO THT alimentado pelos pinos 27 e 58 do slot (5 V), saída só no VCC do cartucho. Recomendação: **MCP1700-3302E em TO-92** (o mesmo U3 do slot GBA das placas, 250 mA), 1 µF cerâmico na entrada e na saída e 100 nF junto ao conector. **Decidido (D290): MCP1700.** O LD1117V33 (800 mA, TO-220) fica só se algum cartucho pedir mais corrente na bancada.
- **Corrente injetada pelos sinais de 5 V.** Os sinais do Mega continuam em 5 V (D140). Com o cartucho em 3,3 V, eles entram pelos diodos de proteção dos chips e empurram o VCC para cima, e o LDO não absorve corrente. É o mesmo problema que o seletor de tensão resolve com o Q5 e 220 Ω (`docs/referencia/seletor-tensao.md`). **Decidido (D290): o mesmo grampo do seletor no 3,3 V do adaptador**, para as duas soluções do projeto serem uma só; sem resistores em série (D140). Em qualquer caso o valor da corrente é cálculo, não medida: a bancada mede o VCC com o Mega ligado, todos os sinais altos e o cartucho no lugar (não pode passar de 3,6 V).
- **Leitura no Mega:** o alto do cartucho em 3,3 V fica acima do VIH de 3,0 V do ATmega a 5 V, com pouca folga; é o mesmo caso do slot GBA e do seletor em 3,3 V.
- **Por adaptador**, além do regulador:
  - `ngp` (desenhado, D301): conector de 36 posições do OSCR; piloto do bloco (menor placa, origem OSCR). O grampo é só o 220 Ω: o Q5 do seletor desliga a carga no modo 5 V, que o adaptador não tem.
  - `supervision` (desenhado, D303): manter L0 a L3 nos pinos 42 a 45 (PL1 a PL4), como o v1.0 (D288).
  - `pokemini` (desenhado, D303): conector de 33 posições em uma fileira, como o v1.0.
  - `vsmile` (desenhado, D303): `WE` e `RAMCS` sem ligação, como no cobre do v1.0.
  - `ws` (desenhado, D303): `CLK` direto ao dedo 33, sem jumper.
  - `jammerpro` (desenhado, D303): `SCLK` (6, 7, 27 e 28 do conector) no **dedo 28** (D272), 62 dedos.
  - `leapster` (desenhado, D303): `SCL` (30A) no **dedo 2** (D278); conferir à mão, porque as 4 fileiras desencontradas ficam fora da ferramenta.

### 4.3 H2: TI-99 com 62 dedos (descartada pela D290: vale a F4)

5 V, sem regulador. `GRC` (pino 27 do conector) no dedo 28 (PA0, D273); o pino 57 fica sem ligação; o pad do módulo de −5 V (DD0315NA) continua como no v1.0.

### 4.4 V1 e V2: Vectrex e TRS-80 (só se F1 ou F2 reprovarem)

`/OE` (12) ao GND no Vectrex e `E` (6) ao +5V no TRS-80; dedo 57 sem ligação. Nada mais muda.

## 5. Ferramenta

**T1.** `tools/adaptador_conferencia.py` ganha regras por adaptador, para conferir as v1.1 e vigiar os v1.0:

- VCC do cartucho **fora** da rede dos pinos 27 e 58 nos de 3,3 V (hoje ela só informa os rótulos do conector no VCC);
- pino 57 sem ligação, menos onde o plano o usa (`msx`, `a7800`, `a8bit`, `c64`) ou o firmware o prende (`vectrex`, `trs80`);
- sinal de relógio no pino certo (`SCLK` no 28, `SCL` no 2, `GRC` no 28 ou no 48, `CLK` do WonderSwan no 33).

Saída com código diferente de zero quando uma regra falha, para entrar no conjunto de conferências (`check_adaptadores.py`).

## 6. Plano

| Etapa | Entrega | Verificação |
|---|---|---|
| 0 | Respostas às decisões da seção 7 (feito: D289, D290) | — |
| 1 | F1, F2, F3 (feitas, D289) e F4 (feita, D291) no firmware; decisão nova em `decisoes.md`; textos do PC só se mudar algum erro | build de todos os ambientes, `pc-tests`, pytest do host, testes Kotlin; flash e RAM medidos |
| 2 (feita, D298) | M1 e M2 e o plano B do Vectrex e do TRS-80 nos READMEs do v1.0; plano e `adaptadores/README.md` atualizados | `check_adaptador_fontes.py` |
| 3 | T1 (feita, D297) | a ferramenta reprova os v1.0 que devem reprovar (3,3 V, `ti99`, `jammerpro`, `leapster`) e aprova o resto |
| 4 (feita, D301; layout aprovado pelo usuário em 2026-12-18) | Bloco H1 e borda de 46 e 62 dedos como biblioteca comum (`adaptadores/_lib/`); piloto no `ngp` ⏸ revisão visual com o usuário | ERC e DRC sem erro; ferramenta 100 % e T1 nos gerbers |
| 5 (feita, D303) | H1 no `supervision`, `pokemini`, `vsmile`, `jammerpro` e `leapster`; e no `ws` (com crédito ao splash5, D290) | idem, um por commit |
| 6 | (H2 descartada, D290) | — |
| 7 (feita, D302) | D1: seções do `gg` e do `sms` no plano e conferência | `check_adaptador_sega.py --gerbers` |
| 8 | Bancada, pelo usuário (seção 8) | logs e medidas |

## 7. Decisões do usuário (2026-12-07)

1. ~~**Vectrex e TRS-80:** firmware ou v1.1?~~ **Decidido (2026-12-07): firmware** (F1, F2 e F3; o v1.0 fica sem mudança; V1 e V2 só se a bancada reprovar).
2. **TI-99: F4** (D290): `GRC` no PL7, pino 48; v1.0 com corte e fio, sem PCB novo. H2 descartada.
3. **Bloco de 3,3 V: grampo igual ao do seletor** (D290), sem resistores em série.
4. **LDO: MCP1700-3302E** em TO-92 (D290).
5. **WonderSwan: v1.1 com regulador a partir do PCB do splash5, com crédito** (D290), sem esperar permissão.
6. **Jaguar: v1.0 com o fio** (M1, D290); sem v1.1.

## 8. Bancada (para quando houver hardware)

- **Vectrex (F1):** 0 V no dedo 57 com o núcleo rodando; jogo de 4 KB com CRC32 da base.
- **TRS-80 (F2):** cerca de 3,3 V no dedo 57; Predator ou RoboCop com os quatro bancos diferentes.
- **Jaguar (M1):** continuidade do pino 14 do primeiro 74HC595 ao dedo 4; leitura de um cartucho.
- **TI-99 (F4):** com o corte e o fio, GROM 3 com o $AA no começo; com o núcleo rodando, o pino 57 sem nível imposto pelo Si5351 (alta impedância, D291).
- **Toda v1.1 de 3,3 V:** sem cartucho, 3,3 V no VCC; com cartucho e o Mega com os sinais altos, VCC até 3,6 V; só então a leitura.
