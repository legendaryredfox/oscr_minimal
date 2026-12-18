# Bandai Little Jammer Pro: adaptador v1.1 (regulador de 3,3 V)

Adaptador desenhado aqui para as placas deste repositório, em que o slot de SNES é de 5 V fixo. Baseado no `Bandai.Little.Jammer.Pro.Adapter.zip` de sakman55, o [v1.0](../v1.0/README.md): mesma pinagem do cartucho e mesmas medidas do conector. Licença do original: nenhuma declarada; permissão do autor: uso livre (sakman55, D286). **Nunca foi montado nem rodou em hardware.**

![Frente](render-cima.png)
![Verso](render-baixo.png)

## O que muda em relação ao v1.0

- **O VCC do cartucho (pinos 23 a 26) não vem mais do 5 V do slot.** Um MCP1700-3302E (U1) tira 3,3 V dos pinos 27 e 58.
- **R1, 220 Ω, do 3,3 V ao GND.** Uma carga fixa de 15 mA, para absorver a corrente que os sinais de 5 V do Mega injetam no 3,3 V pelos diodos de proteção do cartucho (o mesmo bloco do `ngp` v1.1, D301).
- **O `SCLK` (6, 7, 27 e 28 do conector) vai ao pino 28 do slot**, onde o firmware daqui o gera (D272), e não ao 57. Por isso a borda tem 62 dedos.
- O conector subiu 6 mm: a placa tem 48,5 mm de altura em vez de 42,5 mm, e 90 mm de largura em vez de 100 mm.

Os sinais continuam em 5 V, como em todas as placas daqui (D140).

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/jammerpro-v1.1-jlcpcb.zip` | 90,0 × 48,5 | 2 | **1,2 mm** | `793aba93eadce64e445a05248f66b0920bd959b1da7c6b1cb47209d6659b40e4` |

Com 1,6 mm a placa não entra no slot.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| U1 | MCP1700-3302E/TO, TO-92 | 1 = GND, 2 = entrada, 3 = saída; face chata como no silkscreen |
| C1, C2 | 1 µF cerâmico, passo de 5 mm | entrada e saída do U1; sem eles o regulador pode oscilar |
| C3 | 100 nF cerâmico, passo de 5 mm | do 3,3 V ao GND, do lado do conector |
| R1 | 220 Ω, 1/4 W | grampo do 3,3 V |
| J2 | conector de cartucho tirado de um WonderSwan | medidas do v1.0, não conferidas na peça |

- As MX25L do cartucho não toleram 5 V nas entradas pela folha de dados, e os sinais do Mega são de 5 V: é o adaptador com mais risco. O passo 3 abaixo é obrigatório.
- Não use o adaptador do WonderSwan com este cartucho, nem este com um de WonderSwan: o conector é igual e a ligação é outra.

## Antes do primeiro cartucho

1. Com o adaptador fora do slot, meça: sem curto entre o 5 V (dedo 27) e o GND (dedo 5); entre o 3,3 V (pino 3 do U1) e o GND, uma resistência de até 220 Ω, sem ser curto; sem continuidade entre o VCC do conector (pinos 23 a 26) e o dedo 27.
2. No slot, **sem cartucho**: 3,3 V nos terminais do C3.
3. Com o cartucho e os sinais do Mega em nível alto, meça o C3 de novo: **não pode passar de 3,6 V**. Os 15 mA do R1 são cálculo, não medida. Se passar, desligue e não use: o grampo não deu conta.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py jammerpro` (esquemático e PCB, com as ligações tiradas da tabela de `docs/planos/adaptadores.md`) e `tools/adaptadores/fecha.sh jammerpro` (Freerouting, DRC, ERC, gerbers e renders). Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
