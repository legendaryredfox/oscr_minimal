# SPDX-License-Identifier: GPL-3.0-or-later
"""NPower GB Memory Module (F-20, D250): o que o PC faz com a ROM de 1 MB e o mapeamento de 128 bytes que o firmware lê.

O OSCR só lê e grava os dois chips; a lista de jogos, a extração de cada jogo e a leitura do mapeamento são do PC. O formato do menu e do mapeamento
segue o `GBMemory.py` do FlashGBX (Lesserkuma, GPL-3.0, `ParseMapData`): entradas de menu a partir de 0x1C000 (ou 0x10010 no menu de 256 Mbit),
deslocamento e tamanho de cada jogo em blocos de 128 KB. Código puro, testado em host/tests/test_gbmem.py."""
from __future__ import annotations

import struct
import zlib
from dataclasses import asdict, dataclass

SID = 34
MAPPER_ROM, MAPPER_MAP = 0, 1
ROM_BYTES = 1048576
MAP_BYTES = 128
BLOCK = 128 * 1024
FLASH_ID = 0xC289

# título do cabeçalho (0x134) do menu -> (deslocamento da 1ª entrada, passo, codificação do título). FlashGBX: o "GBMEM-MENU MMSA" cai no
# primeiro ramo (entradas de 0x200 em 0x1C000), com título em UTF-8.
MENUS = {
    "NP M-MENU MENU": (0x1C000, 0x200, "shift_jis"),
    "GBMEM-MENU MMSA": (0x1C000, 0x200, "utf-8"),
    "DMG MULTI MENU": (0x1C000, 0x800, "shift_jis"),
    "GBMEM-MENU 256M": (0x10010, 0x160, "utf-8"),
}
_ENTRY = struct.Struct("<BBBHH12s44s")          # menu_index, f_offset, b_offset, f_size, b_size, game_code, title
_MAP = struct.Struct("<24sHH12s44s18s8sH8s6sH")  # mapper_params, f_size, b_size, game_code, title, timestamp, kiosk_id, write_count, cart_id, padding, unknown


@dataclass
class Game:
    index: int          # 1 = primeiro jogo do menu (o menu é o 0, como no "C1" do `switchGame` do OSCR)
    title: str
    game_code: str
    offset: int
    size: int
    crc32: str
    cgb: bool
    complete: bool      # a ROM lida contém o jogo inteiro

    def to_dict(self) -> dict:
        return asdict(self)


def header_title(rom: bytes, base: int = 0) -> str:
    """Título do cabeçalho do GB: o começo imprimível de 0x134-0x143 (o resto é 0x00 no cartucho e 0xFF na flash apagada)."""
    raw = rom[base + 0x134:base + 0x144]
    n = next((i for i, b in enumerate(raw) if not 0x20 <= b < 0x7F), len(raw))
    return raw[:n].decode("ascii").strip()


def is_blank(data: bytes) -> bool:
    """O "Blankcheck" do OSCR, feito no PC sobre a leitura: tudo 0xFF."""
    return len(data) > 0 and data.count(0xFF) == len(data)


def _dec(b: bytes, enc: str) -> str:
    return b.split(b"\0")[0].rstrip(b"\xff").decode(enc, "ignore").strip()


def _size_from_header(rom: bytes, off: int, size: int) -> int:
    if off + 0x149 > len(rom):
        return size
    code = rom[off + 0x148]
    return min(size, 32768 << code) if code <= 8 else size


def menu_kind(rom: bytes) -> str | None:
    t = header_title(rom)
    return t if t in MENUS else None


def parse_menu(rom: bytes) -> list[Game]:
    """Jogos do menu do módulo. Sem menu (módulo com um jogo só de 1 MB) devolve o próprio jogo como índice 0; ROM apagada devolve []."""
    if is_blank(rom) or len(rom) < 0x150:
        return []
    kind = menu_kind(rom)
    if kind is None:
        size = _size_from_header(rom, 0, len(rom))
        d = rom[:size]
        return [Game(0, header_title(rom), "", 0, size, f"{zlib.crc32(d) & 0xFFFFFFFF:08X}", bool(rom[0x143] & 0x80), len(rom) >= size)]
    first, step, enc = MENUS[kind]
    out: list[Game] = []
    for i in range(8):
        pos = first + i * step
        if pos + _ENTRY.size > len(rom):
            break
        idx, f_off, _b_off, f_size, _b_size, code, title = _ENTRY.unpack_from(rom, pos)
        if idx == 0xFF or f_size in (0, 0xFFFF) or f_off == 0xFF:
            continue
        off, size = f_off * BLOCK, f_size * BLOCK
        size = _size_from_header(rom, off, size)
        end = min(off + size, len(rom))
        d = rom[off:end]
        cgb = off + 0x143 < len(rom) and bool(rom[off + 0x143] & 0x80)
        out.append(Game(i + 1, _dec(title, enc) or header_title(rom, off), _dec(code, "ascii"), off, size,
                        f"{zlib.crc32(d) & 0xFFFFFFFF:08X}", cgb, off + size <= len(rom)))
    return out


def extract(rom: bytes, g: Game) -> bytes:
    return rom[g.offset:g.offset + g.size]


def parse_map(m: bytes) -> dict | None:
    """O mapeamento escondido de 128 bytes: título, código, data e quiosque da gravação, contador de gravações e número de jogos."""
    if len(m) < _MAP.size:
        return None
    if m.count(0xFF) == len(m):
        return {"blank": True, "num_games": 0}
    params, f_size, b_size, code, title, stamp, kiosk, writes, cart_id, _pad, _unk = _MAP.unpack_from(m)
    n = sum(1 for i in range(1, 8) if params[i * 3:i * 3 + 3] != b"\xff\xff\xff")
    return {"blank": False, "num_games": n, "title": _dec(title, "shift_jis"), "game_code": _dec(code, "ascii"), "timestamp": _dec(stamp, "ascii"),
            "kiosk_id": _dec(kiosk, "ascii"), "write_count": writes, "cart_id": cart_id.hex().upper(), "mapper_params": params.hex().upper(),
            "rom_blocks": f_size, "sram_blocks": b_size}
