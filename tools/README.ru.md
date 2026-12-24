# tools/

*Языки: [Português (pt-BR)](README.md) · [English](README.en.md) · **Русский** · [中文](README.zh.md). Эталонная версия — португальская.*

Вспомогательные скрипты для железа. Все запускаются из корня репозитория. Общие (`gen_pinmap.py`, `build_lib.py`, `plan_layout.py`...) указывают на плату `boards/16_and_8_bits/`; `check_netlist.py` и `export_fab.sh` принимают плату аргументом, а у каждой платы своя папка скриптов в `tools/boards/<плата>/`. `tools/historico/` хранит записи о скриптах, которые уже сделали своё дело (`pcb_v12/`, `revisao/`).

`render_board.sh <плата> <версии...>` пересоздаёт `render-cima.png` и `render-baixo.png` в каждой `boards/<плата>/hardware-<версия>/`; `gen_readme_versoes.py` пересоздаёт `README.md` каждой версии (D129).

| Скрипт | Для чего | Что нужно |
|---|---|---|
| `check_netlist.py` | Сверяет netlist схемы с `boards/<плата>/docs/pinmap.md` (`--board <плата>`: `16_bits`, `megadrive`, `snes`, `nes`, `famicom`, `famicom_nes`, `gb_gba`; для `16_bits` v1.2 учитываются C5, C6, контрольные точки и D50) (цепи, VCC на 5V, GND). **Запускайте в конце этапов 3 и 5.** При расхождении выходит с кодом 1. | `kicad-cli` 10 в PATH, Python 3.11 |
| `check_all_boards.py` | Проверяет **все платы и версии** сразу (K-1, D161): ERC и DRC с проверкой соответствия через `kicad-cli` (ошибка при неразведённых соединениях, замыканиях, зазорах, висячих переходных отверстиях, отсутствующих деталях), обязательную шелкографию (CC BY 4.0, версия, сторона этикетки, «UM CARTUCHO POR VEZ» — один картридж за раз), а для текущей версии каждой платы — netlist (`check_netlist.py`), README, рендеры, гербер-файлы, BOM и SHA-256 архива против `PEDIDO.md`. `--board <плата>`, `--no-drc` (быстро), `--json`, `-j N`. Около 90 с на 22 версии. | `kicad-cli` 10, Python 3.11 |
| `check_usb_mega.py` | Проверяет, нет ли деталей над разъёмом USB-B на Mega (K-5, D238, D307): ошибка на любой плате. Вызывается из `check_all_boards.py`. | Python 3.11 |
| `check_carcacas.py` | Проверяет, нет ли высоких деталей под корпусом картриджа SNES, NES или Famicom (K-9, D330); с `--vagas REF` выводит свободные места для детали. Вызывается из `check_all_boards.py`. | Python 3.11 |
| `gui_smoke.sh` | Открывает GUI на виртуальном дисплее (Xvfb `:97`), проверяет, что окно появляется и не пустое при обычной и узкой ширине, и сохраняет снимки (H-0b, D161). Без платы и без экрана. | Xvfb, xdotool, ImageMagick, Java |
| `flash_budget.py` | Бюджет flash и RAM прошивки (D162). `check`: собирает `SerialASCII` и `SerialASCII_Volt` и падает выше 95 % flash или 80 % RAM. `measure`: суммирует размеры символов `firmware.elf` по пространствам имён (ядра OSCR, инфраструктура, слой дампера); таблица в `docs/referencia/fork-oscr.md`, раздел 6. | `pio` (PlatformIO), `avr-nm` из `firmware/oscr/toolchain` |
| `gen_perfis.py` | Генерирует профили плат (`boards/perfis.json`, копия в `host/oscr_host/perfis.json` и `perfis.tsv` для Kotlin) из `pinmap.md` (слоты) и шелкографии «TRAVA 3,3 V» (селектор напряжения) каждой версии. `--check` падает, если что-то устарело (его запускает тест pytest). | Python 3.11 |
| `build_images.py` | Собирает прошивку и создаёт `firmware/images/` (`.hex`, `manifest.json` и `manifest.tsv` с версией, системами и SHA-256), откуда CLI и GUI прошивают Arduino (D162). В git не попадает. | `pio` |
| `gen_pinmap.py` | Генерирует `boards/16_and_8_bits/docs/pinmap.md` из клона OSCR в `vendor/oscr/` (не в git; как воссоздать — в README в корне). | `vendor/oscr/`, Python 3.11 |
| `build_lib.py` | Генерирует символы и посадочные места в `boards/_lib/` (слоты OSCR, Mega R3, Si5351). | Python 3.11 |
| `gen_connections.py`, `sync_net_names.py` | Генерируют и синхронизируют соединения и имена цепей схемы. | Python 3.11 |
| `plan_layout.py` | Рассчитывает положение слотов и деталей (D23). | Python 3.11 |
| `historico/pcb_v12/` | Запись скриптов, переделавших `16_bits` в v1.2 (D87): карта зазоров на сетке, трассировщик A*, C5, C6, `/CART` и контрольные точки. Справка, а не готовый инструмент (`pcb_v12/README.md`). | Python из venv KiCad MCP (`pcbnew`, `numpy`, `scipy`) |
| `boards/megadrive/`, `boards/snes/`, `boards/nes/`, `boards/famicom/`, `boards/famicom_nes/`, `boards/gb_gba/`, `boards/n64/`, `boards/16_bits/`, `historico/revisao/` | Скрипты плат на одну систему (D92–D95, D98, D100, D101) и ревизии (D96, D97, D99, D104): `place.py` каждой платы; общие в `megadrive/` (`strip_sch.py`, `fix_nets.py`, `add_zones.py`, `stitch.py`, `frag_vias.py`, `tp_header.py`); `nes/sync_unconnected.py` и `retext.py`; `revisao/` (`widen_power.py`, `solid_pad.py`, `move_tps.py`, `silk_aviso_usb.py` из D104, `v12_c4.py` и `v12_silk.py` из D107, `schlib.py` и `v12b_*.py` из D108); `gb_gba/route_net.py`. См. README каждой платы в `boards/`. | Python из venv KiCad MCP |
| `troca/` | F1, J1, селектор напряжения и последовательные резисторы (D138) и удаление блока смены картриджа (D139): `v138.py`, `sch_block.py`, `pcb_block.py`, `route.py`, `finish.py`, `sem_bloco.py`, `verifica.sh`, `boards.json`. См. `docs/referencia/seletor-tensao.md`. `render_board.sh <плата>` пересоздаёт `render.png`. | Python из venv KiCad MCP, `kicad-cli` 10, Java и Freerouting |
| `importar_base_oscr.py` | Копирует в `database/oscr/` базы игр старого OSCR (`vendor/oscr/legacy/sd`) для систем, которые читает проект, с `ORIGEM.txt` и `INDEX.txt` (D88). Запустите снова после обновления клона. | Python 3.11, клон `vendor/oscr/` |
| `export_fab.sh` | `tools/export_fab.sh <плата> <версия>`: гербер-файлы, сверловка, `bom.csv` и два архива в `boards/<плата>/fab/` (`HWDIR`/`GDIR` экспортируют ревизию, хранящуюся рядом, D97). | `kicad-cli` 10, `zip` |
| `gen_decisoes_index.py` | Пересоздаёт индекс `docs/decisoes.md`. | Python 3 |
| `gen_cli_messages.py` | Генерирует `cli-messages.tsv` (каталог CLI на Kotlin) из `host/oscr_host/cli/messages.py`; `--check` проверяет актуальность (D133). | Python 3 |
| `pic/` | Прошивка PIC12F629 (PICkit 2 и Arduino Uno с ardpicprog, D90, D91). `pic/shield_uno/`: шилд для Uno в KiCad, с инструкциями для макетной платы и платы с отверстиями (D102). | см. `pic/README.md` и `pic/shield_uno/README.md` |
| `fill_zones.py` | Заливает медные зоны через `pcbnew`. | Python из venv KiCad MCP (`~/development/llms/KiCAD-MCP-Server`), KiCad 10 |

Внимание: KiCad MCP записывает файлы неатомарно (однажды тайм-аут обнулил `.kicad_sch`). Перед пакетным запуском скопируйте `boards/16_and_8_bits/hardware-v1.1/*.kicad_*`.

Гербер-файлы: `kicad-cli pcb export gerbers --no-x2 --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"` (`--no-x2` воспроизводит файлы из `boards/16_and_8_bits/fab/gerbers-v1.1`) и `kicad-cli pcb export drill`; затем обновите архив.
