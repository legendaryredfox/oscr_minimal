# SPDX-License-Identifier: GPL-3.0-or-later
"""Descobrir o sistema do cartucho no slot (P5, D160; ideia do ID de adaptador do UMDv3 e do `-read auto` do SNES_Dumper).

Só LEITURA: usa o `DETECT` de cada sistema (o mesmo que o usuário rodaria à mão), nunca o de flash do Mega Drive (que escreve comandos de ID) e nunca escreve.
Ordem: primeiro os sistemas cujo cabeçalho tem uma marca própria (N64 `80 37 12 40`, logo da Nintendo no GBA e no GB, "SEGA" no Mega Drive, checksum do SNES, "TMR SEGA"
no Master System); o NES por último, porque o `DETECT` dele aceita qualquer dado que não seja um valor só ($00 ou $FF) e acusaria quase tudo. Para no primeiro sistema
que responde "detectado" (status 0). O Mega Drive sem a marca "SEGA" em $100 responde status 4 (H-11): pode ser um pirata, mas também outro cartucho no barramento,
que os slots dividem (um SNES no slot dele dava "Mega Drive"); por isso fica como candidato fraco: a busca segue pelos outros e só volta a ele, antes do NES, se nenhum
der status 0. O NES fica depois porque aceita quase tudo: sem isso todo pirata de Mega Drive viraria NES. Quem chama avisa quando o achado é o fraco (status 4).
Se o SNES também responde status 4 (dados sem cabeçalho válido), os dois estão em dúvida: não escolhe nenhum (D319; um SNES com mau contato dava "Mega Drive"). Game Gear e SG-1000 dependem de adaptador e não entram: escolha-os com `-s`. Só vale para detect, dump e save-read; gravar
(save-write, rom-write, flash-*) exige o sistema explícito. Cuidado: as saídas do Mega são de 5 V em qualquer slot; um cartucho de 3,3 V pode ser sondado como sistema
errado antes de ser achado: confira a tensão do cartucho antes."""
from __future__ import annotations

from typing import Iterable, Optional

from . import boards as B
from . import protocol as P
from .client import TimeoutError_

AUTO_ORDER = ("n64", "gba", "gb", "md", "snes", "sms", "nes")
WEAK_OK = ("md",)                 # sistemas cujo status 4 vale como candidato fraco (H-11)


def candidates(info_systems: Optional[Iterable[str]], board: Optional[str]) -> Optional[list[str]]:
    """Sistemas a sondar: os do firmware que a placa escolhida (`--board`) também tem (D321). Sem placa, os do firmware (None ou vazio = todos)."""
    fw = list(info_systems) if info_systems else None
    if not board:
        return fw
    ids = B.resolve(board).systems
    # o Famicom é lido pelo mesmo DETECT do NES: uma placa só com o slot dele também sonda "nes"
    fits = [n for n in AUTO_ORDER if P.SYSTEMS[n][0] in ids or (n == "nes" and P.SYSTEMS["famicom"][0] in ids)]
    return [n for n in fits if fw is None or n in fw]


def autodetect(client, supported: Optional[Iterable[str]] = None) -> Optional[tuple[str, dict]]:
    """-> (nome do sistema, resposta do DETECT) do primeiro sistema detectado, ou None. `supported` = os sistemas que o firmware informa (None = todos)."""
    ok = set(supported) if supported is not None else None       # `candidates` já troca a lista vazia do firmware (simulador) por None
    weak = None                                                  # Mega Drive com status 4 (sem "SEGA"): só se nenhum outro antes do NES der status 0 (H-11)
    snes_doubt = False
    for name in AUTO_ORDER:
        if ok is not None and name not in ok:
            continue
        if name == "nes" and weak:
            break
        try:
            r = client.detect(P.SYSTEMS[name][0])
        except (P.DeviceError, P.ProtocolError, TimeoutError_):
            continue
        if r["status"] == 0:
            return name, r
        if name in WEAK_OK and r["status"] == 4 and weak is None:
            weak = (name, r)
        if name == "snes" and r["status"] == 4:
            snes_doubt = True
    return None if snes_doubt else weak
