# SPDX-License-Identifier: GPL-3.0-or-later
"""Dados de uma ROM que ficam fora dela (F-22, D326): o nome do arquivo e a capa. Espelho de gui/shared/.../RomFiles.kt.

O nome vem da base de dados (No-Intro, pelo CRC32) ou do usuário. A capa é uma imagem ao lado da ROM, com o mesmo nome; ela vem de um arquivo do
usuário ou do repositório público libretro-thumbnails (GitHub), que usa os nomes do No-Intro. A rede só é usada quando o usuário pede a capa, e o
pedido leva só o nome do jogo."""
from __future__ import annotations

import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from . import database as DB
from . import romheader as RH
from .protocol import SYSTEMS

COVER_EXTS = (".png", ".jpg", ".jpeg")
_COMPANIONS = COVER_EXTS + (".sav", ".srm", ".rtc")            # acompanham a ROM quando ela muda de nome
MAX_COVER = 10 * 1024 * 1024
COVER_BASE = "https://raw.githubusercontent.com/libretro-thumbnails/"

# Arquivo da base (sem extensão) ou extensão da ROM -> repositório de capas
_REPOS = {
    "snes": "Nintendo_-_Super_Nintendo_Entertainment_System", "nes": "Nintendo_-_Nintendo_Entertainment_System", "md": "Sega_-_Mega_Drive_-_Genesis",
    "gb": "Nintendo_-_Game_Boy", "gbc": "Nintendo_-_Game_Boy_Color", "gba": "Nintendo_-_Game_Boy_Advance", "n64": "Nintendo_-_Nintendo_64",
    "sms": "Sega_-_Master_System_-_Mark_III", "gg": "Sega_-_Game_Gear", "sg1000": "Sega_-_SG-1000", "32x": "Sega_-_32X",
    "pce": "NEC_-_PC_Engine_-_TurboGrafx_16", "vb": "Nintendo_-_Virtual_Boy", "a26": "Atari_-_2600", "a52": "Atari_-_5200", "a78": "Atari_-_7800",
    "j64": "Atari_-_Jaguar", "lnx": "Atari_-_Lynx", "col": "Coleco_-_ColecoVision", "vec": "GCE_-_Vectrex", "ws": "Bandai_-_WonderSwan",
    "pkmn": "Nintendo_-_Pokemon_Mini", "sv": "Watara_-_Supervision", "int": "Mattel_-_Intellivision", "msx": "Microsoft_-_MSX",
    "ody2": "Magnavox_-_Odyssey2", "chf": "Fairchild_-_Channel_F", "c64": "Commodore_-_64", "vic20": "Commodore_-_VIC-20",
}
_ALIASES = {"sfc": "snes", "smc": "snes", "gen": "md", "smd": "md", "z64": "n64", "v64": "n64", "sg": "sg1000", "min": "pkmn", "wsc": "ws"}


class FileError(ValueError):
    """`code` é a chave da mensagem (`romfile.<code>`); `params`, os campos dela."""

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code, self.params = code, params


# ---------------------------------------------------------------- nome

def file_name(name: str) -> str:
    """Nome do jogo como nome de arquivo aceito em Linux, macOS e Windows. Levanta FileError se não sobra nada."""
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "_", name).strip(" ").rstrip(" .")
    if not n.strip("_. "):
        raise FileError("bad_name", name=name)
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])", n.split(".")[0]):
        n = "_" + n
    return n


def find_game(db: Optional[DB.Database], data: bytes, ext: str) -> Optional[DB.Match]:
    """Jogo da base pelo CRC32. Tenta também sem o cabeçalho de copiadora do SNES e o N64 na ordem de bytes do No-Intro (.z64)."""
    if db is None:
        return None
    key = _system_key(data, ext)
    sid = SYSTEMS[key][0] if key in SYSTEMS else 0
    hit = db.identify(sid, data)
    if hit is None and key == "snes" and len(data) % 1024 == 512:
        hit = db.identify(sid, data[512:])
    if hit is None and key == "n64" and len(data) % 4 == 0 and data[:4] in (b"\x37\x80\x40\x12", b"\x40\x12\x37\x80"):
        step = 2 if data[0] == 0x37 else 4
        out = bytearray(len(data))
        for i in range(step):
            out[i::step] = data[step - 1 - i::step]
        hit = db.identify(sid, bytes(out))
    return hit


def _system_key(data: bytes, ext: str) -> str:
    e = ext.lower().lstrip(".")
    return RH.detect_system(data) or _ALIASES.get(e, e)


@dataclass(frozen=True)
class RenamePlan:
    moves: tuple[tuple[Path, Path], ...]        # (de, para); a ROM é a primeira; vazio: já tem esse nome
    shared: bool = False                        # outra ROM usa o mesmo nome: capa e save ficam onde estão


def plan_rename(rom: Path, name: str) -> RenamePlan:
    """O que muda de nome: a ROM e o que a acompanha (capa, save e o relatório da leitura). Nunca por cima de um arquivo que existe."""
    if rom.suffix and name.lower().endswith(rom.suffix.lower()):
        name = name[:-len(rom.suffix)]
    stem = file_name(name)
    target = rom.with_name(stem + rom.suffix)
    if target.name == rom.name:
        return RenamePlan(())
    moves = [(rom, target)]
    around = [f for f in sorted(rom.parent.iterdir()) if f.is_file() and f.stem == rom.stem and f.name != rom.name]
    mine = [f for f in around if f.suffix.lower() in _COMPANIONS]
    shared = bool(mine) and any(f.suffix.lower() not in _COMPANIONS + (".txt",) for f in around)
    if not shared:
        moves += [(f, f.with_name(stem + f.suffix)) for f in mine]
    report = rom.with_name(rom.name + ".txt")
    if report.is_file():
        moves.append((report, target.with_name(target.name + ".txt")))
    for src, dst in moves:
        if dst.exists() and not dst.samefile(src):              # samefile: só maiúsculas mudaram, num sistema que não as diferencia
            raise FileError("exists", path=str(dst))
    return RenamePlan(tuple(moves), shared)


def rename(plan: RenamePlan) -> None:
    """Executa o plano; se um passo falha, desfaz os anteriores."""
    done: list[tuple[Path, Path]] = []
    try:
        for src, dst in plan.moves:
            os.rename(src, dst)
            done.append((src, dst))
    except OSError:
        for src, dst in reversed(done):
            os.rename(dst, src)
        raise


# ---------------------------------------------------------------- capa

def covers(rom: Path) -> list[Path]:
    """Capas que a ROM já tem ao lado (a primeira é a que vale)."""
    return [p for e in COVER_EXTS if (p := rom.with_name(rom.stem + e)).is_file()]


def image_ext(image: bytes) -> str:
    if image[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if image[:3] == b"\xff\xd8\xff":
        return ".jpg"
    raise FileError("bad_image")


def save_cover(rom: Path, image: bytes) -> Path:
    """Grava a imagem ao lado da ROM, com o nome dela. Troca a capa que houver: quem chama confirma antes."""
    out = rom.with_name(rom.stem + image_ext(image))
    out.write_bytes(image)
    for old in covers(rom):
        if not old.samefile(out):
            old.unlink()
    return out


_LANGS = re.compile(r" \([A-Z][a-z](?:-[A-Za-z]+)?(?:,[A-Z][a-z](?:-[A-Za-z]+)?)*\)")


def cover_names(name: str) -> list[str]:
    """Nomes a tentar, do exato ao mais geral: sem a revisão, sem os idiomas e só com a região. O libretro troca &*/:`<>?\\|" por _."""
    no_rev = re.sub(r" \((?:Rev [^)]*|v[0-9][^)]*)\)", "", name)
    no_lang = _LANGS.sub("", no_rev)
    region = re.match(r".*? \([^)]*\)", no_lang)
    names = [name, no_rev, no_lang] + ([region.group(0)] if region else [])
    return list(dict.fromkeys(re.sub(r'[&*/:`<>?\\|"]', "_", n) for n in names))


def cover_repos(data: bytes, ext: str, source: str = "") -> list[str]:
    """Repositórios de capas do sistema: pelo arquivo da base onde o jogo está, senão pelo conteúdo ou pela extensão."""
    key = source.rsplit(".", 1)[0].lower()
    key = _ALIASES.get(key, key)
    if key not in _REPOS:
        key = _system_key(data, ext)
    if key in ("gb", "gbc"):
        color = len(data) > 0x143 and data[0x143] & 0x80
        return [_REPOS[k] for k in (("gbc", "gb") if color else ("gb", "gbc"))]
    return [_REPOS[key]] if key in _REPOS else []


def cover_url(repo: str, name: str) -> str:
    return f"{COVER_BASE}{repo}/master/Named_Boxarts/{urllib.parse.quote(name, safe='')}.png"


def http_get(url: str) -> Optional[bytes]:
    """Conteúdo da URL, ou None se não existe (404). Outros erros sobem como OSError."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read(MAX_COVER + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise OSError(f"HTTP {e.code}") from e
    if len(data) > MAX_COVER:
        raise OSError(f"{url}: > {MAX_COVER} bytes")
    return data


def find_cover(repos: list[str], name: str, get: Callable[[str], Optional[bytes]] = http_get) -> Optional[tuple[str, bytes]]:
    """(URL, imagem PNG) da primeira capa achada, ou None."""
    for n in cover_names(name):
        for repo in repos:
            url = cover_url(repo, n)
            image = get(url)
            if image is not None and len(image) < 512 and image.endswith(b".png"):      # no repositório, um nome repetido é um atalho: um texto com o nome do outro
                url = cover_url(repo, image.decode("utf-8", "replace").rsplit("/", 1)[-1][:-4])
                image = get(url)
            if image is not None and image[:8] == b"\x89PNG\r\n\x1a\n":
                return url, image
    return None
