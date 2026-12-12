#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Depois de tools/boards/desacoplamento.py (D294): silk do Mega (D295), Freerouting, largura da alimentação, costura de GND e verificação.
# Uso: tools/boards/desacoplamento.sh <placa> <versão> [passadas]     (precisa de java e ~/.kicad-mcp/freerouting.jar)
set -eu
B=${1:?placa}; V=${2:?versão}; cd "$(dirname "$0")/../.."
HW=boards/$B/hardware-$V; PY=/usr/bin/python3
$PY tools/boards/silk_mega.py "$HW/dumper.kicad_pcb"
$PY tools/troca/route.py "$HW" "${3:-40}"
$PY tools/historico/revisao/widen_power.py "$HW/dumper.kicad_pcb"
$PY tools/boards/megadrive/stitch.py "$HW/dumper.kicad_pcb" 5 --manter
bash tools/troca/verifica.sh "$B" "$V"
