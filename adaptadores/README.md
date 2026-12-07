# Adaptadores de outros sistemas (F-21)

Os sistemas da F-20 (Commodore 64, MSX, Atari, Intellivision e os outros) não têm slot próprio nas nossas placas: entram por um **adaptador** encaixado num slot que já existe (quase sempre o de SNES). Esta pasta guarda os PCBs desses adaptadores, publicados pela comunidade do OSCR, com o crédito de cada autor. A pinagem de cada adaptador e a decisão que o fechou estão em `docs/planos/adaptadores.md` (âncora `#adaptador-<chave>`).

## Organização

```
adaptadores/
├── fontes.json            # origem de cada arquivo: URL, autor, licença, SHA-256, data, decisão que o conferiu
└── <chave>/               # mesma chave do sistema no protocolo e na CLI (c64, msx, ...)
    ├── v1.0/              # o mínimo que funciona com as nossas placas: o PCB original, sem mudança, quando a conferência pino a pino passa
    │   ├── <arquivo>.zip  # exatamente como foi baixado (gerbers, fotos, nota do conector)
    │   └── README.md
    └── v1.1/              # (quando houver) os opcionais ou a adaptação necessária
```

A mesma filosofia das placas (`boards/README.md`): **v1.0** é o mínimo que funciona; **v1.1** traz opcionais ou a adaptação necessária (por exemplo, um adaptador de 3,3 V no slot SNES de 5 V fixo).

## Licença e crédito

Os anexos da discussão [sanni/cartreader#354](https://github.com/sanni/cartreader/discussions/354) **não declaram licença**. Eles entram aqui sem mudança e com o crédito do autor (decisão do usuário, D262); **saem a pedido do autor**. O primeiro post da discussão avisa que os adaptadores podem ter licença diferente da do OSCR e pede para consultar o autor antes de modificar ou vender: uma v1.1 que mude um desses PCBs só entra depois dessa consulta. Os adaptadores de partlyhuman são CC BY 4.0 e os oficiais do OSCR seguem a licença do OSCR (CC BY 4.0 no hardware). Créditos gerais: `CREDITOS.md`.

## Fabricação

Os PCBs que encaixam no slot de SNES (ou de NES e N64) precisam de **1,2 mm** de espessura (aviso do primeiro post da discussão). Nenhum destes adaptadores foi montado nem testado com as nossas placas: **nunca rodou em hardware**.

## Conferência

`python3 tools/check_adaptador_fontes.py` confere que cada arquivo listado em `fontes.json` existe, tem o SHA-256 registrado e abre como zip, que cada pasta tem `README.md` com o autor e a origem, que cada chave tem seção em `docs/planos/adaptadores.md` e que nenhum arquivo da pasta ficou fora da lista.

| Chave | Sistema | Versão | Autor | Conferência pino a pino |
|---|---|---|---|---|
| `c64` | Commodore 64 | [v1.0](c64/v1.0/README.md) | sakman55 | D259 |
| `msx` | MSX | [v1.0](msx/v1.0/README.md) | sakman55 | D261 |
