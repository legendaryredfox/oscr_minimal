# SPDX-License-Identifier: GPL-3.0-or-later
"""NPower GB Memory Module (F-20, D250): sistema 34, menu e mapeamento no PC (formato do FlashGBX) e o comando gbmem-erase.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_gbmem.cpp."""
from __future__ import annotations

import pathlib
import re
import struct
import zlib

from oscr_host import gbmem as GBM
from oscr_host import protocol as P
from oscr_host.cli import cmd_info
from oscr_host.cli.parser import build_parser
from oscr_host.planned import PLANNED

ROOT = pathlib.Path(__file__).parents[2]


def _game(title: str, code: int, cgb: bool = False, fill: int = 0x11) -> bytes:
    size = 32768 << code
    g = bytearray([fill]) * size
    g[0x134:0x134 + len(title)] = title.encode()
    g[0x143] = 0x80 if cgb else 0
    g[0x148] = code
    return bytes(g)


def _rom(entries: list[tuple[str, int, int, bool]]) -> bytes:
    """Menu "NP M-MENU MENU" no bloco 0 e os jogos nos blocos dados: (título, bloco, código de tamanho, cgb)."""
    rom = bytearray([0xFF]) * GBM.ROM_BYTES
    rom[0x134:0x134 + 14] = b"NP M-MENU MENU"
    for i, (title, blk, code, cgb) in enumerate(entries):
        g = _game(title, code, cgb, 0x20 + i)
        rom[blk * GBM.BLOCK:blk * GBM.BLOCK + len(g)] = g
        f_size = max(1, len(g) // GBM.BLOCK)
        e = struct.pack("<BBBHH12s44s", i, blk, 0, f_size, 0, b"DMG-XXXJ", title.encode("shift_jis"))
        rom[0x1C000 + i * 0x200:0x1C000 + i * 0x200 + len(e)] = e
    return bytes(rom)


def test_id_e_opcoes():
    assert P.SYSTEMS["gbmem"] == (34, ".gb") and P.SYSTEM_BY_ID[34] == "gbmem"
    assert cmd_info.SYSTEM_OPTIONS["gbmem"] == ["mapper"]
    assert "gbmem" not in {k for k, _ in PLANNED}
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_menu_lista_e_extrai():
    rom = _rom([("TETRIS", 1, 2, False), ("ZELDA DX", 2, 3, True)])
    assert GBM.menu_kind(rom) == "NP M-MENU MENU"
    g = GBM.parse_menu(rom)
    assert [x.title for x in g] == ["TETRIS", "ZELDA DX"]
    assert [x.index for x in g] == [1, 2]
    assert g[0].offset == GBM.BLOCK and g[0].size == 131072
    assert g[1].offset == 2 * GBM.BLOCK and g[1].size == 262144 and g[1].cgb
    d = GBM.extract(rom, g[1])
    assert len(d) == 262144 and d[0x134:0x13C] == b"ZELDA DX"
    assert g[1].crc32 == f"{zlib.crc32(d) & 0xFFFFFFFF:08X}" and all(x.complete for x in g)


def test_tamanho_pelo_cabecalho_menor_que_o_bloco():
    rom = _rom([("SMALL", 1, 0, False)])                 # 32 KB num bloco de 128 KB
    g = GBM.parse_menu(rom)
    assert g[0].size == 32768


def test_sem_menu_um_jogo_e_apagada():
    rom = bytearray(_game("POKEMON", 5)) + bytearray(GBM.ROM_BYTES - 1048576)
    g = GBM.parse_menu(bytes(rom))
    assert GBM.menu_kind(bytes(rom)) is None and len(g) == 1 and g[0].index == 0 and g[0].size == 1048576 and g[0].title == "POKEMON"
    blank = bytes([0xFF]) * GBM.ROM_BYTES
    assert GBM.is_blank(blank) and GBM.parse_menu(blank) == [] and not GBM.is_blank(bytes(rom))


def test_mapeamento():
    m = bytearray([0xFF]) * 128
    assert GBM.parse_map(bytes(m)) == {"blank": True, "num_games": 0}
    params = bytes.fromhex("A80000") + bytes.fromhex("010203") + bytes.fromhex("040506") + b"\xff" * 15
    body = struct.pack("<24sHH12s44s18s8sH8s6sH", params, 8, 0, b"DMG-AAAJ", "テスト".encode("shift_jis"), b"28/11/202612:00:00", b"KIOSK001", 3, b"\x12\x34" * 4, b"\0" * 6, 0)
    m[:len(body)] = body
    r = GBM.parse_map(bytes(m))
    assert r["num_games"] == 2 and r["title"] == "テスト" and r["kiosk_id"] == "KIOSK001" and r["write_count"] == 3 and r["cart_id"] == "1234123412341234"
    assert GBM.parse_map(b"\0" * 10) is None


def test_cli():
    a = build_parser().parse_args(["dump", "-s", "gbmem", "--split", "-o", "x"])
    assert a.split and a.mapper == 0
    e = build_parser().parse_args(["gbmem-erase", "--yes"])
    assert e.yes and e.system == "gbmem" and e.begin_timeout >= 90 and not e.no_backup


def test_constantes_iguais_ao_firmware():
    h = (ROOT / "firmware/oscr/include/dumper/GbMemCore.h").read_text()
    assert re.search(r"kFlashId = 0xC289\b", h) and re.search(r"kMapBytes = 128\b", h)
    assert re.search(r"SYS_GBMEM = 34\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert GBM.FLASH_ID == 0xC289 and GBM.ROM_BYTES == 32768 + 62 * 16384
