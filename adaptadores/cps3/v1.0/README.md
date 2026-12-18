# Capcom CPS3: placa de ligação v1.0 (slot Mega Drive)

Placa desenhada aqui para as placas deste repositório. De um lado, a borda de 64 contatos do **slot Mega Drive**; do outro, dois soquetes onde entra o [CPS3-OSCR-Adapter](https://github.com/herzmx/CPS3-OSCR-Adapter) de herzmx, que leva o cartucho e os SIMMs. **Esta placa não substitui a de herzmx: são precisas as duas.** **Nunca foi montada nem rodou em hardware.**

A posição das duas fileiras é a dos headers J1 e J2 do OSCR HW5, medida no `loopy_adapter` do Open Source Cartridge Reader (sanni), CC BY 4.0. Nada do desenho de herzmx (CC BY-SA 4.0) foi copiado.

![Frente](render-cima.png)
![Verso](render-baixo.png)

## Pedido

| Arquivo | Placa (mm) | Camadas | Espessura | SHA-256 |
|---|---|---|---|---|
| `pedido/cps3-v1.0-jlcpcb.zip` | 103,0 × 92,0 | 2 | **1,2 mm** | `de84cd100a4d326c84539d91c99d84df334d9be2cc576a0122a8a54d76945819` |

Acima de 100 × 100 mm a JLCPCB cobra mais que o preço mínimo.

## Peças

| Ref. | Peça | Observação |
|---|---|---|
| C1 | 100 nF cerâmico, passo de 5 mm | do 5 V ao GND |
| J2 | soquete fêmea 1 × 38, 2,54 mm | fileira C, a de cima (`CART-SLOT-TOP-ROW` de herzmx) |
| J3 | soquete fêmea 1 × 36, 2,54 mm | fileira B, a de baixo (`BOTOM-SLOT-ROW` de herzmx) |

Ligações: a tabela de `docs/planos/adaptadores.md#adaptador-cps3`. O `A23` (B27) e o `RST_CPUC` (B8) vão ao GND, porque o slot Mega Drive não leva esses pinos do Mega e o núcleo os mantém sempre em nível baixo. O contato B32 do slot (`/CART`) fica sem ligação: só a detecção do cartucho de Mega Drive o usa.

## Antes do primeiro cartucho

1. Nas placas com seletor de tensão, deixe o slot Mega Drive em **5 V**: as flashes do CPS3 são de 5 V.
2. Com a placa fora do slot, meça: sem curto entre C1 (VCC) e C38 (GND); C1 com B36; B1 com C38.
3. Encaixe a placa de herzmx nos soquetes **sem cartucho** e confira que os pinos caem certos: C1 com o `VCC` e C38 com o `GND` da fileira de cima, B1 com o `GND` e B36 com o `VCC` da de baixo. As medidas das fileiras vêm do desenho do OSCR, não da placa de herzmx na mão.
4. **Espaço:** a placa de herzmx desce abaixo da fileira B e passa por cima do slot. Confira que ela não toca em nada.

## Como foi gerado

`tools/adaptadores/build_lib.py` (biblioteca), `tools/adaptadores/gera.py cps3` (esquemático e PCB, com as ligações tiradas da tabela do plano) e `tools/adaptadores/fecha.sh cps3` (Freerouting, DRC, ERC, gerbers e renders). Conferência nos gerbers: `python3 tools/check_adaptador_cps3.py --gerbers`. Rodar de novo refaz o roteamento e muda o pacote e o SHA-256.
