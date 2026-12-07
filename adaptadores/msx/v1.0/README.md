# MSX, adaptador v1.0

PCB original do adaptador de MSX ("MSX Plug-in v0.2, 05-28-2023") para o slot de SNES do OSCR, **sem mudança**: `MSX.Adapter.zip`.

| Campo | Valor |
|---|---|
| Autor | sakman55 (quem postou o anexo na discussão; conferido no texto, D286) |
| Origem | <https://github.com/sanni/cartreader/files/11717120/MSX.Adapter.zip>, anexo da discussão <https://github.com/sanni/cartreader/discussions/354> |
| Licença | nenhuma declarada. Permissão do autor na mesma discussão (2023-02-06): "Everyone is free to use the designs as they see fit" (<https://github.com/sanni/cartreader/discussions/354#discussioncomment-4878961>); ele pede que quem lucrar com o projeto retribua ao sanni. Entra com crédito; sai a pedido do autor |
| SHA-256 | `326988900305d99fcb36f02745bd446ab941424e8d2aa805cbfdf752f6ffc740` |
| Baixado em | 2026-12-07 |
| Conteúdo | `msx.zip` (gerbers EAGLE: GTL, GBL, GTO, GBO, GTS, GBS, GTP, GBP, GKO e furação XLN), fotos de frente e de trás, `Cart Connector.txt` |

**Conector do cartucho:** 50 pinos (2 × 25), passo de 0,100" (2,54 mm); os protótipos usaram o AMP/TE 5530843-5, alternativa Sullins EBC25DCWN (nota do autor). O PCB é passivo: só o conector.

**Conferência (D261):** as ligações extraídas dos gerbers de cobre com `tools/gerber_net.py` batem com as 32 linhas da tabela de `docs/planos/adaptadores.md#adaptador-msx`. /IORQ (11), /M1 (9) e /RFSH (6) ficam sem ligação, como no OSCR.

**Fabricação:** PCB de 1,2 mm. **Nunca rodou em hardware.**
