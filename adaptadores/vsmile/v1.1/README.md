# VTech V.Smile: adaptador v1.1 (regulador de 3,3 V)

Adaptador desenhado aqui para as placas deste repositório, em que o slot de SNES é de 5 V fixo. Baseado no `V.Smile.Adapter.zip` de sakman55, o [v1.0](../v1.0/README.md): mesma pinagem do cartucho e mesmas medidas do conector. Licença do original: nenhuma declarada; permissão do autor: uso livre (sakman55, D286). **Nunca foi montado nem rodou em hardware.**

![Frente](render-cima.png)
![Verso](render-baixo.png)

## O que muda em relação ao v1.0

- **O VCC do cartucho (pinos 24, 25 e 27) não vem mais do 5 V do slot.** Um MCP1700-3302E (U1) tira 3,3 V dos pinos 27 e 58.
- **R1, 220 Ω, do 3,3 V ao GND.** Uma carga fixa de 15 mA, para absorver a corrente que os sinais de 5 V do Mega injetam no 3,3 V pelos diodos de proteção do cartucho (o mesmo bloco do `ngp` v1.1, D301).
- O conector subiu 8 mm: a placa tem 48,8 mm de altura em vez de 40,8 mm, e 90 mm de largura em vez de 100 mm.

Os sinais continuam em 5 V, como em todas as placas daqui (D140).

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/vsmile-v1.1-jlcpcb.zip` | 90,0 × 48,8 | 2 | **1,2 mm** | `14bbc3666da8f5029133d471af8ef2fd6a55a21f8c16ad3902abfc5db5e8f085` |

Com 1,6 mm a placa não entra no slot.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| U1 | MCP1700-3302E/TO, TO-92 | 1 = GND, 2 = entrada, 3 = saída; face chata como no silkscreen |
| C1, C2 | 1 µF cerâmico, passo de 5 mm | entrada e saída do U1; sem eles o regulador pode oscilar |
| C3 | 100 nF cerâmico, passo de 5 mm | do 3,3 V ao GND, do lado do conector |
| R1 | 220 Ω, 1/4 W | grampo do 3,3 V |
| J2 | conector de borda de 2 × 25 posições, passo de 2,54 mm, AMP 5530843-5 ou Sullins EBC25DCWN (notas de sakman55), soldado nas duas faces; a 11ª posição é a chave do cartucho e não tem ligação | medidas do v1.0, não conferidas na peça |

- `WE` (1) e `RAMCS` (26) do cartucho ficam **sem ligação**, como no v1.0. O núcleo não usa nenhum dos dois; se algum cartucho com RAM der leitura instável, é o primeiro lugar a olhar.

## Antes do primeiro cartucho

1. Com o adaptador fora do slot, meça: sem curto entre o 5 V (dedo 27) e o GND (dedo 5); entre o 3,3 V (pino 3 do U1) e o GND, uma resistência de até 220 Ω, sem ser curto; sem continuidade entre o VCC do conector (pinos 24, 25 e 27) e o dedo 27.
2. No slot, **sem cartucho**: 3,3 V nos terminais do C3.
3. Com o cartucho e os sinais do Mega em nível alto, meça o C3 de novo: **não pode passar de 3,6 V**. Os 15 mA do R1 são cálculo, não medida. Se passar, desligue e não use: o grampo não deu conta.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py vsmile` (esquemático e PCB, com as ligações tiradas da tabela de `docs/planos/adaptadores.md`) e `tools/adaptadores/fecha.sh vsmile` (Freerouting, DRC, ERC, gerbers e renders). Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
