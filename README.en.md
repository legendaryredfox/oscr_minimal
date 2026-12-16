# oscr_minimal — SNES / NES / Famicom / Mega Drive / GBA cartridge dumper

*Languages: [Português (pt-BR)](README.md) · **English** · [Русский](README.ru.md) · [中文](README.zh.md). The Portuguese version is the reference; most documents under `docs/` are in Portuguese only.*

A shield for the **Arduino Mega 2560 (R3)** that reads ROMs and saves from game cartridges over USB, straight to the PC.
No LCD, no SD card. One cartridge at a time.

> **Status (2026-11-28):** 12 boards with KiCad projects and gerbers, firmware (an OSCR fork with a serial protocol), a Python CLI, and a Kotlin CLI and GUI (pt-BR, en, ru, zh). **One board has been assembled and tested with real cartridges:** the `16_bits` v1.0 read SNES with a CRC32 matching No-Intro and read and wrote rewritable Mega Drive cartridges (D233 to D247). The other 11 boards have not been ordered or assembled. See "What has been tested and what is missing".

## Attribution

Based on the **Open Source Cartridge Reader (OSCR)** by sanni and community.

- Original hardware: <https://github.com/sanni/cartreader> (license **CC BY 4.0**).
  Current upstream: <https://github.com/oscartreader>.
- Original firmware: GPL v3. This project's firmware stays GPL v3.
- Slots (symbols and footprints) copied from the OSCR, with the changes described in `boards/_lib/README.md`.

Adapted by: <https://github.com/legendaryredfox/oscr_minimal>

Credits for every project this one is based on (OSCR, authors of the cores and adapters, sd2snes, ardpicprog, libraries): [`CREDITOS.md`](CREDITOS.md) (Portuguese).

## Differences from the original OSCR

This project is not a reimplementation: the firmware is the OSCR's and the boards keep its pinout. What changes is **where the interface lives** (on the computer, not on the device) and **the size of the hardware**.

| | Original OSCR | This project |
|---|---|---|
| **Use** | Standalone device: LCD, rotary button and SD card; the PC is optional | Computer only: control and files over USB. **No LCD, no buttons, no SD card, no RTC** |
| **Where ROMs and saves go** | To files on the SD card | Straight to the PC through a binary serial protocol (CRC32 frames, ACK per block, 1,000,000 baud with fallback to 500,000 and 115,200); the firmware never stores a file |
| **Board** | HW5: SMD board with an embedded Mega Pro module and every slot | A **100 % through-hole** shield on a plain **Arduino Mega 2560 R3**, hand-solderable; several variants by system combination (`boards/README.en.md`), from the minimal two-slot one to the complete one |
| **Pinout** | HW5 | **Identical**: every signal of every slot goes to the same Mega pin, so the OSCR read cores run unchanged (`boards/<board>/docs/pinmap.md` holds the table cross-checked against the OSCR) |
| **Slot voltage** | 3.3 V / 5 V switch and VSELECT | 5 V fixed on the SNES, NES, Famicom, Mega Drive and Master System slots; 3.3 V on the GBA and N64 slots (own regulator). Some recent board versions have an optional 3.3 V / 5 V selector with a jumper lock. 5 V is **not** switched off by software |
| **Clock and CIC** | Si5351 and CIC depending on the board version | Si5351 module on a female header; SNES CIC on a PIC12F629 in a socket on the board itself (the RP2040 alternative is paused and open as *help wanted*, issue #27) |
| **Menus and buttons** | Menus on the LCD | The protocol command loop (`firmware/oscr/src/dumper/`) calls the core functions directly, **with no menu**; fatal errors and button waits return to the loop instead of hanging |
| **Game identification** | CRDB database on the SD | On the PC: No-Intro and NES 2.0 databases (CRC32, SHA-1), search and file name by game (`--db`, `--game`) |
| **Write safety** | Through the menu | The PC backs up the save before writing, reads it back and compares afterwards, asks for confirmation and refuses sizes that do not fit the chip |
| **Interface** | Screen and buttons | Python CLI, Kotlin CLI (same contract, JSON output for scripts and agents) and Kotlin GUI for Linux, macOS and Windows (pt-BR, en, ru, zh) |
| **Flashing the firmware** | Upstream tools | `dumper firmware-flash` or the GUI card; with the board selected, the program checks the firmware, writes the board profile to EEPROM and, if support is missing, flashes the right image after asking for confirmation |

### Firmware: what comes from the OSCR and what is ours

- **Base:** the new OSCR firmware (`vendor/oscr/firmware`), copied to `firmware/oscr/`. `user.ini` selects the cores: SNES (with Sufami Turbo, GPC, Satellaview and SF Memory), NES/Famicom, Mega Drive, Master System, N64, GB/GBC/GBA, the flash programmer and the self-test, plus 34 other systems through an adapter on the SNES slot (F-20: Atari 2600/5200/7800/8-bit/Lynx/Jaguar, ColecoVision, Neo Geo Pocket, Vectrex, Arcadia 2001, RCA Studio II, Tomy Pyuuta, Supervision, PV-1000, Bally Astrocade, Channel F, Odyssey 2, Pokémon Mini, V.Smile, MSX, TRS-80 Color Computer, Commodore VIC-20, Commodore 64, Bandai Little Jammer, Virtual Boy, Intellivision, PC Engine / TurboGrafx-16, WonderSwan, Pocket Challenge W, Little Jammer Pro, TI-99/4A, Casio Loopy, Super A'can and Leapster; adapters not designed yet, `docs/planos/adaptadores.md`) and, as systems of their own in the GB family, the GB Smart Card 32M and the GB Memory Module (D249, D250). The Capcom CPS3 (cartridge BIOS and SIMMs: read, erase and write) goes through an adapter on the **Mega Drive slot** (D280). With it, every upstream system is enabled.
- **Project rule:** call the OSCR function directly and write our own code only at the seams. Where we diverge, the reason is in `docs/decisoes.md`.
- **Code that is only ours** (`firmware/oscr/src/dumper/`): the protocol and the session; `StreamFile`, a virtual file that sends the bytes over serial instead of the SD; the command loop; the board profile (`BOARD`, in EEPROM); the voltage command (`VOLT`); the Si5351 calibration (`CLOCK`, stored in EEPROM instead of the SD file `snes_clk.txt`); and `SELFTEST`.
- **Patches to upstream:** few, marked with `OSCR_DUMPER` or "fork": the file and `sd` types in `Storage`, the muted text UI (`ClockedSerial.mute`), the error and `waitButton` handling in `ascii.cpp`, and `main.cpp` (our own loop instead of the menu).
- **Baud:** 1,000,000, against upstream's 250,000, set by the `monitor_speed` of the `mega-embed` board in `user.ini`.
- **Known limits of the serial stream:** reading is sequential only (no `seek`), and what a core reads back to verify a written save returns 0 bytes; so verification is up to the PC, which reads back after writing.
- Full map and status: `docs/referencia/fork-oscr.md`. Every OSCR function and where it lives here: `docs/referencia/funcoes-oscr.md`.

### What this does **not** replace

- The original OSCR has years of use with real cartridges. **This fork has little hardware validation:** a single board (`16_bits` v1.0), a few SNES and Mega Drive cartridges, Linux only. Every hardware step found and fixed problems, from a wrong baud rate and a firmware flash that hung (D196 to D199) to serial reception during flash writes (D245) and the `detect` false positive with an empty slot (D246). The OSCR cores are the usual ones, but what surrounds them (protocol, boards, call sequence) is new, and the other systems have never run on hardware.
- If you want a standalone reader with no computer, use the original OSCR.
- OSCR functions still missing here: `docs/referencia/funcoes-oscr.md`.

## Contents

| Folder | What it holds |
|---|---|
| `CLAUDE.md` | Design decisions and phases (also serves as instructions for coding assistants) |
| `boards/` | **Hardware variants**, one folder each (index and status in `boards/README.en.md`). With KiCad project and gerbers: `16_and_8_bits/` (5 slots), `16_bits/` (SNES and Mega Drive) and the one- or two-system ones: `megadrive/`, `snes/`, `nes/`, `famicom/`, `famicom_nes/`, `megadrive_sms/` (Mega Drive and Master System), `8_bits/` (NES, Famicom and Master System), `gb_gba/`, `n64/`, `completa/` (seven slots) |
| `boards/<board>/docs/pinmap.md` | **Source of truth** for each board: slot pin → Mega pin (the `16_and_8_bits` one is generated by `tools/gen_pinmap.py`; the others are subsets of it) |
| `docs/decisoes.md` | Log of decisions, deviations and open items |
| `boards/<board>/hardware-<version>/` (one folder per version), `fab/`, `docs/` | KiCad 10 project (`dumper.kicad_pro/_sch/_pcb`), gerbers and JLCPCB zip (`fab/PEDIDO.md` explains how to order) and each board's `bom.md`/`montagem.md` |
| `boards/_lib/` | KiCad symbols and footprints shared by the variants |
| `docs/referencia/uso.md` | **User guide**: use cases, per-system scenarios and troubleshooting |
| `docs/referencia/protocolo.md`, `docs/referencia/cli.md`, `docs/referencia/fork-oscr.md`, `docs/referencia/funcoes-oscr.md`, `docs/referencia/limites.md` | Serial protocol, CLI guide, what the fork changes in the OSCR, inventory of OSCR functions and known limits |
| `docs/planos/` | What has not been done yet: `pendencias.md` (ids and what is missing), `adaptadores.md` (F-20 adapters), `melhorias-megadrive.md`, `placa-v1.3-rp2040.md` |
| `docs/planos/placa-v1.3-rp2040.md`, `firmware/cic_rp2040/` | SNES CIC on an RP2040-Zero instead of the PIC (paused, *help wanted* in issue #27; the boards use the PIC12F629) |
| `firmware/`, `host/`, `gui/` | Shared by every variant |
| `database/oscr/` | Game database (24,007 entries, CRC32) from the legacy OSCR, GPL v3, plus `json/` (databases from `oscr-databases`, 4.9 thousand new CRC32s; the source repository declares no license, D127); loaded automatically by the host and the GUI (D88, D127) |
| `tools/` | Hardware scripts: `check_netlist.py` (`--board <board>`), `export_fab.sh`, `gen_pinmap.py`, `build_lib.py`, `fill_zones.py` and the per-board ones (`megadrive/`, `snes/`, `nes/`, `famicom/`, `famicom_nes/`, `gb_gba/`, `revisao/`); see `tools/README.en.md` |

## Adapters and reference repositories

The cartridge-reading code comes from the OSCR; what changes per system is the adapter. Sources consulted and adapters the firmware recognizes (D136, D137):

| Reference | What for |
|---|---|
| <https://github.com/sanni/cartreader> (`hardware/` folder: `mastersystem_adapter`, `six_slot_adapter`, `*_adapter`) | KiCad of the OSCR adapters; the `megadrive_sms` Master System slot and the slot footprints come from here (CC BY 4.0). Archived since 2026-06 |
| <https://github.com/oscartreader/oscr-firmware> | current OSCR firmware (GPL v3), base of the fork in `firmware/oscr/` |
| <https://github.com/oscartreader/oscr-databases> | game databases and the flash chip table (`database/oscr/`, D127 and D135; no declared license) |
| <https://github.com/oscartreader/oscr-hardware> | hardware repository of the new upstream (empty on 2026-11-08) |
| <https://github.com/sanni/cartreader/discussions/874> | Game Gear adapter discussion (slot with the RetroSix connector) |
| <https://www.raphnet.net/electronique/sms_cartridge_programmer/index_en.php> | **Raphnet** Master System / SG-1000 adapter (`SMSRaphnet` and `SG1000Raphnet` modes of `SMS.cpp`) |
| <https://forum.retrode.com> | **Retrode** adapters (`SMSRetrode`, `GGRetrode` of `SMS.cpp`) |
| <https://www.retrosix.wiki> | Game Gear and other Sega cartridge pinouts |
| <https://www.smspower.org/maxim/Documents/Pinouts> | cartridge connector pinout of the Master System, Mark III and SG-1000 |

**Game Gear and SG-1000** have no slot of their own on this project's boards: they use an adapter in the Mega Drive slot (Retron 3in1, Retrode, Raphnet). The adapters I found are commercial; **I found no open (KiCad) files** for them. If an open-source adapter shows up, add its link here.

**Adapter voltage (D138).** The slots are 5 V; common Mega Drive and Master System flashcarts need that (they regulate 3.3 V internally). The selector versions of the Mega Drive, SMS, NES and Famicom boards (v1.1 or v1.2, depending on the board) have the **3.3 V / 5 V selector** (5 V by default, `--voltage 3v3` for 3.3 V, a warning when going from 3.3 V to 5 V) and the J1 "TRAVA 3,3 V" (3.3 V lock) jumper; every board has the optional F1 fuse (5×20 mm, 500 mA, in a clip holder, replaced without soldering). Game Gear adapter or 3.3 V cartridge: check the adapter voltage before powering up. Details: `docs/decisoes.md` D138.

## Warning

- **Use at your own risk.** Hardware and software come with no warranty (CC BY 4.0 and GPL v3). Boards and firmware are experimental.
- **One cartridge at a time.** The boards feed 5 V to the SNES, NES, Famicom, Mega Drive and Master System slots; the GBA and N64 slots are 3.3 V (own regulator), and the versions with a voltage selector can put the slot at 3.3 V. Unplug USB before swapping cartridges and **do not use a GB/GBA adapter** on a board without the GBA slot.
- **Writing a ROM erases the chip**, and aborting midway leaves the chip half-written. Back up the save before writing and start with cartridges of no value (`docs/referencia/uso.md`, section 7).
- **Legal use.** The tool is meant for backing up cartridges you own. This repository distributes no ROMs, BIOS or keys; `database/oscr/` only has the OSCR lists of names and CRC32s.
- Nintendo, Super Nintendo, Famicom, Game Boy, Sega, Mega Drive and other names are trademarks of their owners, cited only to state what the project is compatible with. No affiliation with those companies or with the OSCR project.

## What has been tested and what is missing

Measured coverage (Python 90 %, Kotlin 91.7 % of lines, plain C++ on the PC) and what no test reaches: [`docs/referencia/cobertura-testes.md`](docs/referencia/cobertura-testes.md).

**Tested on the PC (2026-11-28):** Python host (`cd host && python3 -m pytest -q`, 509 tests), firmware (`make -C firmware/oscr/pc-tests test`, 29 binaries for the protocol and pure rules; `pio run -e SerialASCII` builds, 81 % of flash and 69 % of RAM), Kotlin GUI and CLI (`cd gui && ./gradlew :shared:jvmTest :desktopApp:compileKotlin :cliApp:compileKotlin`; the window opens on a virtual display, `tools/gui_smoke.sh`), the 12 boards in 22 versions (`python3 tools/check_all_boards.py`: ERC, DRC with no unconnected items, netlist against `pinmap.md`, silkscreen and SHA-256 of the zips; 0 errors in D191) and the adapter tables (`tools/check_adaptador_*.py`). The CI (`.github/workflows/ci.yml`) has never run.

**On hardware, Linux only:**

- Mega without shield (2026-11-21, D196 to D199): baud, firmware flashing from the GUI, self-test, board profile.
- Assembled `16_bits` v1.0 (2026-11-27 and 28, D233 to D247): fit on the Mega and slot footprints checked; self-test with no findings; Si5351 present (the first module was faulty, the second works in the same header).
  - **SNES:** Super Star Wars - Return of the Jedi read twice, CRC32 `4A5F30D8` matching No-Intro.
  - **Mega Drive:** Rolling Thunder 2 and Metal Gear read (the dump runs in an emulator); rewritable cartridges of the md rewriter and KY Technology kinds (S29GL064N) **written**, ROM and save verified.
  - Design flaw found: parts above the Mega's USB-B connector (K-5, D238); fixed on the `16_bits` v1.0 and the `famicom_nes`, still pending on the others.
- Five PIC12F629 programmed and verified by read-back; none tested with an SA-1 cartridge (D214, D220; test request in issue #28).

**Missing:** hardware tests of NES, Famicom, Master System, N64, GB/GBC/GBA and the adapter systems (*help wanted* issues #1 to #26 on GitHub; procedure in section 7 of `docs/referencia/uso.md` and in `docs/referencia/teste-de-bancada.md`); writing SNES SRAM; assembling the other boards and checking slot measurements, label side and standoffs against the real parts; reviewing the autorouter layouts by hand in KiCad; designing the F-20 adapters; serial at 1,000,000 baud on macOS and Windows; review of the ru and zh translations; dmg and msi. The only board ordered is the original `16_bits` v1.0; the next one will be the `famicom_nes` v1.0 (D251). Full list and what is missing from the OSCR: `docs/planos/pendencias.md` and `docs/referencia/funcoes-oscr.md`.

## SNES CIC: alternatives to the 8-pin chip

The SNES boards use the **PIC12F629** (DIP-8, socketed, programmed with the OSCR `snescic-lock-resync.hex`); it is only needed for SA-1 cartridges. It still has to be tested with a real SA-1 cartridge: if you have one, you can help through issue #28 (D255). The RP2040-Zero alternative, which runs the same program in an interpreter (`docs/planos/placa-v1.3-rp2040.md`, `firmware/cic_rp2040/`, D89), is **paused** and open as *help wanted* in issue #27 (D254); it has never run on hardware.

## Verification

```
python3 tools/check_netlist.py --board <board>        # schematic netlist vs boards/<board>/docs/pinmap.md
kicad-cli sch erc boards/<board>/hardware-<version>/dumper.kicad_sch                # ERC
kicad-cli pcb drc --schematic-parity boards/<board>/hardware-<version>/dumper.kicad_pcb   # DRC
python3 tools/check_all_boards.py                     # every board and version at once
tools/export_fab.sh <board> <version>                 # gerbers, drill, BOM and zip in boards/<board>/fab/
```

## Recreating `vendor/` (not versioned)

```
mkdir -p vendor/oscr && cd vendor/oscr
git clone --depth 1 https://github.com/sanni/cartreader legacy
git clone --depth 1 https://github.com/oscartreader/oscr-firmware firmware
```

`tools/gen_pinmap.py` reads `vendor/oscr/legacy/` (pinout.ods, KiCad schematics, firmware).

## Contributing

See `CONTRIBUTING.md`. Hardware tests help the most: open an issue with the "Teste em hardware" (hardware test) template (board, cartridge, version, logs).

## Requirements

KiCad 10.0.8 (`kicad-cli`), Python 3.11+. To redo layouts: the KiCad MCP server (Python with `pcbnew`) and Freerouting; see `tools/README.en.md` and `docs/decisoes.md` (D92 to D101).

## License

Hardware: **CC BY 4.0**. Software: **GPL v3 or later**. Same licenses as the OSCR; see `LICENSE.md`.
