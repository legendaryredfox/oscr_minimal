#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Roteia, confere e exporta um adaptador gerado por tools/adaptadores/gera.py (F-21).
# Uso: tools/adaptadores/fecha.sh <chave> [passadas] [--so-exportar]     (precisa de java e ~/.kicad-mcp/freerouting.jar)
# Saída em adaptadores/<chave>/<versão>/ (a que tem o projeto KiCad): PCB roteado, bom.csv, pedido/<chave>-<versão>-jlcpcb.zip e os renders. Sai com 1 se o ERC ou o DRC acusar algo.
set -euo pipefail
K=${1:?chave}; N=${2:-40}; cd "$(dirname "$0")/../.."
HW=$(dirname "$(ls adaptadores/"$K"/v*/dumper.kicad_pcb)"); V=$(basename "$HW"); PCB=$HW/dumper.kicad_pcb; PY=/usr/bin/python3; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
if [ "${3:-}" != "--so-exportar" ]; then
  $PY tools/troca/route.py "$HW" "$N"
  $PY tools/historico/revisao/widen_power.py "$PCB"
  $PY tools/boards/megadrive/stitch.py "$PCB" 5 --manter
  $PY tools/troca/pads_solidos.py "$HW"
fi
$PY tools/adaptadores/trilhas_dedos.py "$PCB"
# daqui em diante só se lê o projeto: cada conferência e cada exportação roda ao mesmo tempo
pids=()
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o "$T/drc.txt" "$PCB" >/dev/null & pids+=($!)
kicad-cli sch erc --severity-all --exit-code-violations -o "$T/erc.txt" "$HW/dumper.kicad_sch" >/dev/null & pids+=($!)
mkdir -p "$T/g" "$HW/pedido"
(kicad-cli pcb export gerbers --no-x2 --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts" -o "$T/g/" "$PCB"
 kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o "$T/g/" "$PCB") >/dev/null & pids+=($!)
kicad-cli sch export bom --fields 'Reference,Value,Footprint,${QUANTITY}' --labels 'Ref,Valor,Footprint,Qtd' --group-by Value,Footprint \
  --ref-range-delimiter '' -o "$HW/bom.csv" "$HW/dumper.kicad_sch" >/dev/null & pids+=($!)
for L in top:cima bottom:baixo; do
  kicad-cli pcb render --side "${L%%:*}" --quality basic --background default --width 1768 --height 1300 -o "$HW/render-${L##*:}.png" "$PCB" >/dev/null & pids+=($!)
done
falhou=0; for p in "${pids[@]}"; do wait "$p" || falhou=1; done
echo "DRC:"; grep -A4 '^\[' "$T/drc.txt" | head -60 || echo "  limpo"
echo "ERC:"; grep -A3 '^\[' "$T/erc.txt" | head -40 || echo "  limpo"
[ "$falhou" -eq 0 ] || { echo "REPROVADO: pacote de pedido não gerado"; exit 1; }
Z="$PWD/$HW/pedido/$K-$V-jlcpcb.zip"; rm -f "$Z"
(cd "$T/g" && zip -q -X "$Z" ./*.gtl ./*.gbl ./*.gts ./*.gbs ./*.gto ./*.gbo ./*.gm1 ./*.drl)
sha256sum "$Z"
