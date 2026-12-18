# Casio Loopy: adaptador v1.1 (para o slot SNES)

Adaptador desenhado aqui para as placas deste repositório. O [v1.0](../v1.0/README.md), de partlyhuman, e o `loopy_adapter` oficial entram nos headers da placa principal do OSCR HW5, que as placas daqui não têm; este entra no **slot de SNES**. O conector do cartucho tem os furos e as medidas do `loopy_adapter` do Open Source Cartridge Reader (sanni), CC BY 4.0. **Nunca foi montado nem rodou em hardware.**

![Frente](render-cima.png)
![Verso](render-baixo.png)

## O que muda em relação ao v1.0

- **Borda de 62 dedos do slot SNES** no lugar dos headers do HW5.
- **D5 e D7** (pinos 85 e 86 do cartucho) vão aos pinos 46 e 45 do slot, onde o firmware daqui os lê (D274).
- O `CLK` (pino 60) vai ao CLK2 do Si5351, como no oficial; o núcleo do OSCR não liga esse relógio para o Loopy.
- O cartucho é de 5 V: não há regulador.

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/loopy-v1.1-jlcpcb.zip` | 122,0 × 52,0 | 2 | **1,2 mm** | `32f42e3fc0360abd89b77c99ef7522306d689674f38961136497560e0a43ae38` |

Com 1,6 mm a placa não entra no slot. Acima de 100 × 100 mm a JLCPCB cobra mais que o preço mínimo.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| C1 | 100 nF cerâmico, passo de 5 mm | do 5 V ao GND |
| J2 | conector de cartucho de 90 pinos a 2,1 mm (4 fileiras desencontradas) | o mesmo do `loopy_adapter` do OSCR; medidas do desenho oficial, não conferidas na peça |

O cartucho entra com a **etiqueta do lado dos pinos 46 a 90** (para baixo na foto, como está escrito na placa).

## Antes do primeiro cartucho

1. Com o adaptador fora do slot, meça: sem curto entre o 5 V (dedo 27) e o GND (dedo 5).
2. Continuidade do pino 85 do conector ao dedo 46 e do 86 ao dedo 45.
3. **Espaço:** a placa tem 122 mm de largura e passa dos dois lados do slot. Confira, sem cartucho e com a placa desligada, se ela não toca nos slots e nas peças vizinhas.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py loopy` (esquemático e PCB, com as ligações tiradas da tabela de `docs/planos/adaptadores.md`) e `tools/adaptadores/fecha.sh loopy` (Freerouting, DRC, ERC, gerbers e renders). Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
