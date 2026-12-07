# SPDX-License-Identifier: GPL-3.0-or-later
"""F-21 (D285): os arquivos de terceiros de adaptadores/ batem com adaptadores/fontes.json (SHA-256, README, seção do plano)."""
import subprocess
import sys
from pathlib import Path


def test_fontes_dos_adaptadores():
    root = Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, str(root / "tools/check_adaptador_fontes.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def _zip(membros):
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nome, dados in membros:
            z.writestr(nome, dados)
    return buf.getvalue()


def _pedido():
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools"))
    import adaptador_pedido
    return adaptador_pedido


def test_pacote_filtrado_tira_lixo_e_mantem_bytes():
    ap = _pedido()
    orig = _zip([("G/a.GTL", b"cobre"), ("__MACOSX/G/._a.GTL", b"x"), ("G/._b.GBL", b"y"), ("G/a.DRR", b"relatorio"), ("G/a.TXT", b"M48")])
    pac = ap.esperado(orig, {"excluir": r"\.DRR$"})
    assert ap.conteudo(pac) == [("a.GTL", b"cobre"), ("a.TXT", b"M48")]
    assert ap.esperado(orig, {"excluir": r"\.DRR$"}) == pac  # determinístico


def test_pacote_de_membro_interno_e_byte_a_byte():
    ap = _pedido()
    interno = _zip([("x.GTL", b"cobre")])
    orig = _zip([("pasta/x.zip", interno), ("pasta/foto.JPG", b"jpg")])
    assert ap.esperado(orig, {"de": "pasta/x.zip"}) == interno
    assert ap.esperado(orig, {}) is None
