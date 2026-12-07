# Commodore 64, adaptador v1.0

PCB original do adaptador de Commodore 64 para o slot de SNES do OSCR, **sem mudança**: `Commodore.64.Adapter.zip`.

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o anexo na discussão; conferido no texto, D286) |
| Origem | <https://github.com/sanni/cartreader/files/12571081/Commodore.64.Adapter.zip>, anexo da discussão <https://github.com/sanni/cartreader/discussions/354> |
| Licença | nenhuma declarada. Permissão do autor na mesma discussão (2023-02-06): "Everyone is free to use the designs as they see fit" (<https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961>); ele pede que quem lucrar com o projeto retribua ao sanni. Entra com crédito; sai a pedido do autor |
| SHA-256 | `964fe4ca55c1d2f21c86552c7baa49ca50167945935e1073c7e1158e379aea4f` |
| Baixado em | 2026-12-07 |
| Conteúdo | `c64.zip` (gerbers EAGLE: GTL, GBL, GTO, GBO, GTS, GBS, GTP, GBP, GKO e furação XLN), fotos de frente e de trás, `Cart Connector.txt` |

**Conector do cartucho:** 44 pinos (2 × 22), passo de 0,100" (2,54 mm); os protótipos usaram o EDAC 395-044-521-201 (nota do autor). O PCB é passivo: só o conector.

**Conferência (D259):** as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 33 linhas da tabela de `docs/planos/adaptadores.md#adaptador-c64`; o /EXROM usa o pull-up de 1 kΩ do pino 18 (/IRQ) que todas as placas com slot SNES têm, então não precisa de resistor no adaptador.

**Fabricação:** PCB de 1,2 mm. **Nunca rodou em hardware.**
