# tools/

*语言：[Português (pt-BR)](README.md) · [English](README.en.md) · [Русский](README.ru.md) · **中文**。葡萄牙语版为基准版本。*

硬件辅助脚本。都从仓库根目录运行。通用脚本（`gen_pinmap.py`、`build_lib.py`、`plan_layout.py`……）针对 `boards/16_and_8_bits/` 板子；`check_netlist.py` 和 `export_fab.sh` 以板子为参数，每块板子在 `tools/boards/<板子>/` 有自己的脚本文件夹。`tools/historico/` 保存已完成使命的脚本记录（`pcb_v12/`、`revisao/`）。

`render_board.sh <板子> <版本...>` 重新生成每个 `boards/<板子>/hardware-<版本>/` 中的 `render-cima.png` 和 `render-baixo.png`；`gen_readme_versoes.py` 重新生成每个版本的 `README.md`（D129）。

| 脚本 | 用途 | 依赖 |
|---|---|---|
| `check_netlist.py` | 将原理图网表与 `boards/<板子>/docs/pinmap.md` 核对（`--board <板子>`：`16_bits`、`megadrive`、`snes`、`nes`、`famicom`、`famicom_nes`、`gb_gba`；`16_bits` v1.2 包括 C5、C6、测试点和 D50）（网络、VCC 接 5V、GND）。**在第 3 和第 5 阶段结束时运行。** 有不一致时以代码 1 退出。 | PATH 中的 `kicad-cli` 10、Python 3.11 |
| `check_all_boards.py` | 一次检查**所有板子和版本**（K-1，D161）：通过 `kicad-cli` 做 ERC 和带一致性检查的 DRC（未连接、短路、间距、悬空过孔、缺失元件都会报错）、必需的丝印（CC BY 4.0、版本、标签朝向、“UM CARTUCHO POR VEZ”——一次一张卡带），以及每块板子当前版本的网表（`check_netlist.py`）、README、渲染图、Gerber、BOM 和压缩包与 `PEDIDO.md` 对照的 SHA-256。`--board <板子>`、`--no-drc`（快速）、`--json`、`-j N`。22 个版本约 90 秒。 | `kicad-cli` 10、Python 3.11 |
| `check_usb_mega.py` | 检查是否有元件位于 Mega 的 USB-B 接口上方（K-5，D238、D307）：任何板子都报错。由 `check_all_boards.py` 调用。 | Python 3.11 |
| `check_carcacas.py` | 检查 SNES、NES 或 Famicom 卡带外壳下方是否有较高的元件（K-9，D330）；使用 `--vagas REF` 可列出该元件的可用位置。由 `check_all_boards.py` 调用。 | Python 3.11 |
| `gui_smoke.sh` | 在虚拟显示器（Xvfb `:97`）上打开图形界面，检查窗口在正常和窄宽度下都出现且不是空白，并保存截图（H-0b，D161）。无需板子和屏幕。 | Xvfb、xdotool、ImageMagick、Java |
| `flash_budget.py` | 固件的闪存和 RAM 预算（D162）。`check`：编译 `SerialASCII` 和 `SerialASCII_Volt`，闪存超过 95 % 或 RAM 超过 80 % 时失败。`measure`：按命名空间（OSCR 核心、基础设施、dumper 层）汇总 `firmware.elf` 的符号大小；表格见 `docs/referencia/fork-oscr.md` 第 6 节。 | `pio`（PlatformIO）、`firmware/oscr/toolchain` 中的 `avr-nm` |
| `gen_perfis.py` | 根据每个版本的 `pinmap.md`（卡槽）和 “TRAVA 3,3 V” 丝印（电压选择器）生成板子配置（`boards/perfis.json`、`host/oscr_host/perfis.json` 中的副本和 Kotlin 的 `perfis.tsv`）。`--check` 在有过期内容时失败（pytest 中有测试会运行它）。 | Python 3.11 |
| `build_images.py` | 编译固件并生成 `firmware/images/`（`.hex`、带版本、系统和 SHA-256 的 `manifest.json` 和 `manifest.tsv`），命令行和图形界面从这里给 Arduino 烧录固件（D162）。不纳入 git。 | `pio` |
| `gen_pinmap.py` | 从 `vendor/oscr/` 中的 OSCR 克隆（不纳入版本控制；重建方法见根目录 README）生成 `boards/16_and_8_bits/docs/pinmap.md`。 | `vendor/oscr/`、Python 3.11 |
| `build_lib.py` | 生成 `boards/_lib/` 中的符号和封装（OSCR 卡槽、Mega R3、Si5351）。 | Python 3.11 |
| `gen_connections.py`、`sync_net_names.py` | 生成并同步原理图的连接和网络名称。 | Python 3.11 |
| `plan_layout.py` | 计算卡槽和元件的位置（D23）。 | Python 3.11 |
| `historico/pcb_v12/` | 把 `16_bits` 改为 v1.2 的脚本记录（D87）：网格间距图、A* 布线器、C5、C6、`/CART` 和测试点。仅供参考，不是现成工具（`pcb_v12/README.md`）。 | KiCad MCP venv 中的 Python（`pcbnew`、`numpy`、`scipy`） |
| `boards/megadrive/`、`boards/snes/`、`boards/nes/`、`boards/famicom/`、`boards/famicom_nes/`、`boards/gb_gba/`、`boards/n64/`、`boards/16_bits/`、`historico/revisao/` | 单系统板子的脚本（D92 至 D95、D98、D100、D101）和审查脚本（D96、D97、D99、D104）：每块板子的 `place.py`；`megadrive/` 中的通用脚本（`strip_sch.py`、`fix_nets.py`、`add_zones.py`、`stitch.py`、`frag_vias.py`、`tp_header.py`）；`nes/sync_unconnected.py` 和 `retext.py`；`revisao/`（D104 的 `widen_power.py`、`solid_pad.py`、`move_tps.py`、`silk_aviso_usb.py`，D107 的 `v12_c4.py` 和 `v12_silk.py`，D108 的 `schlib.py` 和 `v12b_*.py`）；`gb_gba/route_net.py`。见 `boards/` 中各板子的 README。 | KiCad MCP venv 中的 Python |
| `troca/` | F1、J1、电压选择器和串联电阻（D138）以及换卡模块的移除（D139）：`v138.py`、`sch_block.py`、`pcb_block.py`、`route.py`、`finish.py`、`sem_bloco.py`、`verifica.sh`、`boards.json`。见 `docs/referencia/seletor-tensao.md`。`render_board.sh <板子>` 重新生成 `render.png`。 | KiCad MCP venv 中的 Python、`kicad-cli` 10、Java 和 Freerouting |
| `importar_base_oscr.py` | 把旧版 OSCR（`vendor/oscr/legacy/sd`）中本项目支持系统的游戏数据库复制到 `database/oscr/`，附带 `ORIGEM.txt` 和 `INDEX.txt`（D88）。更新克隆后重新运行。 | Python 3.11、`vendor/oscr/` 克隆 |
| `export_fab.sh` | `tools/export_fab.sh <板子> <版本>`：在 `boards/<板子>/fab/` 生成 Gerber、钻孔、`bom.csv` 和两个压缩包（`HWDIR`/`GDIR` 可导出放在旁边的修订版，D97）。 | `kicad-cli` 10、`zip` |
| `gen_decisoes_index.py` | 重新生成 `docs/decisoes.md` 的索引。 | Python 3 |
| `gen_cli_messages.py` | 根据 `host/oscr_host/cli/messages.py` 生成 `cli-messages.tsv`（Kotlin 命令行的消息目录）；`--check` 检查是否最新（D133）。 | Python 3 |
| `pic/` | 烧录 PIC12F629（PICkit 2 以及装有 ardpicprog 的 Arduino Uno，D90、D91）。`pic/shield_uno/`：KiCad 中的 Uno 扩展板，附面包板和洞洞板指南（D102）。 | 见 `pic/README.md` 和 `pic/shield_uno/README.md` |
| `fill_zones.py` | 通过 `pcbnew` 填充铜区。 | KiCad MCP venv 中的 Python（`~/development/llms/KiCAD-MCP-Server`）、KiCad 10 |

注意：KiCad MCP 写文件不是原子操作（一次超时曾把一个 `.kicad_sch` 清空）。批量运行前请先复制 `boards/16_and_8_bits/hardware-v1.1/*.kicad_*`。

Gerber：`kicad-cli pcb export gerbers --no-x2 --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"`（`--no-x2` 可复现 `boards/16_and_8_bits/fab/gerbers-v1.1` 中的文件）和 `kicad-cli pcb export drill`；然后更新压缩包。
