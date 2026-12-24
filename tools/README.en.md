# tools/

*Languages: [Português (pt-BR)](README.md) · **English** · [Русский](README.ru.md) · [中文](README.zh.md). The Portuguese version is the reference.*

Hardware support scripts. All of them run from the repository root. The general ones (`gen_pinmap.py`, `build_lib.py`, `plan_layout.py`...) point to the `boards/16_and_8_bits/` board; `check_netlist.py` and `export_fab.sh` take the board as an argument, and each board has its own script folder in `tools/boards/<board>/`. `tools/historico/` keeps a record of scripts that have already served their purpose (`pcb_v12/`, `revisao/`).

`render_board.sh <board> <versions...>` redoes `render-cima.png` and `render-baixo.png` inside each `boards/<board>/hardware-<version>/`; `gen_readme_versoes.py` redoes each version's `README.md` (D129).

| Script | What for | Needs |
|---|---|---|
| `check_netlist.py` | Checks the schematic netlist against `boards/<board>/docs/pinmap.md` (`--board <board>`: `16_bits`, `megadrive`, `snes`, `nes`, `famicom`, `famicom_nes`, `gb_gba`; on `16_bits` v1.2 it includes C5, C6, TPs and D50) (nets, VCC on 5V, GND). **Run it at the end of phases 3 and 5.** Exits with code 1 if anything differs. | `kicad-cli` 10 on the PATH, Python 3.11 |
| `check_all_boards.py` | Checks **every board and version** at once (K-1, D161): ERC and DRC with parity through `kicad-cli` (fails on unconnected items, shorts, clearance, dangling vias, missing parts), mandatory silkscreen (CC BY 4.0, version, label side, "UM CARTUCHO POR VEZ" — one cartridge at a time) and, on each board's current version, the netlist (`check_netlist.py`), README, renders, gerbers, BOM and the zip's SHA-256 against `PEDIDO.md`. `--board <board>`, `--no-drc` (fast), `--json`, `-j N`. About 90 s for the 22 versions. | `kicad-cli` 10, Python 3.11 |
| `check_usb_mega.py` | Checks whether any part sits above the Mega's USB-B connector (K-5, D238, D307): error on any board. Called by `check_all_boards.py`. | Python 3.11 |
| `check_carcacas.py` | Checks whether any tall part sits under the shell of a SNES, NES or Famicom cartridge (K-9, D330); with `--vagas REF`, lists the free spots for that part. Called by `check_all_boards.py`. | Python 3.11 |
| `gui_smoke.sh` | Opens the GUI on a virtual display (Xvfb `:97`), checks that the window appears and is not blank at normal and narrow width, and saves the screenshots (H-0b, D161). No board and no screen needed. | Xvfb, xdotool, ImageMagick, Java |
| `flash_budget.py` | Firmware flash and RAM budget (D162). `check`: builds `SerialASCII` and `SerialASCII_Volt` and fails above 95 % of flash or 80 % of RAM. `measure`: adds up the symbol sizes of `firmware.elf` per namespace (OSCR cores, infrastructure, dumper layer); table in `docs/referencia/fork-oscr.md`, section 6. | `pio` (PlatformIO), `avr-nm` from `firmware/oscr/toolchain` |
| `gen_perfis.py` | Generates the board profiles (`boards/perfis.json`, a copy in `host/oscr_host/perfis.json` and the Kotlin `perfis.tsv`) from each version's `pinmap.md` (slots) and "TRAVA 3,3 V" silkscreen (voltage selector). `--check` fails if any is out of date (a pytest test runs it). | Python 3.11 |
| `build_images.py` | Builds the firmware and creates `firmware/images/` (`.hex`, `manifest.json` and `manifest.tsv` with version, systems and SHA-256), from which the CLI and the GUI flash the Arduino (D162). Not committed to git. | `pio` |
| `gen_pinmap.py` | Generates `boards/16_and_8_bits/docs/pinmap.md` from the OSCR clone in `vendor/oscr/` (not versioned; see the root README to recreate it). | `vendor/oscr/`, Python 3.11 |
| `build_lib.py` | Generates the symbols and footprints in `boards/_lib/` (OSCR slots, Mega R3, Si5351). | Python 3.11 |
| `gen_connections.py`, `sync_net_names.py` | Generate and synchronize the schematic connections and net names. | Python 3.11 |
| `plan_layout.py` | Computes the positions of the slots and parts (D23). | Python 3.11 |
| `historico/pcb_v12/` | Record of the scripts that changed `16_bits` into v1.2 (D87): grid clearance map, A* router, C5, C6, `/CART` and test points. Reference, not a ready-made tool (`pcb_v12/README.md`). | Python from the KiCad MCP venv (`pcbnew`, `numpy`, `scipy`) |
| `boards/megadrive/`, `boards/snes/`, `boards/nes/`, `boards/famicom/`, `boards/famicom_nes/`, `boards/gb_gba/`, `boards/n64/`, `boards/16_bits/`, `historico/revisao/` | Scripts for the single-system boards (D92 to D95, D98, D100, D101) and for the review (D96, D97, D99, D104): each board's `place.py`; generic ones in `megadrive/` (`strip_sch.py`, `fix_nets.py`, `add_zones.py`, `stitch.py`, `frag_vias.py`, `tp_header.py`); `nes/sync_unconnected.py` and `retext.py`; `revisao/` (`widen_power.py`, `solid_pad.py`, `move_tps.py`, `silk_aviso_usb.py` from D104, `v12_c4.py` and `v12_silk.py` from D107, `schlib.py` and `v12b_*.py` from D108); `gb_gba/route_net.py`. See each board's README in `boards/`. | Python from the KiCad MCP venv |
| `troca/` | F1, J1, voltage selector and series resistors (D138) and the removal of the swap block (D139): `v138.py`, `sch_block.py`, `pcb_block.py`, `route.py`, `finish.py`, `sem_bloco.py`, `verifica.sh`, `boards.json`. See `docs/referencia/seletor-tensao.md`. `render_board.sh <board>` redoes `render.png`. | Python from the KiCad MCP venv, `kicad-cli` 10, Java and Freerouting |
| `importar_base_oscr.py` | Copies into `database/oscr/` the game databases of the legacy OSCR (`vendor/oscr/legacy/sd`) for the systems the project reads, with `ORIGEM.txt` and `INDEX.txt` (D88). Run it again when updating the clone. | Python 3.11, `vendor/oscr/` clone |
| `export_fab.sh` | `tools/export_fab.sh <board> <version>`: gerbers, drill, `bom.csv` and the two zips in `boards/<board>/fab/` (`HWDIR`/`GDIR` export a revision kept alongside, D97). | `kicad-cli` 10, `zip` |
| `gen_decisoes_index.py` | Regenerates the index of `docs/decisoes.md`. | Python 3 |
| `gen_cli_messages.py` | Generates `cli-messages.tsv` (the Kotlin CLI catalogue) from `host/oscr_host/cli/messages.py`; `--check` verifies it is up to date (D133). | Python 3 |
| `pic/` | Programming the PIC12F629 (PICkit 2 and Arduino Uno with ardpicprog, D90, D91). `pic/shield_uno/`: Uno shield in KiCad, with breadboard and perfboard guides (D102). | see `pic/README.md` and `pic/shield_uno/README.md` |
| `fill_zones.py` | Fills the copper zones through `pcbnew`. | Python from the KiCad MCP venv (`~/development/llms/KiCAD-MCP-Server`), KiCad 10 |

Warning: the KiCad MCP writes files non-atomically (a timeout once emptied a `.kicad_sch`). Copy `boards/16_and_8_bits/hardware-v1.1/*.kicad_*` before running in batch.

Gerbers: `kicad-cli pcb export gerbers --no-x2 --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"` (`--no-x2` reproduces the files in `boards/16_and_8_bits/fab/gerbers-v1.1`) and `kicad-cli pcb export drill`; then update the zip.
