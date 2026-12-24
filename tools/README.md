# tools/

*Idiomas: **Português (pt-BR)** · [English](README.en.md) · [Русский](README.ru.md) · [中文](README.zh.md).*

Scripts de apoio ao hardware. Todos rodam a partir da raiz do repositório. Os gerais (`gen_pinmap.py`, `build_lib.py`, `plan_layout.py`...) apontam para a placa `boards/16_and_8_bits/`; `check_netlist.py` e `export_fab.sh` aceitam a placa como argumento, e cada placa tem a sua pasta de scripts em `tools/boards/<placa>/`. `tools/historico/` guarda o registro de scripts que já cumpriram o papel (`pcb_v12/`, `revisao/`).

`render_board.sh <placa> <versões...>` refaz `render-cima.png` e `render-baixo.png` dentro de cada `boards/<placa>/hardware-<versão>/`; `gen_readme_versoes.py` refaz o `README.md` de cada versão (D129).

| Script | Para quê | Precisa de |
|---|---|---|
| `check_netlist.py` | Confere a netlist do esquemático com `boards/<placa>/docs/pinmap.md` (`--board <placa>`: `16_bits`, `megadrive`, `snes`, `nes`, `famicom`, `famicom_nes`, `gb_gba`; na `16_bits` v. 1.2 vêm C5, C6, TPs e D50) (nets, VCC no 5V, GND). **Rode ao fim das fases 3 e 5.** Sai com código 1 se algo diverge. | `kicad-cli` 10 no PATH, Python 3.11 |
| `check_all_boards.py` | Verifica **todas as placas e versões** de uma vez (K-1, D161): ERC e DRC com paridade pelo `kicad-cli` (falha com ligação aberta, curto, folga, via solta, peça faltando), silk obrigatório (CC BY 4.0, versão, lado da etiqueta, "UM CARTUCHO POR VEZ"), e na versão atual de cada placa a netlist (`check_netlist.py`), README, renders, gerbers, BOM e o SHA-256 do zip contra o `PEDIDO.md`. `--board <placa>`, `--no-drc` (rápido), `--json`, `-j N`. Cerca de 90 s para as 22 versões. | `kicad-cli` 10, Python 3.11 |
| `check_usb_mega.py` | Confere se alguma peça fica sobre o conector USB-B do Mega (K-5, D238, D307): erro em qualquer placa. Chamado pelo `check_all_boards.py`. | Python 3.11 |
| `check_carcacas.py` | Confere se alguma peça alta fica sob a carcaça de um cartucho de SNES, NES ou Famicom (K-9, D330); com `--vagas REF`, lista os lugares livres para a peça. Chamado pelo `check_all_boards.py`. | Python 3.11 |
| `gui_smoke.sh` | Abre a GUI num display virtual (Xvfb `:97`), confere que a janela aparece e não está em branco em largura normal e estreita e guarda as capturas (H-0b, D161). Sem placa e sem tela. | Xvfb, xdotool, ImageMagick, Java |
| `flash_budget.py` | Orçamento de flash e RAM do firmware (D162). `check`: compila `SerialASCII` e `SerialASCII_Volt` e falha acima de 95 % do flash ou 80 % da RAM. `measure`: soma o tamanho dos símbolos do `firmware.elf` por namespace (núcleos do OSCR, infraestrutura, camada do dumper); tabela em `docs/referencia/fork-oscr.md`, seção 6. | `pio` (PlatformIO), `avr-nm` do `firmware/oscr/toolchain` |
| `gen_perfis.py` | Gera os perfis das placas (`boards/perfis.json`, cópia em `host/oscr_host/perfis.json` e `perfis.tsv` do Kotlin) a partir do `pinmap.md` (slots) e do silk "TRAVA 3,3 V" (seletor de tensão) de cada versão. `--check` falha se algum ficou desatualizado (um teste do pytest roda isso). | Python 3.11 |
| `build_images.py` | Compila o firmware e cria `firmware/images/` (`.hex`, `manifest.json` e `manifest.tsv` com versão, sistemas e SHA-256), de onde a CLI e a GUI gravam o Arduino (D162). Não vai para o git. | `pio` |
| `gen_pinmap.py` | Gera `boards/16_and_8_bits/docs/pinmap.md` a partir do clone do OSCR em `vendor/oscr/` (não versionado; ver o README da raiz para recriar). | `vendor/oscr/`, Python 3.11 |
| `build_lib.py` | Gera os símbolos e footprints de `boards/_lib/` (slots do OSCR, Mega R3, Si5351). | Python 3.11 |
| `gen_connections.py`, `sync_net_names.py` | Geram e sincronizam as ligações e nomes de net do esquemático. | Python 3.11 |
| `plan_layout.py` | Calcula as posições dos slots e peças (D23). | Python 3.11 |
| `historico/pcb_v12/` | Registro dos scripts que alteraram a `16_bits` para a v. 1.2 (D87): mapa de folgas em grade, roteador A*, C5, C6, `/CART` e pontos de teste. Referência, não ferramenta pronta (`pcb_v12/README.md`). | Python do venv do KiCad MCP (`pcbnew`, `numpy`, `scipy`) |
| `boards/megadrive/`, `boards/snes/`, `boards/nes/`, `boards/famicom/`, `boards/famicom_nes/`, `boards/gb_gba/`, `boards/n64/`, `boards/16_bits/`, `historico/revisao/` | Scripts das placas de um sistema só (D92 a D95, D98, D100, D101) e da revisão (D96, D97, D99, D104): `place.py` de cada placa; genéricos em `megadrive/` (`strip_sch.py`, `fix_nets.py`, `add_zones.py`, `stitch.py`, `frag_vias.py`, `tp_header.py`); `nes/sync_unconnected.py` e `retext.py`; `revisao/` (`widen_power.py`, `solid_pad.py`, `move_tps.py`, `silk_aviso_usb.py` da D104, `v12_c4.py` e `v12_silk.py` da D107, `schlib.py` e `v12b_*.py` da D108); `gb_gba/route_net.py`. Ver o README de cada placa em `boards/`. | Python do venv do KiCad MCP |
| `troca/` | F1, J1, seletor de tensão e resistores em série (D138) e a retirada do bloco de troca (D139): `v138.py`, `sch_block.py`, `pcb_block.py`, `route.py`, `finish.py`, `sem_bloco.py`, `verifica.sh`, `boards.json`. Ver `docs/referencia/seletor-tensao.md`. `render_board.sh <placa>` refaz o `render.png`. | Python do venv do KiCad MCP, `kicad-cli` 10, Java e Freerouting |
| `importar_base_oscr.py` | Copia para `database/oscr/` as bases de jogos do OSCR legado (`vendor/oscr/legacy/sd`) dos sistemas que o projeto lê, com `ORIGEM.txt` e `INDEX.txt` (D88). Rode de novo ao atualizar o clone. | Python 3.11, clone `vendor/oscr/` |
| `export_fab.sh` | `tools/export_fab.sh <placa> <versão>`: gerbers, furos, `bom.csv` e os dois zips de `boards/<placa>/fab/` (`HWDIR`/`GDIR` exportam uma revisão guardada ao lado, D97). | `kicad-cli` 10, `zip` |
| `adaptadores/` | Adaptadores desenhados aqui (F-21: as v1.1 de 3,3 V, o `loopy` e o `cps3`; D301, D303, D304): `build_lib.py` (gera `adaptadores/_lib/`), `gera.py <chave>` (esquemático e PCB a partir da tabela do plano) e `fecha.sh <chave>` (Freerouting, DRC, ERC, gerbers, renders). | Python do sistema com `pcbnew`, KiCad 10, java e `~/.kicad-mcp/freerouting.jar` |
| `check_adaptador_sega.py` | Confere as tabelas do Game Gear e do Mark III (D302) contra o pinmap, o `SMS.cpp` e a pinagem do cartucho; com `--gerbers`, também as ligações dos pacotes. | Python 3; `--gerbers` pede gerbonara e shapely |
| `gen_decisoes_index.py` | Regera o índice de `docs/decisoes.md`. | Python 3 |
| `gen_cli_messages.py` | Gera `cli-messages.tsv` (catálogo da CLI Kotlin) a partir de `host/oscr_host/cli/messages.py`; `--check` confere se está em dia (D133). | Python 3 |
| `pic/` | Gravação do PIC12F629 (PICkit 2 e Arduino Uno com ardpicprog, D90, D91). `pic/shield_uno/`: shield do Uno em KiCad, com guias de protoboard e placa perfurada (D102). | ver `pic/README.md` e `pic/shield_uno/README.md` |
| `fill_zones.py` | Preenche as zonas de cobre pelo `pcbnew`. | Python do venv do KiCad MCP (`~/development/llms/KiCAD-MCP-Server`), KiCad 10 |

Atenção: o MCP do KiCad grava os arquivos sem atomicidade (um timeout já zerou um `.kicad_sch`). Copie `boards/16_and_8_bits/hardware-v1.1/*.kicad_*` antes de rodar em lote.

Gerbers: `kicad-cli pcb export gerbers --no-x2 --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"` (o `--no-x2` reproduz os arquivos de `boards/16_and_8_bits/fab/gerbers-v1.1`) e `kicad-cli pcb export drill`; depois atualize o zip.
