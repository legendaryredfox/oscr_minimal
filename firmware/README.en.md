# firmware/

*Languages: [Português (pt-BR)](README.md) · **English** · [Русский](README.ru.md) · [中文](README.zh.md). The Portuguese version is the reference.*

| Folder | What it is |
|---|---|
| `oscr/` | **Current firmware**: fork of the new OSCR firmware (`vendor/oscr/firmware`), without SD, with the serial protocol loop in `src/dumper/`. What changes from upstream, how the serial stream behaves and the flash budget: `docs/referencia/fork-oscr.md`. |
| `oscr/pc-tests/` | PC tests of the protocol (framing, CRC32, session, MOCK mode and stream mode), of each system's pure rules (`include/dumper/*Core.h`) and the `sim_stdio` used by the `host/` cross test. |
| `cic_rp2040/` | SNES CIC on an RP2040-Zero, instead of the PIC12F629. **Paused** (D254), open as *help wanted* in issue #27; it has never run on an RP2040 (`docs/planos/placa-v1.3-rp2040.md`). |
| `arquivo/` | **Archived (D76)**: the previous in-house firmware. See `arquivo/README.md`. |

## Building and flashing the current firmware

```
cd firmware/oscr
~/.platformio/penv/bin/pio run -e SerialASCII               # build for the Mega 2560
~/.platformio/penv/bin/pio run -e SerialASCII -t upload     # flash (or: dumper firmware-flash, or the GUI card)
python3 ../../tools/flash_budget.py check                   # flash and RAM within limits (95 % and 80 %)
```

Usage on 2026-11-28: about 206 KB of flash (81 %) and 5.6 KB of RAM (69 %). It has run on hardware on a Mega without shield and on the `16_bits` v1.0 (SNES and Mega Drive, D244 to D247).

Protocol baud rate: 1,000,000 (`monitor_speed` in `user.ini`). The OSCR firmware only runs on the AVR; on the PC you can test the protocol and the pure rules:

```
make -C firmware/oscr/pc-tests test
(cd host && python3 -m pytest -q)          # includes the Python x C++ protocol cross test (sim_stdio)
```
