# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/check_adaptador_sega.py (D302): as tabelas do Game Gear e do Mark III passam, e um erro em cada fonte é apontado."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import check_adaptador_sega as c  # noqa: E402


def _tabela(nome):
    return next(t for t in c.TABELAS if t[0] == nome)


def _confere(nome, rows):
    _, _, _, portas, pinos, n = _tabela(nome)
    return c.confere_tabela(nome, rows, portas, pinos, c.pinmap(), n)


def test_tabelas_e_nucleo_batem():
    for nome, chave, md, *_ in c.TABELAS:
        assert _confere(nome, c.linhas(chave, md)) == []
    assert c.confere_nucleo(c.CORE.read_text(encoding="utf-8")) == []


def test_pino_trocado_e_linha_faltando_sao_apontados():
    rows = c.linhas("gg", False)
    a0 = next(i for i, r in enumerate(rows) if r[0] == "A0")
    sinal, slot, porta, pino = rows[a0]
    assert _confere("SMS-to-GG", rows[:a0] + [(sinal, slot, porta, pino + 1)] + rows[a0 + 1:])
    assert _confere("SMS-to-GG", rows[:a0] + [(sinal, "26", porta, pino)] + rows[a0 + 1:])
    assert any("faltam ['A0']" in e for e in _confere("SMS-to-GG", rows[:a0] + rows[a0 + 1:]))


def test_ph3_parado_no_retrode_e_apontado():
    texto = c.CORE.read_text(encoding="utf-8")
    assert c.confere_nucleo(texto.replace("PORTH |= RETRODE_CE;", "PORTH |= (1 << 6);", 1))
    assert c.confere_nucleo(texto.replace("(1 << 6) | (1 << 3);", "(1 << 6);", 1))
