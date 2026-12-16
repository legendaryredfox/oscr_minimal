# oscr_minimal — дампер картриджей SNES / NES / Famicom / Mega Drive / GBA

*Языки: [Português (pt-BR)](README.md) · [English](README.en.md) · **Русский** · [中文](README.zh.md). Эталонная версия — португальская; большинство документов в `docs/` есть только на португальском.*

Шилд для **Arduino Mega 2560 (R3)**, который считывает ROM и сохранения с игровых картриджей по USB прямо на ПК.
Без LCD и без SD-карты. Только один картридж за раз.

> **Состояние (2026-11-28):** 12 плат с проектами KiCad и гербер-файлами, прошивка (форк OSCR с последовательным протоколом), CLI на Python, CLI и GUI на Kotlin (pt-BR, en, ru, zh). **Одна плата собрана и проверена на настоящих картриджах:** `16_bits` v1.0 прочитала SNES с CRC32, совпадающим с No-Intro, а также прочитала и записала перезаписываемые картриджи Mega Drive (D233–D247). Остальные 11 плат не заказывались и не собирались. См. «Что проверено и чего не хватает».

## Авторство

Основано на **Open Source Cartridge Reader (OSCR)** от sanni и сообщества.

- Исходное железо: <https://github.com/sanni/cartreader> (лицензия **CC BY 4.0**).
  Текущий upstream: <https://github.com/oscartreader>.
- Исходная прошивка: GPL v3. Прошивка этого проекта остаётся под GPL v3.
- Слоты (символы и посадочные места) скопированы из OSCR с изменениями, описанными в `boards/_lib/README.md`.

Адаптация: <https://github.com/legendaryredfox/oscr_minimal>

Благодарности всем проектам, на которых основан этот (OSCR, авторы модулей и адаптеров, sd2snes, ardpicprog, библиотеки): [`CREDITOS.md`](CREDITOS.md) (на португальском).

## Отличия от оригинального OSCR

Это не новая реализация: прошивка взята из OSCR, а платы сохраняют его распиновку. Меняется **место интерфейса** (на компьютере, а не на устройстве) и **размер железа**.

| | Оригинальный OSCR | Этот проект |
|---|---|---|
| **Использование** | Автономное устройство: LCD, поворотная кнопка и SD-карта; ПК не обязателен | Только с компьютером: управление и файлы по USB. **Нет LCD, кнопок, SD-карты и RTC** |
| **Куда идут ROM и сохранения** | В файлы на SD-карте | Прямо на ПК по двоичному последовательному протоколу (кадры с CRC32, ACK на каждый блок, 1 000 000 бод с откатом на 500 000 и 115 200); прошивка никогда не хранит файлы |
| **Плата** | HW5: SMD-плата со встроенным модулем Mega Pro и всеми слотами | Шилд **100 % THT** на обычной **Arduino Mega 2560 R3**, паяется вручную; несколько вариантов по набору систем (`boards/README.ru.md`), от минимального с двумя слотами до полного |
| **Распиновка** | HW5 | **Идентичная**: каждый сигнал каждого слота идёт на тот же вывод Mega, поэтому ядра чтения OSCR работают без изменений (`boards/<плата>/docs/pinmap.md` хранит таблицу, сверенную с OSCR) |
| **Напряжение слотов** | Переключатель 3,3 В / 5 В и VSELECT | Фиксированные 5 В на слотах SNES, NES, Famicom, Mega Drive и Master System; 3,3 В на слотах GBA и N64 (собственный стабилизатор). В некоторых новых версиях плат есть необязательный селектор 3,3 В / 5 В с блокировкой перемычкой. 5 В программно **не** отключается |
| **Тактирование и CIC** | Si5351 и CIC в зависимости от версии платы | Модуль Si5351 на гнёздах; CIC для SNES на PIC12F629 в панельке на самой плате (вариант с RP2040 приостановлен и открыт как *help wanted*, issue #27) |
| **Меню и кнопки** | Меню на LCD | Цикл команд протокола (`firmware/oscr/src/dumper/`) вызывает функции ядер напрямую, **без меню**; фатальные ошибки и ожидание кнопки возвращают в цикл вместо зависания |
| **Определение игры** | База CRDB на SD | На ПК: базы No-Intro и NES 2.0 (CRC32, SHA-1), поиск и имя файла по игре (`--db`, `--game`) |
| **Безопасность записи** | Через меню | ПК делает резервную копию сохранения перед записью, перечитывает и сравнивает после, просит подтверждение и отклоняет размеры, не помещающиеся в микросхему |
| **Интерфейс** | Экран и кнопки | CLI на Python, CLI на Kotlin (тот же контракт, вывод JSON для скриптов и агентов) и GUI на Kotlin для Linux, macOS и Windows (pt-BR, en, ru, zh) |
| **Прошивка Arduino** | Инструменты upstream | `dumper firmware-flash` или карточка в GUI; при выбранной плате программа проверяет прошивку, записывает профиль платы в EEPROM и, если поддержки не хватает, прошивает нужный образ после подтверждения |

### Прошивка: что от OSCR, а что своё

- **Основа:** новая прошивка OSCR (`vendor/oscr/firmware`), скопированная в `firmware/oscr/`. Ядра выбираются в `user.ini`: SNES (с Sufami Turbo, GPC, Satellaview и SF Memory), NES/Famicom, Mega Drive, Master System, N64, GB/GBC/GBA, программатор flash и самотест, плюс ещё 34 системы через адаптер в слоте SNES (F-20: Atari 2600/5200/7800/8 бит/Lynx/Jaguar, ColecoVision, Neo Geo Pocket, Vectrex, Arcadia 2001, RCA Studio II, Tomy Pyuuta, Supervision, PV-1000, Bally Astrocade, Channel F, Odyssey 2, Pokémon Mini, V.Smile, MSX, TRS-80 Color Computer, Commodore VIC-20, Commodore 64, Bandai Little Jammer, Virtual Boy, Intellivision, PC Engine / TurboGrafx-16, WonderSwan, Pocket Challenge W, Little Jammer Pro, TI-99/4A, Casio Loopy, Super A'can и Leapster; адаптеры ещё не спроектированы, `docs/planos/adaptadores.md`) и, как отдельные системы семейства GB, GB Smart Card 32M и GB Memory Module (D249, D250). Capcom CPS3 (BIOS картриджа и SIMM: чтение, стирание и запись) подключается через адаптер в **слот Mega Drive** (D280). С ним включены все системы upstream.
- **Правило проекта:** вызывать функцию OSCR напрямую и писать свой код только на стыках. Где мы расходимся, причина записана в `docs/decisoes.md`.
- **Только свой код** (`firmware/oscr/src/dumper/`): протокол и сессия; `StreamFile` — виртуальный файл, который вместо SD отправляет байты по последовательному порту; цикл команд; профиль платы (`BOARD`, в EEPROM); команда напряжения (`VOLT`); калибровка Si5351 (`CLOCK`, хранится в EEPROM вместо файла `snes_clk.txt` на SD); и `SELFTEST`.
- **Правки upstream:** немногочисленные, помечены `OSCR_DUMPER` или «fork»: тип файла и `sd` в `Storage`, заглушённый текстовый UI (`ClockedSerial.mute`), обработка ошибок и `waitButton` в `ascii.cpp` и `main.cpp` (свой цикл вместо меню).
- **Скорость:** 1 000 000 бод против 250 000 в upstream, задаётся `monitor_speed` платы `mega-embed` в `user.ini`.
- **Известные ограничения последовательного потока:** только последовательное чтение (без `seek`), а то, что ядро перечитывает для проверки записанного сохранения, возвращает 0 байт; поэтому проверку выполняет ПК, перечитывая данные после записи.
- Полная карта и состояние: `docs/referencia/fork-oscr.md`. Каждая функция OSCR и где она находится здесь: `docs/referencia/funcoes-oscr.md`.

### Что это **не** заменяет

- У оригинального OSCR годы использования на настоящих картриджах. **У этого форка мало проверок на железе:** одна плата (`16_bits` v1.0), несколько картриджей SNES и Mega Drive, только Linux. Каждый этап на железе находил и исправлял проблемы — от неверной скорости и зависающей прошивки (D196–D199) до приёма по последовательному порту при записи flash (D245) и ложного срабатывания `detect` с пустым слотом (D246). Ядра OSCR — прежние, но всё вокруг них (протокол, платы, порядок вызовов) новое, а остальные системы на железе ещё не запускались.
- Если нужен автономный считыватель без компьютера, используйте оригинальный OSCR.
- Функции OSCR, которых здесь пока нет: `docs/referencia/funcoes-oscr.md`.

## Содержимое

| Папка | Что внутри |
|---|---|
| `CLAUDE.md` | Проектные решения и этапы (также служит инструкцией для ассистентов программирования) |
| `boards/` | **Варианты железа**, по папке на каждый (индекс и состояние в `boards/README.ru.md`). С проектом KiCad и гербер-файлами: `16_and_8_bits/` (5 слотов), `16_bits/` (SNES и Mega Drive) и платы на одну-две системы: `megadrive/`, `snes/`, `nes/`, `famicom/`, `famicom_nes/`, `megadrive_sms/` (Mega Drive и Master System), `8_bits/` (NES, Famicom и Master System), `gb_gba/`, `n64/`, `completa/` (семь слотов) |
| `boards/<плата>/docs/pinmap.md` | **Источник истины** для каждой платы: вывод слота → вывод Mega (для `16_and_8_bits` генерируется `tools/gen_pinmap.py`; остальные — его подмножества) |
| `docs/decisoes.md` | Журнал решений, отступлений и открытых вопросов |
| `boards/<плата>/hardware-<версия>/` (папка на версию), `fab/`, `docs/` | Проект KiCad 10 (`dumper.kicad_pro/_sch/_pcb`), гербер-файлы и zip для JLCPCB (`fab/PEDIDO.md` объясняет, как заказать) и `bom.md`/`montagem.md` каждой платы |
| `boards/_lib/` | Общие символы и посадочные места KiCad для всех вариантов |
| `docs/referencia/uso.md` | **Руководство пользователя**: сценарии использования, сценарии по системам и устранение неполадок |
| `docs/referencia/protocolo.md`, `docs/referencia/cli.md`, `docs/referencia/fork-oscr.md`, `docs/referencia/funcoes-oscr.md`, `docs/referencia/limites.md` | Последовательный протокол, руководство по CLI, что форк меняет в OSCR, перечень функций OSCR и известные ограничения |
| `docs/planos/` | Что ещё не сделано: `pendencias.md` (идентификаторы и что осталось), `adaptadores.md` (адаптеры F-20), `melhorias-megadrive.md`, `placa-v1.3-rp2040.md` |
| `docs/planos/placa-v1.3-rp2040.md`, `firmware/cic_rp2040/` | CIC для SNES на RP2040-Zero вместо PIC (приостановлено, *help wanted* в issue #27; платы используют PIC12F629) |
| `firmware/`, `host/`, `gui/` | Общие для всех вариантов |
| `database/oscr/` | База игр (24 007 записей, CRC32) из старого OSCR, GPL v3, плюс `json/` (базы из `oscr-databases`, 4,9 тыс. новых CRC32; исходный репозиторий не указывает лицензию, D127); загружается хостом и GUI автоматически (D88, D127) |
| `tools/` | Скрипты для железа: `check_netlist.py` (`--board <плата>`), `export_fab.sh`, `gen_pinmap.py`, `build_lib.py`, `fill_zones.py` и скрипты отдельных плат (`megadrive/`, `snes/`, `nes/`, `famicom/`, `famicom_nes/`, `gb_gba/`, `revisao/`); см. `tools/README.ru.md` |

## Адаптеры и справочные репозитории

Код чтения картриджей взят из OSCR; от системы к системе меняется адаптер. Использованные источники и адаптеры, которые распознаёт прошивка (D136, D137):

| Источник | Для чего |
|---|---|
| <https://github.com/sanni/cartreader> (папка `hardware/`: `mastersystem_adapter`, `six_slot_adapter`, `*_adapter`) | KiCad адаптеров OSCR; отсюда слот Master System платы `megadrive_sms` и посадочные места слотов (CC BY 4.0). В архиве с 2026-06 |
| <https://github.com/oscartreader/oscr-firmware> | текущая прошивка OSCR (GPL v3), основа форка в `firmware/oscr/` |
| <https://github.com/oscartreader/oscr-databases> | базы игр и таблица микросхем flash (`database/oscr/`, D127 и D135; лицензия не указана) |
| <https://github.com/oscartreader/oscr-hardware> | репозиторий железа нового upstream (пуст на 2026-11-08) |
| <https://github.com/sanni/cartreader/discussions/874> | обсуждение адаптера Game Gear (слот с разъёмом RetroSix) |
| <https://www.raphnet.net/electronique/sms_cartridge_programmer/index_en.php> | адаптер **Raphnet** для Master System / SG-1000 (режимы `SMSRaphnet` и `SG1000Raphnet` в `SMS.cpp`) |
| <https://forum.retrode.com> | адаптеры **Retrode** (`SMSRetrode`, `GGRetrode` в `SMS.cpp`) |
| <https://www.retrosix.wiki> | распиновка картриджей Game Gear и других консолей Sega |
| <https://www.smspower.org/maxim/Documents/Pinouts> | распиновка разъёма картриджа Master System, Mark III и SG-1000 |

**Game Gear и SG-1000** не имеют собственного слота на платах проекта: они используют адаптер в слоте Mega Drive (Retron 3in1, Retrode, Raphnet). Найденные адаптеры — коммерческие; **открытых файлов (KiCad) для них я не нашёл**. Если появится адаптер с открытым исходным кодом, добавьте сюда ссылку.

**Напряжение адаптеров (D138).** Слоты рассчитаны на 5 В; обычным флеш-картриджам Mega Drive и Master System это нужно (3,3 В они получают внутри). Версии плат Mega Drive, SMS, NES и Famicom с селектором (v1.1 или v1.2, в зависимости от платы) имеют **селектор 3,3 В / 5 В** (по умолчанию 5 В, `--voltage 3v3` для 3,3 В, предупреждение при переходе с 3,3 В на 5 В) и перемычку J1 «TRAVA 3,3 V» (блокировка 3,3 В); на всех платах есть необязательный предохранитель F1 (5×20 мм, 500 мА, в держателе с клипсами, меняется без пайки). Адаптер Game Gear или картридж на 3,3 В: проверьте напряжение адаптера перед включением. Подробности: `docs/decisoes.md` D138.

## Предупреждение

- **Используйте на свой страх и риск.** Железо и программы поставляются без гарантий (CC BY 4.0 и GPL v3). Платы и прошивка экспериментальные.
- **Один картридж за раз.** Платы подают 5 В на слоты SNES, NES, Famicom, Mega Drive и Master System; слоты GBA и N64 — 3,3 В (собственный стабилизатор), а версии с селектором напряжения могут перевести слот на 3,3 В. Отключайте USB перед сменой картриджа и **не используйте адаптер GB/GBA** на плате без слота GBA.
- **Запись ROM стирает микросхему**, а прерывание посередине оставляет её записанной наполовину. Сделайте резервную копию сохранения перед записью и начинайте с картриджей, которые не жалко (`docs/referencia/uso.md`, раздел 7).
- **Законное использование.** Инструмент предназначен для резервного копирования картриджей, которыми вы владеете. Репозиторий не распространяет ROM, BIOS и ключи; в `database/oscr/` только списки названий и CRC32 из OSCR.
- Nintendo, Super Nintendo, Famicom, Game Boy, Sega, Mega Drive и другие названия — товарные знаки их владельцев, упомянутые только для указания совместимости. Проект не связан ни с этими компаниями, ни с проектом OSCR.

## Что проверено и чего не хватает

Измеренное покрытие (Python 90 %, Kotlin 91,7 % строк, чистый C++ на ПК) и то, до чего не дотягивается ни один тест: [`docs/referencia/cobertura-testes.md`](docs/referencia/cobertura-testes.md).

**Проверено на ПК (2026-11-28):** хост на Python (`cd host && python3 -m pytest -q`, 509 тестов), прошивка (`make -C firmware/oscr/pc-tests test`, 29 бинарников протокола и чистых правил; `pio run -e SerialASCII` собирается, 81 % flash и 69 % RAM), GUI и CLI на Kotlin (`cd gui && ./gradlew :shared:jvmTest :desktopApp:compileKotlin :cliApp:compileKotlin`; окно открывается на виртуальном дисплее, `tools/gui_smoke.sh`), 12 плат в 22 версиях (`python3 tools/check_all_boards.py`: ERC, DRC без неразведённых соединений, netlist против `pinmap.md`, шелкография и SHA-256 архивов; 0 ошибок в D191) и таблицы адаптеров (`tools/check_adaptador_*.py`). CI (`.github/workflows/ci.yml`) ни разу не запускался.

**На железе, только Linux:**

- Mega без шилда (2026-11-21, D196–D199): скорость, прошивка из GUI, самотест, профиль платы.
- Собранная `16_bits` v1.0 (2026-11-27 и 28, D233–D247): посадка на Mega и посадочные места слотов проверены; самотест без замечаний; Si5351 на месте (первый модуль оказался неисправным, второй работает в тех же гнёздах).
  - **SNES:** Super Star Wars - Return of the Jedi прочитан дважды, CRC32 `4A5F30D8` совпадает с No-Intro.
  - **Mega Drive:** прочитаны Rolling Thunder 2 и Metal Gear (дамп запускается в эмуляторе); перезаписываемые картриджи типов md rewriter и KY Technology (S29GL064N) **записаны**, ROM и сохранение проверены.
  - Найден дефект проекта: детали над разъёмом USB-B на Mega (K-5, D238); исправлено на `16_bits` v1.0 и `famicom_nes`, на остальных ещё нет.
- Пять PIC12F629 запрограммированы и проверены чтением; ни один не проверен с картриджем SA-1 (D214, D220; запрос на проверку в issue #28).

**Не хватает:** проверки на железе NES, Famicom, Master System, N64, GB/GBC/GBA и систем через адаптер (issues *help wanted* #1–#26 на GitHub; порядок в разделе 7 `docs/referencia/uso.md` и в `docs/referencia/teste-de-bancada.md`); записи SRAM SNES; сборки остальных плат и сверки размеров слотов, стороны этикетки и стоек с реальными деталями; ручной проверки в KiCad разводки, сделанной автотрассировщиком; проектирования адаптеров F-20; последовательного порта на 1 000 000 бод в macOS и Windows; вычитки переводов ru и zh; dmg и msi. Заказана только исходная `16_bits` v1.0; следующей будет `famicom_nes` v1.0 (D251). Полный список и чего не хватает из OSCR: `docs/planos/pendencias.md` и `docs/referencia/funcoes-oscr.md`.

## CIC для SNES: альтернативы 8-выводной микросхеме

Платы с SNES используют **PIC12F629** (DIP-8 в панельке, прошитый `snescic-lock-resync.hex` из OSCR); он нужен только для картриджей SA-1. Его ещё нужно проверить с настоящим картриджем SA-1: если он у вас есть, помогите через issue #28 (D255). Вариант с RP2040-Zero, который выполняет ту же программу в интерпретаторе (`docs/planos/placa-v1.3-rp2040.md`, `firmware/cic_rp2040/`, D89), **приостановлен** и открыт как *help wanted* в issue #27 (D254); на железе он не запускался.

## Проверка

```
python3 tools/check_netlist.py --board <плата>        # netlist схемы против boards/<плата>/docs/pinmap.md
kicad-cli sch erc boards/<плата>/hardware-<версия>/dumper.kicad_sch                # ERC
kicad-cli pcb drc --schematic-parity boards/<плата>/hardware-<версия>/dumper.kicad_pcb   # DRC
python3 tools/check_all_boards.py                     # все платы и версии сразу
tools/export_fab.sh <плата> <версия>                  # гербер-файлы, сверловка, BOM и zip в boards/<плата>/fab/
```

## Воссоздание `vendor/` (не в git)

```
mkdir -p vendor/oscr && cd vendor/oscr
git clone --depth 1 https://github.com/sanni/cartreader legacy
git clone --depth 1 https://github.com/oscartreader/oscr-firmware firmware
```

`tools/gen_pinmap.py` читает `vendor/oscr/legacy/` (pinout.ods, схемы KiCad, прошивку).

## Участие

См. `CONTRIBUTING.md`. Больше всего помогают проверки на железе: откройте issue по шаблону «Teste em hardware» (проверка на железе) — плата, картридж, версия, логи.

## Требования

KiCad 10.0.8 (`kicad-cli`), Python 3.11+. Чтобы переделать разводку: MCP-сервер KiCad (Python с `pcbnew`) и Freerouting; см. `tools/README.ru.md` и `docs/decisoes.md` (D92–D101).

## Лицензия

Железо: **CC BY 4.0**. Программы: **GPL v3 или новее**. Те же лицензии, что у OSCR; см. `LICENSE.md`.
