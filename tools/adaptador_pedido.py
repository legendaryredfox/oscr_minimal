#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pacotes de pedido dos adaptadores da comunidade (F-21, D287).

Cada entrada de adaptadores/fontes.json guarda o arquivo exatamente como foi baixado e uma lista
"pedido": os zips que vão para o fabricante (JLCPCB), só com gerbers e furação. Um item do pedido é:
- o próprio arquivo baixado, quando ele já é um pacote de gerbers limpo (sem "de" e sem "excluir");
- um zip que está dentro do arquivo baixado ("de": caminho do membro), copiado byte a byte;
- o arquivo baixado sem os membros que atrapalham o fabricante ("excluir": expressão regular sobre o
  caminho do membro; pastas, __MACOSX e "._*" saem sempre), remontado com os mesmos bytes de cada membro.

Uso: python3 tools/adaptador_pedido.py --gerar   (escreve os pacotes que faltam ou mudaram)
     python3 tools/adaptador_pedido.py           (só confere; o check_adaptador_fontes.py chama conferir_item)
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "adaptadores"
_LIXO = re.compile(r"(^|/)__MACOSX/|(^|/)\._")


def membros_filtrados(original: bytes, excluir: str) -> list[tuple[str, bytes]]:
    """Membros do zip original que entram no pacote, com o nome sem a pasta, na ordem do original."""
    rx = re.compile(excluir) if excluir else None
    saida: list[tuple[str, bytes]] = []
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        for info in z.infolist():
            n = info.filename
            if info.is_dir() or _LIXO.search(n) or (rx and rx.search(n)):
                continue
            saida.append((n.rsplit("/", 1)[-1], z.read(info)))
    nomes = [n for n, _ in saida]
    if len(set(nomes)) != len(nomes):
        raise ValueError("dois membros com o mesmo nome depois de tirar a pasta")
    return saida


def montar(membros: list[tuple[str, bytes]]) -> bytes:
    """Zip determinístico: data fixa, permissões fixas, ordem dada."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, dados in membros:
            info = zipfile.ZipInfo(nome, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, dados)
    return buf.getvalue()


def conteudo(dados: bytes) -> list[tuple[str, bytes]]:
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        return [(i.filename, z.read(i)) for i in z.infolist() if not i.is_dir()]


def esperado(original: bytes, item: dict) -> bytes | None:
    """Bytes esperados do pacote, ou None quando o pacote é o próprio arquivo baixado."""
    if "de" in item:
        with zipfile.ZipFile(io.BytesIO(original)) as z:
            return z.read(item["de"])
    if "excluir" in item:
        return montar(membros_filtrados(original, item["excluir"]))
    return None


def conferir_item(pasta: Path, entrada: dict, item: dict) -> list[str]:
    erros: list[str] = []
    for campo in ("arquivo", "sha256", "placa_mm", "camadas", "espessura_mm"):
        if campo not in item:
            erros.append(f"pedido {item.get('arquivo', '?')}: falta o campo {campo}")
    if erros:
        return erros
    arq = pasta / item["arquivo"]
    if not arq.is_file():
        return [f"pedido não existe: {arq.relative_to(ROOT)} (rode tools/adaptador_pedido.py --gerar)"]
    dados = arq.read_bytes()
    if hashlib.sha256(dados).hexdigest() != item["sha256"]:
        erros.append(f"pedido {item['arquivo']}: SHA-256 diferente do registrado")
    origem = (pasta / entrada["arquivo"]).read_bytes()
    esp = esperado(origem, item)
    if esp is None:
        if item["arquivo"] != entrada["arquivo"]:
            erros.append(f"pedido {item['arquivo']}: sem 'de' nem 'excluir', tem que ser o próprio {entrada['arquivo']}")
    elif "de" in item:
        if dados != esp:
            erros.append(f"pedido {item['arquivo']}: não é igual a {item['de']} de {entrada['arquivo']}")
    elif conteudo(dados) != conteudo(esp):
        erros.append(f"pedido {item['arquivo']}: membros diferentes dos de {entrada['arquivo']} filtrado")
    return erros


def gerar(base: Path = BASE) -> int:
    dados = json.loads((base / "fontes.json").read_text(encoding="utf-8"))
    n = 0
    for e in dados["adaptadores"]:
        pasta = base / e["chave"] / e["versao"]
        origem = (pasta / e["arquivo"]).read_bytes()
        for item in e.get("pedido", []):
            esp = esperado(origem, item)
            if esp is None:
                continue
            arq = pasta / item["arquivo"]
            if arq.is_file() and (arq.read_bytes() == esp or ("excluir" in item and conteudo(arq.read_bytes()) == conteudo(esp))):
                continue
            arq.parent.mkdir(parents=True, exist_ok=True)
            arq.write_bytes(esp)
            print("escrito", arq.relative_to(ROOT), hashlib.sha256(esp).hexdigest())
            n += 1
    return n


def main() -> int:
    if "--gerar" in sys.argv[1:]:
        print(f"{gerar()} pacote(s) escrito(s)")
        return 0
    dados = json.loads((BASE / "fontes.json").read_text(encoding="utf-8"))
    erros = [m for e in dados["adaptadores"] for item in e.get("pedido", [])
             for m in conferir_item(BASE / e["chave"] / e["versao"], e, item)]
    for m in erros:
        print("ERRO", m)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
