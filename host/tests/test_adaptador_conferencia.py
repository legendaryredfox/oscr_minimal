# SPDX-License-Identifier: GPL-3.0-or-later
"""F-21, etapa 3 (T1 de docs/planos/adaptadores-v1.1.md): regras e veredito de tools/adaptador_conferencia.py.
Só as funções puras; a extração dos gerbers precisa do gerbonara e do shapely, que ficam fora do requirements do host."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def conf():
    sys.path.insert(0, str(ROOT / "tools"))
    import adaptador_conferencia
    return adaptador_conferencia


def _rep(**kw):
    rep = {"sinais": [], "divergencias": [], "gnd_vcc_curto": False, "vcc": ["13"], "gnd": ["B"], "pino57": []}
    rep.update(kw)
    return rep


def test_aprovado_sem_falhas(conf):
    assert conf.regras("coleco", _rep()) == {}
    assert conf.veredito("coleco/v1.0/pedido/x.zip", {}) == (True, "aprovado")


def test_divergencia_da_tabela(conf):
    f = conf.regras("a7800", _rep(sinais=["HALT"], divergencias=["HALT: plano slot 26 -> conector 2; no PCB -> nada"]))
    assert set(f) == {"tabela:HALT"}


def test_curto_gnd_vcc(conf):
    assert "curto" in conf.regras("coleco", _rep(gnd_vcc_curto=True))


def test_vcc_de_3v3_no_5v(conf):
    assert "vcc33" in conf.regras("ngp", _rep())
    assert "vcc33" not in conf.regras("ngp", _rep(vcc=[]))
    assert "vcc33" not in conf.regras("coleco", _rep())       # cartucho de 5 V


@pytest.mark.parametrize("chave,rotulo", [("msx", "42"), ("a7800", "32"), ("a8bit", "S"), ("c64", "E"),
                                          ("vectrex", "12"), ("trs80", "6")])
def test_pino57_permitido(conf, chave, rotulo):
    assert "pino57" not in conf.regras(chave, _rep(pino57=[rotulo]))


def test_pino57_proibido(conf):
    assert "pino57" in conf.regras("coleco", _rep(pino57=["7"]))
    assert "pino57" in conf.regras("msx", _rep(pino57=["42", "43"]))    # o que sobra além do permitido


def test_veredito_conhecidas(conf):
    pac = "ngp/v1.0/ngp_adapter.zip"
    bom, frase = conf.veredito(pac, {"vcc33": "x"})
    assert bom and frase.startswith("reprovado, como se espera")
    bom, frase = conf.veredito(pac, {})                       # a falha conhecida sumiu
    assert not bom and frase.startswith("REVER CONHECIDAS")
    bom, frase = conf.veredito(pac, {"vcc33": "x", "curto": "y"})
    assert not bom and frase == "REPROVADO: curto"


def test_erro_vira_falha(conf):
    assert conf.regras("coleco", {"erro": "sem tabela"}) == {"erro": "sem tabela"}


def _redes_v11():
    """Rede 7: o 3,3 V da v1.1 (pino 18 do conector, saída do LDO, C2, C3 e R1); rede 1: o 5 V do slot (C1 e entrada do LDO)."""
    con = ("TH", 34.15, 28.1)
    return {con: ("N", 18)}, {7: {con, *(("TH", float(i), 15.0) for i in range(4))}, 1: {("TH", 61.0, 15.0), ("TH", 55.0, 18.0)}}


def test_vcc_na_rede_do_regulador(conf):
    lab, redes = _redes_v11()
    assert conf.vcc_do_regulador({("N", 18)}, lab, redes, {1, 2})


def test_vcc_solto_ou_num_dedo_nao_vale(conf):
    lab, redes = _redes_v11()
    assert not conf.vcc_do_regulador({("N", 18)}, lab, redes, {1, 7})                  # a rede toca um dedo do slot
    assert not conf.vcc_do_regulador({("N", 18)}, lab, {7: {("TH", 34.15, 28.1)}}, {1})   # pino solto, sem regulador
    assert not conf.vcc_do_regulador({("N", 18)}, lab, {1: redes[1]}, {1})             # pino sem rede
