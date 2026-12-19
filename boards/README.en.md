# boards/ — hardware variants

*Languages: [Português (pt-BR)](README.md) · **English** · [Русский](README.ru.md) · [中文](README.zh.md). The Portuguese version is the reference; the per-board READMEs and `docs/` are in Portuguese.*

Each folder is a minimal hardware version of the OSCR, as a shield for the Arduino Mega 2560 R3, USB only (no LCD, SD or RTC). Firmware, `host/` and `gui/` (repository root) are shared; what changes between boards are the slots and the pinout.

| Folder | Slots | Status |
|---|---|---|
| [`16_bits/`](16_bits/) | SNES, Mega Drive | **The only board ordered, assembled and tested with cartridges (v1.0 from 2026-11-03, D233 to D247):** SNES read and checked against No-Intro, Mega Drive read and written. KiCad project derived from `16_and_8_bits`, 108 × 86 mm. **Versions v1.0, v1.2 (no TVS) and v1.3 (voltage selector, no TVS and no 470 Ω resistors), D128, D139 and D140.** Gerbers for v1.2 (D87: `/CART` on D50, C5 and C6, test points at 2.54 mm, D99) and v1.0 (the former `rev2`: 0.8 mm power traces, D97; the zip of the original v1.0, with 0.3 mm traces, left the repository in D110). The repository v1.0 later gained C5 and C6 (D252) and moved R1 and R2 off the Mega's USB-B (K-5, D253); the assembled board is the earlier one |
| [`megadrive/`](megadrive/) | Mega Drive | KiCad project created from `16_bits` (D92), slot in the centre, 107 × 65 mm, v1.2 gerbers generated. **v1.2 with the 3.3 V / 5 V voltage selector (D138).** **v1.0 at 99.8 × 63.5 mm, for JLCPCB's cheapest batch (D299).** Nothing ordered |
| [`snes/`](snes/) | SNES | KiCad project created from `16_bits` (D93), socketed PIC12F629, 107 × 65 mm, v1.0 and v1.1 without selector (SA-1 needs 5 V). **v1.0 at 99.8 × 63.5 mm, for JLCPCB's cheapest batch (D299).** Nothing ordered |
| [`nes/`](nes/) | NES | KiCad project created from `16_and_8_bits` (D95), Si5351 without PIC, 110 × 65 mm, v1.2 gerbers generated. Famicom in `famicom/` or `famicom_nes/`. **v1.2 with the 3.3 V / 5 V voltage selector (D138).** **v1.0 at 99.8 × 62.5 mm, for JLCPCB's cheapest batch (D292).** Nothing ordered |
| [`famicom/`](famicom/) | Famicom | KiCad project created from `16_and_8_bits` (D98), no Si5351 and no PIC, 107 × 65 mm, v1.2 gerbers generated. **v1.2 with the 3.3 V / 5 V voltage selector (D138).** **v1.0 at 99.8 × 62.5 mm, for JLCPCB's cheapest batch (D293).** Nothing ordered |
| [`famicom_nes/`](famicom_nes/) | Famicom and NES | KiCad project created from `16_and_8_bits` (D100), Si5351 without PIC, 117 × 79 mm (D124), v1.1 gerbers generated. **v1.1 with the 3.3 V / 5 V voltage selector (D138).** K-5 fixed in both versions; **v1.0 is the next one to be ordered** (D251) |
| [`16_and_8_bits/`](16_and_8_bits/) | SNES, NES, Famicom, Mega Drive, GBA | KiCad project ready, 144 × 118 mm (v1.0, minimal with fuse) and 144 × 134 mm (**v1.1 with the 3.3 V / 5 V voltage selector on the NES, Famicom and Mega Drive slots**, D157). Nothing ordered |
| [`megadrive_sms/`](megadrive_sms/) | Mega Drive, Master System | KiCad project created from `megadrive` v1.1 (D136), 107.1 × 83.1 mm, **v1.0 without the swap block**, v1.0 gerbers generated. Nothing ordered. Open items: SMS label direction, SMS core in the firmware |
| [`8_bits/`](8_bits/) | NES, Famicom, Master System | KiCad project created from `famicom_nes` with the SMS slot of `megadrive_sms` (D153), 117.1 × 97.1 mm (v1.0, minimal with fuse) and 117.1 × 109.1 mm (v1.1, with the voltage selector). Nothing ordered |
| [`gb_gba/`](gb_gba/) | GBA; GB and GBC through an adapter | KiCad project created from `16_and_8_bits` (D94), 138 × 67 mm, v1.1 gerbers generated. **v1.0 at 99.8 × 87.1 mm, for JLCPCB's cheapest batch (D299).** Nothing ordered |
| [`n64/`](n64/) | N64 | KiCad project created from `16_and_8_bits` (D121), 3.3 V, Si5351 only for the EEPROM, 110.1 × 65.1 mm, v1.0 and v1.1 without selector (3.3 V board). **v1.0 at 99.8 × 60.5 mm, for JLCPCB's cheapest batch (D299).** Nothing ordered |
| [`completa/`](completa/) | SNES, NES, Famicom, Mega Drive, Master System, N64 and GBA | KiCad project created from `16_and_8_bits` with the SMS and N64 slots added (D156), 144.2 × 152.2 mm (v1.0, minimal with fuse) and 144.2 × 168.2 mm (v1.1, with the voltage selector on the 5 V slots except SNES). N64 is disabled in the firmware. Nothing ordered |
| [`_lib/`](_lib/) | Shared symbols and footprints | Used by every board with a KiCad project |

Each board with a project has a `render.png` (KiCad 3D render, top view, of the newest version) and, **inside each version folder** (`hardware-v1.0/` etc.), `render-cima.png` and `render-baixo.png` (top and bottom, 1768 × 1064, KiCad 3D render screenshot) next to the version's `README.md`; redo them with `tools/render_board.sh <board> <versions...>`. Each board's `docs/bom.md` lists the parts that can be left unpopulated, what stops working and which cartridges are affected.

## Cartridge swap, F1 and voltage selector (D138, D139)

The slots' 5 V is **not cut by software** on any board: the cartridge swap block (Q1, Q2, Q3, green and yellow LEDs, D19 and D53; D126 to D128) was removed in D139. To swap cartridges, **unplug USB**. What remains is F1 (a 5×20 mm 500 mA fuse holder, on every version) and, on the v1.1 boards with a 5 V slot, the 3.3 V / 5 V selector, the J1 "TRAVA 3,3 V" (3.3 V lock) jumper and the 470 Ω series resistors. Circuit and parts: [`docs/referencia/seletor-tensao.md`](../docs/referencia/seletor-tensao.md).

## How the schematics are drawn

For human reading (D122): local circuits (LED, resistors, capacitors, Si5351, PIC, regulator, pull-ups) have **direct wires** between pins; power uses the **symbols** `+5V`, `+3V3`, `+5V_CART` and `GND`; **net labels only on the long buses** between the Mega and the slots. The sheets are generated by `tools/sch/regen.py` (keeps parts, references and UUIDs, only redraws); `tools/sch/verify.py` checks that connectivity stayed identical and `tools/sch/sync_names.py` aligns the PCB net names (geometry does not change).

## Layout of each variant

```
boards/<variant>/
├── README.md        # slots, status, own decisions
├── hardware-v1.0/   # one folder per version (hardware-v1.1/ ...): KiCad project (dumper.kicad_pro/_sch/_pcb, fp-lib-table, sym-lib-table) and the version's README.md
├── fab/             # per version: gerbers-<version>/, bom-<version>.csv and dumper-<version>-jlcpcb.zip
└── docs/            # the variant's pinmap.md, bom.md, montagem.md (assembly)
```

The library tables point to `${KIPRJMOD}/../../_lib/`. A pinout identical to the OSCR HW5 is still the golden rule (`CLAUDE.md`, section 3). A new variant starts by copying the skeleton and generating its own `docs/pinmap.md`; `tools/check_netlist.py` accepts `--board <folder>` and `tools/export_fab.sh <folder> <version>` generates the factory files; `gen_pinmap.py` and the other general scripts in `tools/` point to `16_and_8_bits/`. The single-system boards have their own scripts in `tools/boards/<board>/` (full recipe in `boards/nes/README.md` and in D96).

All new boards (`megadrive`, `snes`, `nes`, `famicom`, `famicom_nes`, `gb_gba`, `n64`) and the versions with the voltage selector were routed by the autorouter (on those the whole routing was redone) and **have not been reviewed by hand in KiCad**; none has been ordered, assembled or tested with a cartridge.

**K-5 fixed on every board (D238, D307):** on several versions R1 (LED) and, on some, a +5V leg (R2 or C4) used to sit above the Mega's USB-B connector, whose shell is GND. If your board was made from gerbers older than the fix (the `16_bits` v1.0 that was ordered, or one of the 14 versions in D307 with a silkscreen date before 2026-12-18), insulate the USB-B shell with tape before assembling. `tools/check_all_boards.py` fails if the flaw comes back (`tools/check_usb_mega.py`).
