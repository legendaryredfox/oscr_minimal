# Neo Geo Pocket: adaptador v1.1 (regulador de 3,3 V)

Adaptador desenhado aqui para as placas deste repositório, em que o slot de SNES é de 5 V fixo. Baseado no `ngp_adapter.zip` de sanni (OSCR), o [v1.0](../v1.0/README.md): mesma pinagem, mesma borda e mesmos furos do conector. Licença: CC BY 4.0, como o original. Layout aprovado pelo usuário em 2026-12-18. **Nunca foi montado nem rodou em hardware.**

![Frente](render-cima.png)
![Verso](render-baixo.png)

## O que muda em relação ao v1.0

- **O VCC do cartucho (pino 18) não vem mais do 5 V do slot.** Um MCP1700-3302E (U1) tira 3,3 V dos pinos 27 e 58.
- **R1, 220 Ω, do 3,3 V ao GND.** É o grampo do seletor de tensão das placas (D290): uma carga fixa de 15 mA, para absorver a corrente que os sinais de 5 V do Mega injetam no 3,3 V pelos diodos de proteção do cartucho. No seletor o Q5 desliga essa carga no modo 5 V; aqui esse modo não existe, então o transistor saiu.
- O conector subiu 8 mm: a placa tem 45,0 mm de altura em vez de 37,0 mm. As peças ficam na faixa nova, abaixo do conector, fora da área do cartucho.
- O anel dos furos do conector passou de 0,975 para 1,2 mm.

Os sinais continuam em 5 V, como em todas as placas daqui (D140).

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/ngp-v1.1-jlcpcb.zip` | 64,5 × 45,0 | 2 | **1,2 mm** | `9529e3ef1f3e981302a564d743c593419a9731e0252351e7fc684588752d6a1e` |

Com 1,6 mm a placa não entra no slot.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| U1 | MCP1700-3302E/TO, TO-92 | 1 = GND, 2 = entrada, 3 = saída; face chata como no silkscreen |
| C1, C2 | 1 µF cerâmico, passo de 5 mm | entrada e saída do U1; sem eles o regulador pode oscilar |
| C3 | 100 nF cerâmico, passo de 5 mm | perto do pino 18 do conector |
| R1 | 220 Ω, 1/4 W | grampo do 3,3 V |
| J2 | conector de cartucho do Neo Geo Pocket, 36 posições | a peça comercial não foi identificada: os furos são os do adaptador do OSCR |

## Antes do primeiro cartucho

1. Com o adaptador fora do slot, meça: sem curto entre o 5 V (dedo 27) e o GND (dedo 5); entre o 3,3 V (pino 3 do U1) e o GND, uma resistência de até 220 Ω, sem ser curto; sem continuidade entre o pino 18 do conector e o dedo 27.
2. No slot, **sem cartucho**: 3,3 V nos terminais do C3.
3. Com o cartucho e os sinais do Mega em nível alto, meça o C3 de novo: **não pode passar de 3,6 V**. Os 15 mA do R1 são cálculo, não medida. Se passar, desligue e não use: o grampo não deu conta.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py ngp` (esquemático e PCB, com as ligações tiradas da tabela de `docs/planos/adaptadores.md`) e `tools/adaptadores/fecha.sh ngp` (Freerouting, DRC, ERC, gerbers e renders). Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
