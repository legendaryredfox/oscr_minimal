# boards/ — 硬件版本

*语言：[Português (pt-BR)](README.md) · [English](README.en.md) · [Русский](README.ru.md) · **中文**。葡萄牙语版为基准版本；各板子的 README 和 `docs/` 为葡萄牙语。*

每个文件夹都是 OSCR 的一个最小硬件版本，做成 Arduino Mega 2560 R3 的扩展板，只用 USB（没有 LCD、SD 和 RTC）。固件、`host/` 和 `gui/`（仓库根目录）是共用的；不同板子之间变化的是卡槽和引脚分配。

| 文件夹 | 卡槽 | 状态 |
|---|---|---|
| [`16_bits/`](16_bits/) | SNES、Mega Drive | **唯一下单、组装并用卡带测试过的板子（2026-11-03 的 v1.0，D233 至 D247）：** SNES 已读取并与 No-Intro 核对，Mega Drive 已读取和写入。KiCad 工程源自 `16_and_8_bits`，108 × 86 mm。**版本 v1.0、v1.2（无 TVS）和 v1.3（电压选择器，无 TVS 和 470 Ω 电阻），D128、D139 和 D140。** v1.2 的 Gerber（D87：`/CART` 接 D50，C5 和 C6，2.54 mm 测试点，D99）和 v1.0（原 `rev2`：0.8 mm 电源走线，D97；最初 v1.0 的压缩包使用 0.3 mm 走线，已在 D110 中移出仓库）。仓库中的 v1.0 后来加了 C5 和 C6（D252），并把 R1 和 R2 移离 Mega 的 USB-B 上方（K-5，D253）；已组装的板子是之前的版本 |
| [`megadrive/`](megadrive/) | Mega Drive | KiCad 工程由 `16_bits` 创建（D92），卡槽居中，107 × 65 mm，已生成 v1.2 Gerber。**v1.2 带 3.3 V / 5 V 电压选择器（D138）。** **v1.0 为 99.8 × 63.5 mm，适合 JLCPCB 最便宜的批次（D299）。** 未下单 |
| [`snes/`](snes/) | SNES | KiCad 工程由 `16_bits` 创建（D93），PIC12F629 装在插座上，107 × 65 mm，只有 v1.1（SA-1 需要 5 V：无选择器）。 **v1.0 为 99.8 × 63.5 mm，适合 JLCPCB 最便宜的批次（D299）。** 未下单 |
| [`nes/`](nes/) | NES | KiCad 工程由 `16_and_8_bits` 创建（D95），有 Si5351 无 PIC，110 × 65 mm，已生成 v1.2 Gerber。Famicom 见 `famicom/` 或 `famicom_nes/`。**v1.2 带 3.3 V / 5 V 电压选择器（D138）。** **v1.0 为 99.8 × 62.5 mm，适合 JLCPCB 最便宜的批次（D292）。** 未下单 |
| [`famicom/`](famicom/) | Famicom | KiCad 工程由 `16_and_8_bits` 创建（D98），无 Si5351 和 PIC，107 × 65 mm，已生成 v1.2 Gerber。**v1.2 带 3.3 V / 5 V 电压选择器（D138）。** **v1.0 为 99.8 × 62.5 mm，适合 JLCPCB 最便宜的批次（D293）。** 未下单 |
| [`famicom_nes/`](famicom_nes/) | Famicom 和 NES | KiCad 工程由 `16_and_8_bits` 创建（D100），有 Si5351 无 PIC，117 × 79 mm（D124），已生成 v1.1 Gerber。**v1.1 带 3.3 V / 5 V 电压选择器（D138）。** 两个版本都已修复 K-5；**v1.0 将是下一块下单的板子**（D251） |
| [`16_and_8_bits/`](16_and_8_bits/) | SNES、NES、Famicom、Mega Drive、GBA | KiCad 工程已完成，144 × 118 mm（v1.0，带保险丝的最小版）和 144 × 134 mm（**v1.1，NES、Famicom 和 Mega Drive 卡槽带 3.3 V / 5 V 电压选择器**，D157）。未下单 |
| [`megadrive_sms/`](megadrive_sms/) | Mega Drive、Master System | KiCad 工程由 `megadrive` v1.1 创建（D136），107.1 × 83.1 mm，**v1.0 不含换卡模块**，已生成 v1.0 Gerber。未下单。待办：SMS 标签朝向、固件中的 SMS 核心 |
| [`8_bits/`](8_bits/) | NES、Famicom、Master System | KiCad 工程由 `famicom_nes` 加上 `megadrive_sms` 的 SMS 卡槽创建（D153），117.1 × 97.1 mm（v1.0，带保险丝的最小版）和 117.1 × 109.1 mm（v1.1，带电压选择器）。未下单 |
| [`gb_gba/`](gb_gba/) | GBA；GB 和 GBC 通过适配器 | KiCad 工程由 `16_and_8_bits` 创建（D94），138 × 67 mm，已生成 v1.1 Gerber。 **v1.0 为 99.8 × 87.1 mm，适合 JLCPCB 最便宜的批次（D299）。** 未下单 |
| [`n64/`](n64/) | N64 | KiCad 工程由 `16_and_8_bits` 创建（D121），3.3 V，Si5351 只用于 EEPROM，110.1 × 65.1 mm，只有 v1.1（3.3 V 板：无选择器）。 **v1.0 为 99.8 × 60.5 mm，适合 JLCPCB 最便宜的批次（D299）。** 未下单 |
| [`completa/`](completa/) | SNES、NES、Famicom、Mega Drive、Master System、N64 和 GBA | KiCad 工程由 `16_and_8_bits` 加上 SMS 和 N64 卡槽创建（D156），144.2 × 152.2 mm（v1.0，带保险丝的最小版）和 144.2 × 168.2 mm（v1.1，除 SNES 外的 5 V 卡槽带电压选择器）。N64 在固件中被关闭。未下单 |
| [`_lib/`](_lib/) | 共用符号和封装 | 所有带 KiCad 工程的板子都在使用 |

每块有工程的板子都有一个 `render.png`（KiCad 3D 渲染，俯视，最新版本），并且**在每个版本的文件夹里**（`hardware-v1.0/` 等）有 `render-cima.png` 和 `render-baixo.png`（正面和背面，1768 × 1064，KiCad 3D 渲染截图），与该版本的 `README.md` 放在一起；用 `tools/render_board.sh <板子> <版本...>` 重新生成。每块板子的 `docs/bom.md` 列出可以不焊的元件、不焊后哪些功能失效以及影响哪些卡带。

## 换卡、F1 和电压选择器（D138、D139）

任何板子上卡槽的 5 V 都**不能通过软件切断**：换卡模块（Q1、Q2、Q3、绿色和黄色 LED、D19 和 D53；D126 至 D128）已在 D139 中移除。更换卡带时，**请拔掉 USB**。保留的有 F1（5×20 mm、500 mA 保险丝座，所有版本都有），以及带 5 V 卡槽的 v1.1 板上的 3.3 V / 5 V 选择器、J1 “TRAVA 3,3 V”（3.3 V 锁定）跳线和 470 Ω 串联电阻。电路和元件：[`docs/referencia/seletor-tensao.md`](../docs/referencia/seletor-tensao.md)。

## 原理图的画法

为方便人阅读（D122）：局部电路（LED、电阻、电容、Si5351、PIC、稳压器、上拉）在引脚之间用**直接连线**；电源使用 `+5V`、`+3V3`、`+5V_CART` 和 `GND` **符号**；**只有 Mega 和卡槽之间的长总线使用网络标签**。原理图页由 `tools/sch/regen.py` 生成（保留元件、位号和 UUID，只重画图形）；`tools/sch/verify.py` 检查连接关系保持不变，`tools/sch/sync_names.py` 同步 PCB 的网络名称（几何不变）。

## 每个版本的目录结构

```
boards/<版本>/
├── README.md        # 卡槽、状态、本板子的决策
├── hardware-v1.0/   # 每个版本一个文件夹（hardware-v1.1/ ...）：KiCad 工程（dumper.kicad_pro/_sch/_pcb、fp-lib-table、sym-lib-table）和该版本的 README.md
├── fab/             # 按版本：gerbers-<版本>/、bom-<版本>.csv 和 dumper-<版本>-jlcpcb.zip
└── docs/            # 本板子的 pinmap.md、bom.md、montagem.md（组装）
```

库表指向 `${KIPRJMOD}/../../_lib/`。与 OSCR HW5 完全相同的引脚分配仍是黄金法则（`CLAUDE.md` 第 3 节）。新版本从复制骨架并生成自己的 `docs/pinmap.md` 开始；`tools/check_netlist.py` 接受 `--board <文件夹>`，`tools/export_fab.sh <文件夹> <版本>` 生成生产文件；`gen_pinmap.py` 和 `tools/` 中的其他通用脚本指向 `16_and_8_bits/`。单系统板子在 `tools/boards/<板子>/` 有自己的脚本（完整步骤见 `boards/nes/README.md` 和 D96）。

所有新板子（`megadrive`、`snes`、`nes`、`famicom`、`famicom_nes`、`gb_gba`、`n64`）和带电压选择器的版本都由自动布线器布线（后者的布线全部重做），**没有在 KiCad 中手工检查过**；都没有下单、组装或用卡带测试过。

**已知缺陷（K-5，D238）：** 在多个版本中，R1（LED）以及某些版本中的一个 +5V 引脚（R2 或 C4）位于 Mega 的 USB-B 接口上方，而该接口外壳是 GND。已在 `famicom_nes`（v1.0 和 v1.1）和 `16_bits` v1.0 上修复；`16_bits` v1.2 和 v1.3、`8_bits`、`famicom`、`megadrive`、`megadrive_sms` 和 `n64` 尚未修复。组装这些板子之前，请用胶带把 USB-B 外壳绝缘。`tools/check_all_boards.py` 会发出警告（`tools/check_usb_mega.py`）。
