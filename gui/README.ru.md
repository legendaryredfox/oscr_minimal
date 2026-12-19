# gui/ — графический интерфейс (Kotlin Multiplatform)

*Языки: [Português (pt-BR)](README.md) · [English](README.en.md) · **Русский** · [中文](README.zh.md). Эталонная версия — португальская.*

Linux, macOS и Windows. Языки: **португальский (pt-BR), английский, русский и китайский** (`shared/.../I18n.kt`; английский — резервный; чтобы добавить язык, добавьте его в `Lang` и таблицу).

| Модуль | Содержимое |
|---|---|
| `shared/` | Протокол v1 (`docs/referencia/protocolo.md`): кадры, CRC32, `OscrClient` (info, detect, dump, save-read, save-write), тексты интерфейса. Общий код с тестами (`gradle :shared:jvmTest`). |
| `cliApp/` | CLI `dumper` (JVM, без окна) для ИИ-агентов и скриптов. Ядро в `shared/src/jvmMain/kotlin/oscr/cli/`; тот же контракт, что у CLI на Python (`docs/referencia/cli.md`). |
| `desktopApp/` | Приложение Compose Multiplatform Desktop + последовательный порт через jSerialComm. |

```
./gradlew :shared:jvmTest        # тесты (протокол, клиент с имитацией устройства, языки)
./gradlew :desktopApp:test       # тесты окна без экрана (диалоги прошивки)
./gradlew :desktopApp:run        # открывает окно
./gradlew :cliApp:installDist    # CLI в cliApp/build/install/dumper/bin/dumper (--help; --simulate работает без платы)
./gradlew :desktopApp:packageDistributionForCurrentOS   # .deb / .dmg / .msi для текущей ОС
```

**Плата и прошивка (D162):** поле **Подключённая плата** (карточка «Подключение») заставляет программу при подключении проверить прошивку Arduino, записать профиль платы (`BOARD`) и, если поддержки не хватает, прошить прошивку из `firmware/images/` (генерируется `tools/build_images.py`) после диалога подтверждения. Логика в `shared/.../Boards.kt` (зеркало `host/oscr_host/boards.py`) и `desktopApp/.../Main.kt` (`applyBoard`, `actBoardConfirmed`). Диалог и всё, что идёт после него, покрыты автотестом с имитацией порта и avrdude (`FirmwareDialogTest`, D310); CLI на Kotlin покрывает тот же план (`BoardCliTest`). `tools/gui_smoke.sh` открывает окно и проверяет, что оно не пустое.

## Как запускать программы

Все команды ниже выполняются из папки `gui/` (CLI на Python — из папки `host/`). Чтобы попробовать без платы, используйте `--simulate` в CLI.

### 1. Прежде всего

- **Java (JDK) 17 или новее.** `./gradlew` скачивает остальное (Gradle, Kotlin, Compose). Первый запуск скачивает зависимости и идёт долго; потом используйте `--offline`, если не нужна сеть.
- **Linux:** пользователь должен быть в группе `dialout`, чтобы открыть последовательный порт: `sudo usermod -aG dialout $USER`, затем выйдите из сеанса и войдите снова. **Windows и старые macOS:** для CH340 клонов Mega нужен драйвер. Ни одна из этих систем с платой не проверялась.
- **Железо:** Arduino Mega 2560 с прошивкой форка (пункт 4). Порт — USB платы Mega; скорость протокола 1 000 000 бод (CLI и GUI настраивают это сами).
- Открытие порта **перезагружает Mega**; программа ждёт около 2,5 с, прежде чем начать обмен. Это не дефект.

### 2. Окно (GUI)

```
./gradlew :desktopApp:run
```

1. Карточка **Подключение**: выберите последовательный порт и нажмите «подключить». У списка есть кнопка обновления портов.
2. Поле **Подключённая плата**: выберите собранную плату. Программа проверит прошивку, запишет профиль платы и, если поддержки не хватает, предложит прошить прошивку (сначала спросит подтверждение).
3. Выберите **систему** в списке (сначала системы с прямым слотом; в разделе «Нужен адаптер между картриджем и слотом платы» — требующие адаптер между картриджем и слотом платы; в конце — ещё не поддерживаемые), нажмите **Определить**, затем прочитайте ROM или сохранение. Для систем, у которых картридж не сообщает размер, нужно заполнить поле размера (КБ); подсказка по системе показывается над полем.
4. Файл получает правильное расширение, а программа показывает **CRC32** для сверки с No-Intro. Язык (pt-BR, en, ru, zh) и размер шрифта — в Настройках.

Чтобы увидеть окно без экрана (автотест): `tools/gui_smoke.sh` в корне репозитория; нужны Xvfb, xdotool и ImageMagick.

### 3. CLI на Kotlin (`dumper`, без окна)

```
./gradlew :cliApp:installDist
alias dumper=$PWD/cliApp/build/install/dumper/bin/dumper      # или вызывайте полный путь

dumper --help
dumper --simulate systems                  # список систем, без платы
dumper --simulate dump -s mock -o test     # фиктивный дамп, проверяет весь путь
dumper ports                               # последовательные порты
dumper info                                # прошивка, версия протокола, поддерживаемые системы
dumper detect -s snes                      # читает только заголовок картриджа
dumper dump -s snes -o game                # ROM -> game.sfc, показывает CRC32
dumper save-read -s snes -o game           # сохранение
dumper --board 16_bits dump -s md -o game  # сначала проверяет и готовит прошивку платы
```

Для систем, у которых картридж не сообщает размер, нужен `--prg КБ` (например, `dumper dump -s supervision --prg 64 -o game`). `dumper systems` показывает параметры каждой. С `--json` вывод становится одной строкой JSON, а коды выхода имеют фиксированный смысл: `docs/referencia/cli.md`. Без `--port` (`-p`) CLI берёт первый найденный порт `ttyUSB`, `ttyACM` или `COM`.

### 4. Прошивка Arduino

Нужен `avrdude` в PATH (или `AVRDUDE=/путь/avrdude`) и `.hex`: готовые образы лежат в `firmware/images/` (генерируются `python3 tools/build_images.py`), а форк собирается командой `cd firmware/oscr && ~/.platformio/penv/bin/pio run -e SerialASCII`.

```
dumper --port /dev/ttyUSB0 firmware-flash --hex ../firmware/images/oscr-0.2.0-completa.hex
```

В окне то же делает карточка **Прошивка Arduino**. Указывайте порт полным путём (`/dev/ttyUSB0`): `avrdude` не открывает имя без `/dev/`. Если прошивка зависла, она прерывается через 300 с.

### 5. CLI на Python (`host/`)

```
cd ../host && python3 -m pip install pyserial
python3 dumper.py --simulate detect
python3 dumper.py dump -s snes -o game
```

Тот же контракт, что у CLI на Kotlin. Тесты: `cd host && python3 -m pytest -q`.

### 6. Тесты и сборка

```
./gradlew --offline :shared:jvmTest :desktopApp:test :cliApp:compileKotlin
```

### 7. Если что-то пошло не так

| Симптом | Что делать |
|---|---|
| Порт не виден или «permission denied» | Группа `dialout` (Linux) и драйвер CH340 (Windows/macOS). `dumper ports` показывает, что видит система. |
| «Устройство не отвечает» сразу после подключения | Дождитесь перезагрузки Mega (2,5 с) и проверьте, что прошивка — из форка; переподключитесь. |
| «Нет картриджа» | Картридж плохо вставлен, не тот слот или не та система в списке. Только один картридж за раз. |
| CRC32 не совпадает с No-Intro | Прочитайте ещё раз и сравните два чтения; почистите контакты картриджа. |
| Система просит размер | Укажите `--prg` (CLI) или поле размера (GUI): картридж его не сообщает. |

Порядок проверки на стенде: `docs/referencia/teste-de-bancada.md`. Полное руководство: `docs/referencia/uso.md`.

Состояние: модуль `shared` и `desktopApp` **собираются**, тесты проходят; окно открывается на виртуальном дисплее (`tools/gui_smoke.sh`). В Linux GUI прошила прошивку в Mega без шилда (D196–D199); чтение и запись картриджей на `16_bits` v1.0 (D244–D247) делались через CLI. Диалог смены прошивки покрыт автотестом с имитацией порта и avrdude (D310). Нужно ещё проверить `jSerialComm` на 1 000 000 бод в macOS и Windows (CH340 и ATmega16U2). В Linux пользователь должен быть в группе `dialout`; в Windows/старых macOS для CH340 нужен драйвер.
