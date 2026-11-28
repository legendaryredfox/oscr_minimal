# firmware/

*Языки: [Português (pt-BR)](README.md) · [English](README.en.md) · **Русский** · [中文](README.zh.md). Эталонная версия — португальская.*

| Папка | Что это |
|---|---|
| `oscr/` | **Текущая прошивка**: форк новой прошивки OSCR (`vendor/oscr/firmware`) без SD, с циклом последовательного протокола в `src/dumper/`. Что изменено относительно upstream, как ведёт себя последовательный поток и бюджет flash: `docs/referencia/fork-oscr.md`. |
| `oscr/pc-tests/` | Тесты на ПК для протокола (кадры, CRC32, сессия, режимы MOCK и потока), чистых правил каждой системы (`include/dumper/*Core.h`) и `sim_stdio`, который использует перекрёстный тест `host/`. |
| `cic_rp2040/` | CIC для SNES на RP2040-Zero вместо PIC12F629. **Приостановлено** (D254), открыто как *help wanted* в issue #27; на RP2040 не запускалось (`docs/planos/placa-v1.3-rp2040.md`). |
| `arquivo/` | **В архиве (D76)**: прежняя собственная прошивка. См. `arquivo/README.md`. |

## Сборка и прошивка текущей версии

```
cd firmware/oscr
~/.platformio/penv/bin/pio run -e SerialASCII               # сборка для Mega 2560
~/.platformio/penv/bin/pio run -e SerialASCII -t upload     # прошивка (или: dumper firmware-flash, или карточка GUI)
python3 ../../tools/flash_budget.py check                   # flash и RAM в пределах (95 % и 80 %)
```

Использование на 2026-11-28: около 206 КБ flash (81 %) и 5,6 КБ RAM (69 %). Запускалась на железе: на Mega без шилда и на `16_bits` v1.0 (SNES и Mega Drive, D244–D247).

Скорость протокола: 1 000 000 бод (`monitor_speed` в `user.ini`). Прошивка OSCR работает только на AVR; на ПК можно проверить протокол и чистые правила:

```
make -C firmware/oscr/pc-tests test
(cd host && python3 -m pytest -q)          # включает перекрёстный тест Python x протокол на C++ (sim_stdio)
```
