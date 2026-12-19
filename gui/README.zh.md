# gui/ — 图形界面（Kotlin Multiplatform）

*语言：[Português (pt-BR)](README.md) · [English](README.en.md) · [Русский](README.ru.md) · **中文**。葡萄牙语版为基准版本。*

支持 Linux、macOS 和 Windows。界面语言：**葡萄牙语（pt-BR）、英语、俄语和中文**（`shared/.../I18n.kt`；英语为后备语言；新增语言：在 `Lang` 中添加并加一张表）。

| 模块 | 内容 |
|---|---|
| `shared/` | 协议 v1（`docs/referencia/protocolo.md`）：帧、CRC32、`OscrClient`（info、detect、dump、save-read、save-write）、界面文本。公共代码，带测试（`gradle :shared:jvmTest`）。 |
| `cliApp/` | 供 AI 代理和脚本使用的 `dumper` 命令行（JVM，无窗口）。核心在 `shared/src/jvmMain/kotlin/oscr/cli/`；与 Python 命令行约定相同（`docs/referencia/cli.md`）。 |
| `desktopApp/` | Compose Multiplatform Desktop 应用 + 通过 jSerialComm 访问串口。 |

```
./gradlew :shared:jvmTest        # 测试（协议、带模拟设备的客户端、语言）
./gradlew :desktopApp:test       # 窗口测试，无需屏幕（固件烧录对话框）
./gradlew :desktopApp:run        # 打开窗口
./gradlew :cliApp:installDist    # 命令行位于 cliApp/build/install/dumper/bin/dumper（--help；--simulate 无需板子即可使用）
./gradlew :desktopApp:packageDistributionForCurrentOS   # 为当前系统生成 .deb / .dmg / .msi
```

**板子和固件（D162）：** **已连接的电路板**字段（“连接”卡片）会让程序在连接时检查 Arduino 固件、写入板子配置（`BOARD`），如缺少支持，在确认对话框之后烧录 `firmware/images/` 中的固件（由 `tools/build_images.py` 生成）。逻辑在 `shared/.../Boards.kt`（对应 `host/oscr_host/boards.py`）和 `desktopApp/.../Main.kt`（`applyBoard`、`actBoardConfirmed`）。对话框及其后的流程有自动测试，使用模拟的串口和 avrdude（`FirmwareDialogTest`，D310）；Kotlin 命令行覆盖同样的流程（`BoardCliTest`）。`tools/gui_smoke.sh` 打开窗口并检查它不是空白的。

## 如何运行程序

以下命令都从 `gui/` 文件夹执行（Python 命令行从 `host/` 文件夹执行）。只想在没有板子的情况下试用，请在命令行中加 `--simulate`。

### 1. 准备工作

- **Java（JDK）17 或更新版本。** `./gradlew` 会下载其余部分（Gradle、Kotlin、Compose）。第一次运行要下载依赖，比较慢；之后如果不想联网可用 `--offline`。
- **Linux：** 用户必须在 `dialout` 组中才能打开串口：`sudo usermod -aG dialout $USER`，然后注销并重新登录。**Windows 和旧版 macOS：** Mega 克隆板的 CH340 需要驱动。这两个系统都还没有和板子一起测试过。
- **硬件：** 已烧录本分支固件的 Arduino Mega 2560（第 4 项）。端口就是 Mega 的 USB；协议波特率为 1,000,000（命令行和图形界面会自动处理）。
- 打开端口会**让 Mega 复位**；程序会等待约 2.5 秒再开始通信。这不是故障。

### 2. 窗口（图形界面）

```
./gradlew :desktopApp:run
```

1. **连接**卡片：选择串口并点击连接。列表旁有刷新端口的按钮。
2. **已连接的电路板**字段：选择已组装的板子。程序会检查固件、写入板子配置，如缺少支持，会提出烧录固件（先请求确认）。
3. 在列表中选择**系统**（直接插卡槽的系统在前；“卡带与板卡插槽之间需要适配器”下面是卡带和板子卡槽之间需要适配器的系统；最后是尚不支持的），点击**检测**，然后读取 ROM 或存档。卡带不报告容量的系统需要填写容量字段（KB）；该系统的帮助文字显示在字段上方。
4. 文件会使用正确的扩展名，程序会显示 **CRC32** 以便与 No-Intro 核对。语言（pt-BR、en、ru、zh）和字体大小在“设置”中。

在没有屏幕的情况下查看窗口（自动测试）：在仓库根目录运行 `tools/gui_smoke.sh`，需要 Xvfb、xdotool 和 ImageMagick。

### 3. Kotlin 命令行（`dumper`，无窗口）

```
./gradlew :cliApp:installDist
alias dumper=$PWD/cliApp/build/install/dumper/bin/dumper      # 或使用完整路径

dumper --help
dumper --simulate systems                  # 列出系统，无需板子
dumper --simulate dump -s mock -o test     # 模拟 dump，检查整个流程
dumper ports                               # 串口
dumper info                                # 固件、协议版本、支持的系统
dumper detect -s snes                      # 只读取卡带头部
dumper dump -s snes -o game                # ROM -> game.sfc，显示 CRC32
dumper save-read -s snes -o game           # 存档
dumper --board 16_bits dump -s md -o game  # 先检查并准备板子的固件
```

卡带不报告容量的系统需要 `--prg KB`（例如 `dumper dump -s supervision --prg 64 -o game`）。`dumper systems` 显示每个系统的选项。加 `--json` 时输出变为一行 JSON，退出码有固定含义：`docs/referencia/cli.md`。不指定 `--port`（`-p`）时，命令行使用找到的第一个 `ttyUSB`、`ttyACM` 或 `COM` 端口。

### 4. 给 Arduino 烧录固件

需要 PATH 中有 `avrdude`（或 `AVRDUDE=/路径/avrdude`）以及 `.hex` 文件：现成的镜像在 `firmware/images/`（由 `python3 tools/build_images.py` 生成），本分支用 `cd firmware/oscr && ~/.platformio/penv/bin/pio run -e SerialASCII` 编译。

```
dumper --port /dev/ttyUSB0 firmware-flash --hex ../firmware/images/oscr-0.2.0-completa.hex
```

在窗口中，**Arduino 固件**卡片做同样的事。端口要写完整路径（`/dev/ttyUSB0`）：`avrdude` 打不开不带 `/dev/` 的名称。如果烧录卡住，300 秒后会被中止。

### 5. Python 命令行（`host/`）

```
cd ../host && python3 -m pip install pyserial
python3 dumper.py --simulate detect
python3 dumper.py dump -s snes -o game
```

与 Kotlin 命令行约定相同。测试：`cd host && python3 -m pytest -q`。

### 6. 测试和编译

```
./gradlew --offline :shared:jvmTest :desktopApp:test :cliApp:compileKotlin
```

### 7. 出现问题时

| 现象 | 处理方法 |
|---|---|
| 端口不出现或 “permission denied” | `dialout` 组（Linux）和 CH340 驱动（Windows/macOS）。`dumper ports` 显示系统能看到的端口。 |
| 刚连接就提示“设备无响应” | 等待 Mega 复位（2.5 秒），确认固件是本分支的；重新连接。 |
| “没有卡带” | 卡带没插好、卡槽不对或列表中选错了系统。一次只插一张卡带。 |
| CRC32 与 No-Intro 不一致 | 重新读取并比较两次结果；清洁卡带触点。 |
| 系统要求填写容量 | 填写 `--prg`（命令行）或容量字段（图形界面）：卡带不报告容量。 |

台架测试步骤：`docs/referencia/teste-de-bancada.md`。完整使用指南：`docs/referencia/uso.md`。

状态：`shared` 模块和 `desktopApp` **可以编译**，测试通过；窗口可在虚拟显示器上打开（`tools/gui_smoke.sh`）。在 Linux 上，图形界面已给不带扩展板的 Mega 烧录过固件（D196 至 D199）；`16_bits` v1.0 上的卡带读写（D244 至 D247）是用命令行完成的。更换固件的对话框有自动测试，使用模拟的串口和 avrdude（D310）。还需要在 macOS 和 Windows 上检查 `jSerialComm` 在 1,000,000 波特下的表现（CH340 和 ATmega16U2）。Linux 用户必须在 `dialout` 组中；Windows/旧版 macOS 上的 CH340 需要驱动。
