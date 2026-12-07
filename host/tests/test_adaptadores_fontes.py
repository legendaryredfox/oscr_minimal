# SPDX-License-Identifier: GPL-3.0-or-later
"""F-21 (D285): os arquivos de terceiros de adaptadores/ batem com adaptadores/fontes.json (SHA-256, README, seção do plano)."""
import subprocess
import sys
from pathlib import Path


def test_fontes_dos_adaptadores():
    root = Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, str(root / "tools/check_adaptador_fontes.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
