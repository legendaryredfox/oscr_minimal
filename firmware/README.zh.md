# firmware/

*语言：[Português (pt-BR)](README.md) · [English](README.en.md) · [Русский](README.ru.md) · **中文**。葡萄牙语版为基准版本。*

| 文件夹 | 内容 |
|---|---|
| `oscr/` | **当前固件**：新版 OSCR 固件（`vendor/oscr/firmware`）的分支，去掉了 SD，串口协议循环在 `src/dumper/`。相对上游的改动、串口数据流的行为和闪存预算：`docs/referencia/fork-oscr.md`。 |
| `oscr/pc-tests/` | 在电脑上运行的测试：协议（分帧、CRC32、会话、MOCK 模式和流模式）、各系统的纯规则（`include/dumper/*Core.h`），以及 `host/` 交叉测试使用的 `sim_stdio`。 |
| `cic_rp2040/` | 用 RP2040-Zero 代替 PIC12F629 的 SNES CIC。**已暂停**（D254），作为 *help wanted* 开放在 issue #27；从未在 RP2040 上运行过（`docs/planos/placa-v1.3-rp2040.md`）。 |
| `arquivo/` | **已归档（D76）**：之前自写的固件。见 `arquivo/README.md`。 |

## 编译和烧录当前固件

```
cd firmware/oscr
~/.platformio/penv/bin/pio run -e SerialASCII               # 为 Mega 2560 编译
~/.platformio/penv/bin/pio run -e SerialASCII -t upload     # 烧录（或：dumper firmware-flash，或图形界面中的卡片）
python3 ../../tools/flash_budget.py check                   # 闪存和 RAM 在限值内（95 % 和 80 %）
```

2026-11-28 的占用：约 206 KB 闪存（81 %）和 5.6 KB RAM（69 %）。已在硬件上运行：不带扩展板的 Mega 和 `16_bits` v1.0（SNES 和 Mega Drive，D244 至 D247）。

协议波特率：1,000,000（`user.ini` 中的 `monitor_speed`）。OSCR 固件只能在 AVR 上运行；在电脑上可以测试协议和纯规则：

```
make -C firmware/oscr/pc-tests test
(cd host && python3 -m pytest -q)          # 包括 Python 与 C++ 协议的交叉测试（sim_stdio）
```
