#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere os arquivos de terceiros da pasta adaptadores/ (F-21, D285) contra adaptadores/fontes.json:
1. cada entrada tem os campos obrigatórios, URL https e SHA-256 de 64 dígitos hexadecimais;
2. o arquivo existe em adaptadores/<chave>/<versao>/<arquivo>, tem esse SHA-256 e abre como zip sem erro;
3. a pasta da versão tem README.md, que cita o autor, a URL de origem e o SHA-256;
4. a chave tem seção em docs/planos/adaptadores.md (âncora adaptador-<chave>, ou a do campo opcional
   "secao"; "secao": null quando a seção ainda não existe, o que só vale com "conferencia": "pendente");
5. cada item de "pedido" (os zips que vão para o fabricante, D287) existe, tem o SHA-256 registrado e
   o conteúdo que o tools/adaptador_pedido.py deriva do arquivo baixado;
6. cada adaptador desenhado aqui ("proprios") tem o projeto KiCad, a BOM, os renders e o pacote de pedido com o SHA-256
   registrado, e o README.md cita o original, a licença e o SHA-256;
7. nenhum arquivo dentro de adaptadores/<chave>/ ficou fora da lista (além dos README.md). adaptadores/_lib/ é a
   biblioteca dos desenhados aqui (tools/adaptadores/build_lib.py) e fica de fora.
Sai com 1 se algo divergir."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from adaptadores_doc import secao  # noqa: E402
from adaptador_pedido import conferir_item  # noqa: E402

BASE = ROOT / "adaptadores"
CAMPOS = ("chave", "versao", "arquivo", "url", "discussao", "autor", "autor_conferido", "licenca", "sha256", "baixado_em", "modificado", "conferencia", "pedido")


CAMPOS_PROPRIOS = ("chave", "versao", "arquivo", "sha256", "baseado_em", "autor_original", "licenca", "placa_mm", "camadas", "espessura_mm", "conferencia")
PROJETO = ("dumper.kicad_pro", "dumper.kicad_sch", "dumper.kicad_pcb", "fp-lib-table", "sym-lib-table", "bom.csv", "render-cima.png", "render-baixo.png")


def conferir_proprio(base: Path, e: dict) -> tuple[list[str], set[Path]]:
    """Confere um adaptador desenhado aqui; devolve (erros, arquivos que pertencem a ela)."""
    nome = f"próprio {e.get('chave', '?')} {e.get('versao', '?')}"
    if faltam := [c for c in CAMPOS_PROPRIOS if c not in e]:
        return [f"{nome}: faltam os campos {', '.join(faltam)}"], set()
    pasta = base / e["chave"] / e["versao"]
    arqs = {pasta / a for a in (*PROJETO, e["arquivo"])}
    erros = [f"{nome}: falta {a.relative_to(base)}" for a in sorted(arqs) if not a.is_file()]
    pac, leia = pasta / e["arquivo"], pasta / "README.md"
    if pac.is_file() and hashlib.sha256(pac.read_bytes()).hexdigest() != e["sha256"]:
        erros.append(f"{nome}: SHA-256 de {pac.name} diferente do registrado")
    texto = leia.read_text(encoding="utf-8") if leia.is_file() else ""
    erros += [f"{nome}: README.md não cita o campo {c} ({e[c]})" for c in ("sha256", "baseado_em", "autor_original", "licenca") if e[c] not in texto]
    return erros, arqs | {pasta / "dumper.kicad_prl"}


def conferir(base: Path = BASE) -> list[str]:
    erros: list[str] = []
    dados = json.loads((base / "fontes.json").read_text(encoding="utf-8"))
    listados: set[Path] = set()
    chaves: set[str] = set()
    for i, e in enumerate(dados.get("adaptadores", [])):
        nome = f"entrada {i} ({e.get('chave', '?')})"
        faltam = [c for c in CAMPOS if c not in e]
        if faltam:
            erros.append(f"{nome}: faltam os campos {', '.join(faltam)}")
            continue
        if not re.fullmatch(r"[a-z0-9]+", e["chave"]) or not re.fullmatch(r"v\d+\.\d+", e["versao"]):
            erros.append(f"{nome}: chave ou versão fora do padrão ({e['chave']}, {e['versao']})")
            continue
        if not e["url"].startswith("https://"):
            erros.append(f"{nome}: URL sem https: {e['url']}")
        if not re.fullmatch(r"[0-9a-f]{64}", e["sha256"]):
            erros.append(f"{nome}: SHA-256 inválido")
        if not str(e["licenca"]).strip():
            erros.append(f"{nome}: licença vazia (use 'nenhuma declarada')")
        chaves.add(e["chave"])
        pasta = base / e["chave"] / e["versao"]
        arq = pasta / e["arquivo"]
        listados.add(arq)
        if not arq.is_file():
            erros.append(f"{nome}: arquivo não existe: {arq.relative_to(ROOT)}")
            continue
        h = hashlib.sha256(arq.read_bytes()).hexdigest()
        if h != e["sha256"]:
            erros.append(f"{nome}: SHA-256 de {arq.name} é {h}, a lista diz {e['sha256']}")
        if arq.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(arq) as z:
                    ruim = z.testzip()
                if ruim:
                    erros.append(f"{nome}: {arq.name} tem erro em {ruim}")
            except zipfile.BadZipFile:
                erros.append(f"{nome}: {arq.name} não abre como zip")
        leia = pasta / "README.md"
        if not leia.is_file():
            erros.append(f"{nome}: falta {leia.relative_to(ROOT)}")
        else:
            texto = leia.read_text(encoding="utf-8")
            for campo in ("autor", "url", "sha256"):
                if e[campo] not in texto:
                    erros.append(f"{nome}: {leia.relative_to(ROOT)} não cita o {campo} ({e[campo]})")
        if not e["pedido"]:
            erros.append(f"{nome}: pedido vazio (sem gerbers prontos, o adaptador vai para a lista de fazer)")
        for item in e["pedido"]:
            erros.extend(f"{nome}: {m}" for m in conferir_item(pasta, e, item))
            listados.add(pasta / item.get("arquivo", ""))
        sec = e.get("secao", e["chave"])
        if sec is None:
            if e["conferencia"] != "pendente":
                erros.append(f"{nome}: sem seção no plano, a conferência tem que ser 'pendente'")
        else:
            try:
                secao(sec)
            except KeyError:
                erros.append(f"{nome}: sem seção adaptador-{sec} em docs/planos/adaptadores.md")
    for e in dados.get("proprios", []):
        es, arqs = conferir_proprio(base, e)
        erros += es
        listados |= arqs
        chaves.add(e.get("chave", ""))                      # o cps3 só existe desenhado aqui, sem original na pasta (D287)
    for p in sorted(base.rglob("*")):
        if p.relative_to(base).parts[0] == "_lib":
            continue
        if p.is_file() and p.parent != base and p.name != "README.md" and p not in listados:
            erros.append(f"arquivo fora de fontes.json: {p.relative_to(ROOT)}")
    for d in sorted(x for x in base.iterdir() if x.is_dir() and x.name != "_lib"):
        if d.name not in chaves:
            erros.append(f"pasta sem entrada em fontes.json: {d.relative_to(ROOT)}")
    return erros


def main() -> int:
    erros = conferir()
    for e in erros:
        print("ERRO", e)
    n = len(json.loads((BASE / "fontes.json").read_text(encoding="utf-8"))["adaptadores"])
    print(f"adaptadores/fontes.json: {n} arquivo(s), {len(erros)} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
