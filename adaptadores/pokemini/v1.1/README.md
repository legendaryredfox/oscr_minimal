# Pokémon Mini: adaptador v1.1 (regulador de 3,3 V)

Adaptador desenhado aqui para as placas deste repositório, em que o slot de SNES é de 5 V fixo. Baseado no `Pokemon.Mini.Adapter.zip` de sakman55, o [v1.0](../v1.0/README.md): mesma pinagem do cartucho e mesmas medidas do conector. Licença do original: nenhuma declarada; permissão do autor: uso livre (sakman55, D286). **Nunca foi montado nem rodou em hardware.**

![Frente](render-cima.png)
![Verso](render-baixo.png)

## O que muda em relação ao v1.0

- **O VCC do cartucho (pinos A1, A7 e B1) não vem mais do 5 V do slot.** Um MCP1700-3302E (U1) tira 3,3 V dos pinos 27 e 58.
- **R1, 220 Ω, do 3,3 V ao GND.** Uma carga fixa de 15 mA, para absorver a corrente que os sinais de 5 V do Mega injetam no 3,3 V pelos diodos de proteção do cartucho (o mesmo bloco do `ngp` v1.1, D301).
- A placa encolheu: 64,5 × 60,0 mm em vez de 100,0 × 65,0 mm. O pescoço do conector tem a largura do original.
- A alimentação sai dos pads do conector (passo de 0,8 mm) com trilha mais fina que nos outros adaptadores.

Os sinais continuam em 5 V, como em todas as placas daqui (D140).

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/pokemini-v1.1-jlcpcb.zip` | 64,5 × 60,0 | 2 | **1,2 mm** | `4a6dd9cd67453f7ff38ffeb2475066a428459190c3be5469a873f649dc3dec96` |

Com 1,6 mm a placa não entra no slot.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| U1 | MCP1700-3302E/TO, TO-92 | 1 = GND, 2 = entrada, 3 = saída; face chata como no silkscreen |
| C1, C2 | 1 µF cerâmico, passo de 5 mm | entrada e saída do U1; sem eles o regulador pode oscilar |
| C3 | 100 nF cerâmico, passo de 5 mm | do 3,3 V ao GND, do lado do conector |
| R1 | 220 Ω, 1/4 W | grampo do 3,3 V |
| J2 | conector de cartucho e blindagem de metal tirados de um Pokémon Mini | medidas do v1.0, não conferidas na peça |

- O conector vem de um console com defeito: primeiro se dessolda a blindagem, depois o conector (nota do autor do v1.0). Os oblongos e os dois pads grandes fixam a blindagem e não têm ligação, como no v1.0.

## Antes do primeiro cartucho

1. Com o adaptador fora do slot, meça: sem curto entre o 5 V (dedo 27) e o GND (dedo 5); entre o 3,3 V (pino 3 do U1) e o GND, uma resistência de até 220 Ω, sem ser curto; sem continuidade entre o VCC do conector (pinos A1, A7 e B1) e o dedo 27.
2. No slot, **sem cartucho**: 3,3 V nos terminais do C3.
3. Com o cartucho e os sinais do Mega em nível alto, meça o C3 de novo: **não pode passar de 3,6 V**. Os 15 mA do R1 são cálculo, não medida. Se passar, desligue e não use: o grampo não deu conta.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py pokemini` (esquemático e PCB, com as ligações tiradas da tabela de `docs/planos/adaptadores.md`) e `tools/adaptadores/fecha.sh pokemini` (Freerouting, DRC, ERC, gerbers e renders). Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
