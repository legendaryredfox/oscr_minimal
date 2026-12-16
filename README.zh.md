# oscr_minimal — SNES / NES / Famicom / Mega Drive / GBA 卡带读取器

*语言：[Português (pt-BR)](README.md) · [English](README.en.md) · [Русский](README.ru.md) · **中文**。葡萄牙语版为基准版本；`docs/` 下的大多数文档只有葡萄牙语。*

一块用于 **Arduino Mega 2560 (R3)** 的扩展板（shield），通过 USB 读取游戏卡带的 ROM 和存档，直接传到电脑。
没有 LCD，没有 SD 卡。一次只能插一张卡带。

> **状态（2026-11-28）：** 12 块电路板（KiCad 工程和 Gerber 文件）、固件（带串口协议的 OSCR 分支）、Python 命令行工具、Kotlin 命令行工具和图形界面（pt-BR、en、ru、zh）。**已有一块板子组装完成并用真实卡带测试过：** `16_bits` v1.0 读取了 SNES 卡带，CRC32 与 No-Intro 一致，并读写了可重写的 Mega Drive 卡带（D233 至 D247）。其余 11 块板子尚未下单或组装。见“已测试的内容和尚缺的内容”。

## 署名

基于 sanni 及社区的 **Open Source Cartridge Reader (OSCR)**。

- 原始硬件：<https://github.com/sanni/cartreader>（许可证 **CC BY 4.0**）。
  当前上游：<https://github.com/oscartreader>。
- 原始固件：GPL v3。本项目的固件仍为 GPL v3。
- 卡槽（符号和封装）复制自 OSCR，改动见 `boards/_lib/README.md`。

改编：<https://github.com/legendaryredfox/oscr_minimal>

本项目所依据的所有项目的致谢（OSCR、各模块与适配器的作者、sd2snes、ardpicprog、程序库）：[`CREDITOS.md`](CREDITOS.md)（葡萄牙语）。

## 与原版 OSCR 的区别

本项目不是重新实现：固件来自 OSCR，电路板保留了它的引脚分配。改变的是**界面所在的位置**（在电脑上，而不是设备上）以及**硬件的大小**。

| | 原版 OSCR | 本项目 |
|---|---|---|
| **使用方式** | 独立设备：LCD、旋钮和 SD 卡；电脑可选 | 只能配合电脑：控制和文件都走 USB。**没有 LCD、按键、SD 卡和 RTC** |
| **ROM 和存档存到哪里** | SD 卡上的文件 | 通过二进制串口协议直接传到电脑（CRC32 帧，每块 ACK，1,000,000 波特，可回退到 500,000 和 115,200）；固件从不保存文件 |
| **电路板** | HW5：内置 Mega Pro 模块和所有卡槽的 SMD 板 | 装在普通 **Arduino Mega 2560 R3** 上的 **100 % 直插（THT）** 扩展板，可手工焊接；按系统组合分为多个版本（`boards/README.zh.md`），从最小的双卡槽到完整版 |
| **引脚分配** | HW5 | **完全相同**：每个卡槽的每个信号都接到 Mega 的同一个引脚，因此 OSCR 的读取核心无需修改即可运行（`boards/<板子>/docs/pinmap.md` 保存与 OSCR 交叉核对过的表格） |
| **卡槽电压** | 3.3 V / 5 V 开关和 VSELECT | SNES、NES、Famicom、Mega Drive 和 Master System 卡槽固定 5 V；GBA 和 N64 卡槽 3.3 V（独立稳压器）。部分较新的板子版本有可选的 3.3 V / 5 V 选择器，带跳线锁。5 V **不能**通过软件关闭 |
| **时钟和 CIC** | 视板子版本而定的 Si5351 和 CIC | 插在排母上的 Si5351 模块；SNES CIC 使用板载插座中的 PIC12F629（RP2040 方案已暂停，作为 *help wanted* 开放在 issue #27） |
| **菜单和按键** | LCD 上的菜单 | 协议命令循环（`firmware/oscr/src/dumper/`）**不经菜单**直接调用核心函数；致命错误和等待按键会返回循环，而不是卡死 |
| **游戏识别** | SD 上的 CRDB 数据库 | 在电脑上：No-Intro 和 NES 2.0 数据库（CRC32、SHA-1），按游戏搜索和命名文件（`--db`、`--game`） |
| **写入安全** | 通过菜单 | 电脑在写入前备份存档，写入后回读比较，要求确认，并拒绝芯片装不下的大小 |
| **界面** | 屏幕和按键 | Python 命令行、Kotlin 命令行（相同约定，为脚本和代理提供 JSON 输出）和 Kotlin 图形界面，支持 Linux、macOS 和 Windows（pt-BR、en、ru、zh） |
| **烧录固件** | 上游工具 | `dumper firmware-flash` 或图形界面中的卡片；选定板子后，程序会检查固件、把板子配置写入 EEPROM，如缺少支持，确认后烧录正确的镜像 |

### 固件：哪些来自 OSCR，哪些是本项目的

- **基础：** 新版 OSCR 固件（`vendor/oscr/firmware`），复制到 `firmware/oscr/`。由 `user.ini` 选择核心：SNES（含 Sufami Turbo、GPC、Satellaview 和 SF Memory）、NES/Famicom、Mega Drive、Master System、N64、GB/GBC/GBA、闪存编程器和自检，另有 34 个通过 SNES 卡槽适配器支持的系统（F-20：Atari 2600/5200/7800/8 位/Lynx/Jaguar、ColecoVision、Neo Geo Pocket、Vectrex、Arcadia 2001、RCA Studio II、Tomy Pyuuta、Supervision、PV-1000、Bally Astrocade、Channel F、Odyssey 2、Pokémon Mini、V.Smile、MSX、TRS-80 Color Computer、Commodore VIC-20、Commodore 64、Bandai Little Jammer、Virtual Boy、Intellivision、PC Engine / TurboGrafx-16、WonderSwan、Pocket Challenge W、Little Jammer Pro、TI-99/4A、Casio Loopy、Super A'can 和 Leapster；适配器尚未设计，`docs/planos/adaptadores.md`），以及作为 GB 家族独立系统的 GB Smart Card 32M 和 GB Memory Module（D249、D250）。Capcom CPS3（卡带 BIOS 和 SIMM：读取、擦除和写入）通过 **Mega Drive 插槽**上的适配器接入（D280）。至此上游的所有系统都已启用。
- **项目规则：** 直接调用 OSCR 的函数，只在衔接处编写自己的代码。凡有偏离，原因记录在 `docs/decisoes.md`。
- **本项目独有的代码**（`firmware/oscr/src/dumper/`）：协议和会话；`StreamFile`，一个代替 SD、把字节通过串口发出的虚拟文件；命令循环；板子配置（`BOARD`，存于 EEPROM）；电压命令（`VOLT`）；Si5351 校准（`CLOCK`，存于 EEPROM，代替 SD 上的 `snes_clk.txt` 文件）；以及 `SELFTEST`。
- **对上游的补丁：** 很少，并用 `OSCR_DUMPER` 或 “fork” 标记：`Storage` 中的文件和 `sd` 类型、静音的文本界面（`ClockedSerial.mute`）、`ascii.cpp` 中的错误和 `waitButton` 处理，以及 `main.cpp`（用自己的循环代替菜单）。
- **波特率：** 1,000,000，上游为 250,000，由 `user.ini` 中 `mega-embed` 板的 `monitor_speed` 设定。
- **串口数据流的已知限制：** 只能顺序读取（没有 `seek`），核心为校验已写入存档而进行的回读返回 0 字节；因此校验由电脑负责，写入后再回读。
- 完整对照和状态：`docs/referencia/fork-oscr.md`。每个 OSCR 函数及其在本项目中的位置：`docs/referencia/funcoes-oscr.md`。

### 本项目**不能**替代的

- 原版 OSCR 有多年真实卡带的使用经验。**本分支的硬件验证很少：** 只有一块板子（`16_bits` v1.0）、少量 SNES 和 Mega Drive 卡带，并且只在 Linux 上。每一步硬件测试都发现并修复了问题，从错误的波特率和卡住的固件烧录（D196 至 D199），到闪存写入时的串口接收（D245），再到空卡槽时 `detect` 的误报（D246）。OSCR 核心还是原来的，但周围的部分（协议、电路板、调用顺序）都是新的，其他系统从未在硬件上运行过。
- 如果需要不依赖电脑的独立读卡器，请使用原版 OSCR。
- 本项目尚缺的 OSCR 功能：`docs/referencia/funcoes-oscr.md`。

## 目录内容

| 文件夹 | 内容 |
|---|---|
| `CLAUDE.md` | 设计决策和阶段（也作为编程助手的说明） |
| `boards/` | **硬件版本**，每个一个文件夹（索引和状态见 `boards/README.zh.md`）。有 KiCad 工程和 Gerber 的：`16_and_8_bits/`（5 个卡槽）、`16_bits/`（SNES 和 Mega Drive），以及单系统或双系统的：`megadrive/`、`snes/`、`nes/`、`famicom/`、`famicom_nes/`、`megadrive_sms/`（Mega Drive 和 Master System）、`8_bits/`（NES、Famicom 和 Master System）、`gb_gba/`、`n64/`、`completa/`（七个卡槽） |
| `boards/<板子>/docs/pinmap.md` | 每块板子的**唯一依据**：卡槽引脚 → Mega 引脚（`16_and_8_bits` 的由 `tools/gen_pinmap.py` 生成；其他板子的是它的子集） |
| `docs/decisoes.md` | 决策、偏离和待办事项日志 |
| `boards/<板子>/hardware-<版本>/`（每个版本一个文件夹）、`fab/`、`docs/` | KiCad 10 工程（`dumper.kicad_pro/_sch/_pcb`）、Gerber 和 JLCPCB 压缩包（`fab/PEDIDO.md` 说明如何下单），以及每块板子的 `bom.md`/`montagem.md` |
| `boards/_lib/` | 各版本共用的 KiCad 符号和封装 |
| `docs/referencia/uso.md` | **使用指南**：使用场景、各系统场景和故障排除 |
| `docs/referencia/protocolo.md`、`docs/referencia/cli.md`、`docs/referencia/fork-oscr.md`、`docs/referencia/funcoes-oscr.md`、`docs/referencia/limites.md` | 串口协议、命令行指南、本分支对 OSCR 的改动、OSCR 功能清单和已知限制 |
| `docs/planos/` | 尚未完成的内容：`pendencias.md`（编号和待办）、`adaptadores.md`（F-20 适配器）、`melhorias-megadrive.md`、`placa-v1.3-rp2040.md` |
| `docs/planos/placa-v1.3-rp2040.md`、`firmware/cic_rp2040/` | 用 RP2040-Zero 代替 PIC 的 SNES CIC（已暂停，issue #27 中 *help wanted*；电路板使用 PIC12F629） |
| `firmware/`、`host/`、`gui/` | 所有版本共用 |
| `database/oscr/` | 旧版 OSCR 的游戏数据库（24,007 条，CRC32），GPL v3，以及 `json/`（来自 `oscr-databases` 的数据库，新增 4.9 千个 CRC32；来源仓库未声明许可证，D127）；主机程序和图形界面会自动加载（D88、D127） |
| `tools/` | 硬件脚本：`check_netlist.py`（`--board <板子>`）、`export_fab.sh`、`gen_pinmap.py`、`build_lib.py`、`fill_zones.py`，以及各板子的脚本（`megadrive/`、`snes/`、`nes/`、`famicom/`、`famicom_nes/`、`gb_gba/`、`revisao/`）；见 `tools/README.zh.md` |

## 适配器和参考仓库

读取卡带的代码来自 OSCR；不同系统之间变化的是适配器。参考的资料和固件能识别的适配器（D136、D137）：

| 参考 | 用途 |
|---|---|
| <https://github.com/sanni/cartreader>（`hardware/` 文件夹：`mastersystem_adapter`、`six_slot_adapter`、`*_adapter`） | OSCR 适配器的 KiCad 文件；`megadrive_sms` 的 Master System 卡槽和各卡槽封装来自这里（CC BY 4.0）。自 2026-06 起归档 |
| <https://github.com/oscartreader/oscr-firmware> | 当前的 OSCR 固件（GPL v3），`firmware/oscr/` 分支的基础 |
| <https://github.com/oscartreader/oscr-databases> | 游戏数据库和闪存芯片表（`database/oscr/`，D127 和 D135；未声明许可证） |
| <https://github.com/oscartreader/oscr-hardware> | 新上游的硬件仓库（2026-11-08 时为空） |
| <https://github.com/sanni/cartreader/discussions/874> | Game Gear 适配器讨论（使用 RetroSix 连接器的卡槽） |
| <https://www.raphnet.net/electronique/sms_cartridge_programmer/index_en.php> | **Raphnet** Master System / SG-1000 适配器（`SMS.cpp` 的 `SMSRaphnet` 和 `SG1000Raphnet` 模式） |
| <https://forum.retrode.com> | **Retrode** 适配器（`SMS.cpp` 的 `SMSRetrode`、`GGRetrode`） |
| <https://www.retrosix.wiki> | Game Gear 和其他世嘉主机的卡带引脚 |
| <https://www.smspower.org/maxim/Documents/Pinouts> | Master System、Mark III 和 SG-1000 卡带连接器引脚 |

**Game Gear 和 SG-1000** 在本项目的板子上没有自己的卡槽：它们通过 Mega Drive 卡槽上的适配器使用（Retron 3in1、Retrode、Raphnet）。我找到的适配器都是商业产品；**没有找到它们的开源（KiCad）文件**。如果出现开源适配器，请在这里添加链接。

**适配器电压（D138）。** 卡槽为 5 V；常见的 Mega Drive 和 Master System 烧录卡需要 5 V（内部自行稳压到 3.3 V）。带选择器版本的 Mega Drive、SMS、NES 和 Famicom 板（v1.1 或 v1.2，视板子而定）有 **3.3 V / 5 V 选择器**（默认 5 V，`--voltage 3v3` 切到 3.3 V，从 3.3 V 切到 5 V 时会警告）和 J1 “TRAVA 3,3 V”（3.3 V 锁定）跳线；所有板子都有可选的 F1 保险丝（5×20 mm，500 mA，装在夹式保险丝座上，更换无需焊接）。使用 Game Gear 适配器或 3.3 V 卡带时：通电前先确认适配器的电压。详情：`docs/decisoes.md` D138。

## 警告

- **风险自负。** 硬件和软件不提供任何担保（CC BY 4.0 和 GPL v3）。电路板和固件都处于实验阶段。
- **一次一张卡带。** 板子向 SNES、NES、Famicom、Mega Drive 和 Master System 卡槽供 5 V；GBA 和 N64 卡槽为 3.3 V（独立稳压器），带电压选择器的版本可以把卡槽切到 3.3 V。更换卡带前请拔掉 USB，**不要在没有 GBA 卡槽的板子上使用 GB/GBA 适配器**。
- **写入 ROM 会擦除芯片**，中途中止会让芯片只写了一半。写入前备份存档，先用不值钱的卡带开始（`docs/referencia/uso.md` 第 7 节）。
- **合法使用。** 本工具用于备份您自己拥有的卡带。本仓库不分发 ROM、BIOS 或密钥；`database/oscr/` 只包含 OSCR 的游戏名称和 CRC32 列表。
- Nintendo、Super Nintendo、Famicom、Game Boy、Sega、Mega Drive 等名称是其所有者的商标，提及它们只是为了说明兼容性。本项目与这些公司及 OSCR 项目均无关联。

## 已测试的内容和尚缺的内容

实测覆盖率（Python 90 %，Kotlin 91.7 % 行，电脑上的纯 C++）以及任何测试都覆盖不到的部分：[`docs/referencia/cobertura-testes.md`](docs/referencia/cobertura-testes.md)。

**在电脑上测试（2026-11-28）：** Python 主机程序（`cd host && python3 -m pytest -q`，509 个测试），固件（`make -C firmware/oscr/pc-tests test`，29 个协议和纯规则测试程序；`pio run -e SerialASCII` 可编译，占用 81 % 闪存和 69 % RAM），Kotlin 图形界面和命令行（`cd gui && ./gradlew :shared:jvmTest :desktopApp:compileKotlin :cliApp:compileKotlin`；窗口可在虚拟显示器上打开，`tools/gui_smoke.sh`），12 块板子的 22 个版本（`python3 tools/check_all_boards.py`：ERC、无未连接项的 DRC、对照 `pinmap.md` 的网表、丝印和压缩包的 SHA-256；D191 中 0 错误）以及适配器表（`tools/check_adaptador_*.py`）。CI（`.github/workflows/ci.yml`）从未运行过。

**在硬件上，仅限 Linux：**

- 不带扩展板的 Mega（2026-11-21，D196 至 D199）：波特率、通过图形界面烧录固件、自检、板子配置。
- 组装好的 `16_bits` v1.0（2026-11-27 和 28，D233 至 D247）：已确认与 Mega 的配合以及卡槽封装；自检无问题；Si5351 存在（第一个模块有故障，第二个在同一排母上工作正常）。
  - **SNES：** Super Star Wars - Return of the Jedi 读取两次，CRC32 `4A5F30D8` 与 No-Intro 一致。
  - **Mega Drive：** 读取了 Rolling Thunder 2 和 Metal Gear（dump 可在模拟器中运行）；md rewriter 类和 KY Technology 类（S29GL064N）可重写卡带**已写入**，ROM 和存档校验通过。
  - 发现的设计缺陷：元件位于 Mega 的 USB-B 接口上方（K-5，D238）；已在 `16_bits` v1.0 和 `famicom_nes` 上修复，其他板子尚待修复。
- 五片 PIC12F629 已烧录并回读校验；都未用 SA-1 卡带测试（D214、D220；测试请求见 issue #28）。

**尚缺：** NES、Famicom、Master System、N64、GB/GBC/GBA 以及适配器系统的硬件测试（GitHub 上的 *help wanted* issue #1 至 #26；步骤见 `docs/referencia/uso.md` 第 7 节和 `docs/referencia/teste-de-bancada.md`）；写入 SNES SRAM；组装其他板子，并用实物核对卡槽尺寸、标签朝向和支撑柱；在 KiCad 中手工检查自动布线的结果；设计 F-20 适配器；在 macOS 和 Windows 上测试 1,000,000 波特串口；审校 ru 和 zh 翻译；dmg 和 msi 安装包。目前只下单了最初的 `16_bits` v1.0；下一块将是 `famicom_nes` v1.0（D251）。完整清单和尚缺的 OSCR 功能：`docs/planos/pendencias.md` 和 `docs/referencia/funcoes-oscr.md`。

## SNES CIC：8 脚芯片的替代方案

带 SNES 卡槽的板子使用 **PIC12F629**（DIP-8，装在插座上，烧录 OSCR 的 `snescic-lock-resync.hex`）；只有 SA-1 卡带需要它。它还需要用真实的 SA-1 卡带测试：如果您有，可以通过 issue #28 帮忙（D255）。用 RP2040-Zero 在解释器中运行同一程序的替代方案（`docs/planos/placa-v1.3-rp2040.md`、`firmware/cic_rp2040/`，D89）已**暂停**，作为 *help wanted* 开放在 issue #27（D254）；它从未在硬件上运行过。

## 验证

```
python3 tools/check_netlist.py --board <板子>          # 原理图网表 vs boards/<板子>/docs/pinmap.md
kicad-cli sch erc boards/<板子>/hardware-<版本>/dumper.kicad_sch                # ERC
kicad-cli pcb drc --schematic-parity boards/<板子>/hardware-<版本>/dumper.kicad_pcb   # DRC
python3 tools/check_all_boards.py                     # 一次检查所有板子和版本
tools/export_fab.sh <板子> <版本>                       # 在 boards/<板子>/fab/ 生成 Gerber、钻孔、BOM 和压缩包
```

## 重建 `vendor/`（不纳入版本控制）

```
mkdir -p vendor/oscr && cd vendor/oscr
git clone --depth 1 https://github.com/sanni/cartreader legacy
git clone --depth 1 https://github.com/oscartreader/oscr-firmware firmware
```

`tools/gen_pinmap.py` 读取 `vendor/oscr/legacy/`（pinout.ods、KiCad 原理图、固件）。

## 参与贡献

见 `CONTRIBUTING.md`。硬件测试最有帮助：使用 “Teste em hardware”（硬件测试）模板开一个 issue（板子、卡带、版本、日志）。

## 环境要求

KiCad 10.0.8（`kicad-cli`）、Python 3.11+。重新布线需要：KiCad MCP 服务器（带 `pcbnew` 的 Python）和 Freerouting；见 `tools/README.zh.md` 和 `docs/decisoes.md`（D92 至 D101）。

## 许可证

硬件：**CC BY 4.0**。软件：**GPL v3 或更高版本**。与 OSCR 的许可证相同；见 `LICENSE.md`。
