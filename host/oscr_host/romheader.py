# SPDX-License-Identifier: GPL-3.0-or-later
"""Cabeçalho de um arquivo de ROM: ver e mudar os campos (F-22, D325). Só no PC, sobre os bytes do arquivo; não fala com o dispositivo.

Sistemas: SNES, Mega Drive, GB/GBC, GBA, N64 e NES/Famicom (iNES e NES 2.0). O sistema é reconhecido pelo conteúdo, nunca pela extensão.
`write` devolve uma cópia: muda só os campos pedidos e recalcula os checksums que o console ou o emulador confere. No N64 não há o que
recalcular: o CRC1 e o CRC2 cobrem 1 MB a partir de $1000, fora do cabeçalho. Espelho de gui/shared/.../RomHeader.kt."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

SYSTEMS = ("snes", "nes", "md", "gba", "gb", "n64")


class HeaderError(ValueError):
    """`code` é a chave da mensagem (`romhdr.<code>`); `params`, os campos dela."""

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code, self.params = code, params


@dataclass(frozen=True)
class Field:
    key: str
    value: str
    choices: tuple[str, ...] = ()       # valores possíveis, quando a lista é fechada (na GUI vira lista suspensa)
    max_len: int = 0                    # texto: tamanho em bytes


@dataclass(frozen=True)
class Checksum:
    key: str                            # checksum, header ou global
    stored: int
    computed: Optional[int]             # None: o tamanho da ROM não permite calcular
    digits: int
    ok: bool


# ---------------------------------------------------------------- texto e números

def _text_get(b: bytes) -> str:
    """ASCII como está; o resto (Shift-JIS, bytes nulos no meio) como \\xNN, para nada se perder na ida e volta. O enchimento do fim sai."""
    return "".join(chr(c) if 0x20 <= c < 0x7F and c != 0x5C else f"\\x{c:02X}" for c in b.rstrip(b" \0"))


def _text_put(key: str, text: str, size: int, pad: int) -> bytes:
    out = bytearray()
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            digits = text[i + 2:i + 4]
            if text[i + 1:i + 2] != "x" or len(digits) != 2 or any(d not in "0123456789abcdefABCDEF" for d in digits):
                raise HeaderError("text_char", field=key)
            out.append(int(digits, 16))
            i += 4
            continue
        if not " " <= c <= "~":
            raise HeaderError("text_char", field=key)
        out.append(ord(c))
        i += 1
    if len(out) > size:
        raise HeaderError("text_long", field=key, max=size, n=len(out))
    return bytes(out) + bytes([pad]) * (size - len(out))


def _number(text: str) -> Optional[int]:
    """Decimal ou hexadecimal com 0x, só com algarismos ASCII."""
    t = text.strip()
    digits, base = (t[2:], 16) if t[:2] in ("0x", "0X") else (t, 10)
    allowed = "0123456789abcdefABCDEF" if base == 16 else "0123456789"
    return int(digits, base) if 0 < len(digits) <= 8 and all(c in allowed for c in digits) else None


def _int_put(key: str, text: str, limit: int) -> int:
    v = _number(text)
    if v is None or v > limit:
        raise HeaderError("bad_value", field=key, value=text, allowed=f"0-{limit}")
    return v


def _pick(key: str, text: str, choices) -> str:
    v = text.strip().lower()
    if v not in choices:
        raise HeaderError("bad_value", field=key, value=text, allowed=", ".join(choices))
    return v


# ---------------------------------------------------------------- campos simples (tabela por sistema)

@dataclass(frozen=True)
class _Spec:
    key: str
    kind: str                           # text, hex (um byte), int (um byte) ou size (código de um byte que vale um tamanho em KB)
    off: int                            # a partir da base do cabeçalho
    size: int = 1
    pad: int = 0x20
    sizes: tuple[tuple[int, int], ...] = ()         # (código, KB)

    def get(self, b: bytes, base: int) -> Field:
        at = base + self.off
        if self.kind == "text":
            return Field(self.key, _text_get(b[at:at + self.size]), (), self.size)
        if self.kind == "size":
            kb = next((k for c, k in self.sizes if c == b[at]), None)
            return Field(self.key, f"0x{b[at]:02X}" if kb is None else str(kb), tuple(str(k) for _c, k in self.sizes))
        return Field(self.key, f"0x{b[at]:02X}" if self.kind == "hex" else str(b[at]))

    def put(self, b: bytearray, base: int, text: str) -> None:
        at = base + self.off
        if self.kind == "text":
            b[at:at + self.size] = _text_put(self.key, text, self.size, self.pad)
        elif self.kind == "size":
            t = text.strip()
            v = _number(t)
            code = v if t[:2] in ("0x", "0X") else next((c for c, k in self.sizes if k == v), None)     # 0xNN: o código cru
            if code is None or code > 0xFF:
                raise HeaderError("bad_value", field=self.key, value=text, allowed=", ".join(str(k) for _c, k in self.sizes))
            b[at] = code
        else:
            b[at] = _int_put(self.key, text, 255)


_SNES = (
    _Spec("title", "text", 0x00, 21),
    _Spec("map", "hex", 0x15),
    _Spec("chipset", "hex", 0x16),
    _Spec("rom_kb", "size", 0x17, sizes=tuple((n, 1 << n) for n in range(5, 14))),
    _Spec("ram_kb", "size", 0x18, sizes=((0, 0),) + tuple((n, 1 << n) for n in range(1, 9))),
    _Spec("region", "hex", 0x19),
    _Spec("maker", "hex", 0x1A),
    _Spec("version", "int", 0x1B),
)
_MD = (
    _Spec("console", "text", 0x100, 16),
    _Spec("copyright", "text", 0x110, 16),
    _Spec("title_domestic", "text", 0x120, 48),
    _Spec("title_overseas", "text", 0x150, 48),
    _Spec("serial", "text", 0x180, 14),
    _Spec("devices", "text", 0x190, 16),
    _Spec("region", "text", 0x1F0, 3),
)
_GB = (
    _Spec("cgb", "hex", 0x143),
    _Spec("sgb", "hex", 0x146),
    _Spec("maker", "text", 0x144, 2, 0),
    _Spec("cart_type", "hex", 0x147),
    _Spec("rom_kb", "size", 0x148, sizes=tuple((n, 32 << n) for n in range(9))),
    _Spec("ram_kb", "size", 0x149, sizes=((0, 0), (1, 2), (2, 8), (3, 32), (5, 64), (4, 128))),
    _Spec("region", "hex", 0x14A),
    _Spec("version", "int", 0x14C),
)
_GBA = (
    _Spec("title", "text", 0xA0, 12, 0),
    _Spec("code", "text", 0xAC, 4),
    _Spec("maker", "text", 0xB0, 2),
    _Spec("version", "int", 0xBC),
)
_N64 = (
    _Spec("title", "text", 0x20, 20),
    _Spec("code", "text", 0x3B, 4),
    _Spec("version", "int", 0x3F),
)


# ---------------------------------------------------------------- SNES

def snes_valid(b: bytes, h: int) -> bool:
    if len(b) < h + 0x20:
        return False
    comp, chk = int.from_bytes(b[h + 0x1C:h + 0x1E], "little"), int.from_bytes(b[h + 0x1E:h + 0x20], "little")
    return comp ^ chk == 0xFFFF


def _snes_plausible(b: bytes, h: int) -> bool:
    """Cabeçalho com o checksum estragado: título em ASCII e byte de mapeamento conhecido."""
    return len(b) >= h + 0x20 and all(0x20 <= c < 0x7F for c in b[h:h + 21]) and b[h + 0x15] & 0xE0 == 0x20 and b[h + 0x15] & 0x0F in (0, 1, 2, 3, 5, 0xA)


def _snes_map_fits(b: bytes, h: int) -> bool:
    return b[h + 0x15] & 1 == (0 if h == 0x7FC0 else 1)         # LoROM em $7FC0; HiROM em $FFC0; ExHiROM em $40FFC0


def snes_base(b: bytes) -> Optional[int]:
    places = (0x40FFC0, 0x7FC0, 0xFFC0)
    valid = [h for h in places if snes_valid(b, h)]
    fits = [h for h in valid if _snes_map_fits(b, h)]
    if fits or valid:
        return (fits or valid)[0]
    return next((h for h in places if _snes_plausible(b, h) and _snes_map_fits(b, h)), None)


def snes_sum(b: bytes) -> Optional[int]:
    """Soma com o resto espelhado até a potência de 2, a conta que verify.py também usa; None se o resto não divide a parte maior."""
    n = len(b)
    p = 1 << (n.bit_length() - 1)
    rest = n - p
    if rest == 0:
        return sum(b) & 0xFFFF
    return None if p % rest else (sum(b[:p]) + sum(b[p:]) * (p // rest)) & 0xFFFF


# ---------------------------------------------------------------- Mega Drive

def md_sum(b: bytes, whole: bool = False) -> int:
    """Soma até o fim da ROM que o cabeçalho declara ($1A4), a faixa que o código de partida da Sega confere; fim inválido ou `whole`: o arquivo todo."""
    end = int.from_bytes(b[0x1A4:0x1A8], "big") + 1
    if whole or not 0x200 < end <= len(b):
        end = len(b)
    return ((sum(b[0x200:end:2]) << 8) + sum(b[0x201:end:2])) & 0xFFFF


def _md_sram_get(b: bytes) -> str:
    if b[0x1B0:0x1B2] != b"RA":
        return "none"
    return f"{int.from_bytes(b[0x1B4:0x1B8], 'big'):06X}-{int.from_bytes(b[0x1B8:0x1BC], 'big'):06X}"


def _md_sram_put(b: bytearray, text: str) -> None:
    t = text.strip()
    if t.lower() == "none":
        b[0x1B0:0x1BC] = b" " * 12
        return
    ends = [_number("0x" + p) for p in t.split("-")]
    if len(ends) != 2 or None in ends or ends[0] > ends[1] or ends[1] > 0xFFFFFF:
        raise HeaderError("bad_value", field="sram", value=text, allowed="none, 200001-203FFF")
    start, end = ends
    if t.upper() == _md_sram_get(b):
        return                                                  # a mesma faixa: não mexe no byte do tipo (pode ser EEPROM)
    kind = 0xE0 if start & 1 != end & 1 else 0xF8 if start & 1 else 0xF0        # com bateria: 16 bits, só ímpares, só pares
    b[0x1B0:0x1BC] = b"RA" + bytes([kind, 0x20]) + start.to_bytes(4, "big") + end.to_bytes(4, "big")


# ---------------------------------------------------------------- Game Boy

def _gb_title(b: bytes) -> _Spec:
    return _Spec("title", "text", 0x134, 15 if b[0x143] & 0x80 else 16, 0)      # no cartucho de Color o 16º byte é a marca CGB


def _gb_header_sum(b: bytes) -> int:
    return (-sum(b[0x134:0x14D]) - 25) & 0xFF


def _gb_global_sum(b: bytes) -> int:
    return (sum(b) - b[0x14E] - b[0x14F]) & 0xFFFF


# ---------------------------------------------------------------- N64: a ordem dos bytes do arquivo muda (.z64, .v64, .n64)
_N64_ORDERS = {bytes.fromhex("80371240"): 0, bytes.fromhex("37804012"): 1, bytes.fromhex("40123780"): 3}      # XOR no endereço


def _n64_reorder(head: bytes, xor: int) -> bytearray:
    return bytearray(head[i ^ xor] for i in range(len(head)))


# ---------------------------------------------------------------- NES / Famicom
_NES_MIRROR = ("horizontal", "vertical", "four")
_NES_TIMING = ("ntsc", "pal", "multi", "dendy")
_NES_FORMATS = ("ines", "nes2")
_NES_RAMS = {"prg_ram": (10, 0), "prg_nvram": (10, 4), "chr_ram": (11, 0), "chr_nvram": (11, 4)}
_NES_RAM_SIZES = ("0",) + tuple(str(64 << n) for n in range(1, 16))
_NES2_ONLY = ("submapper", "timing") + tuple(_NES_RAMS)
_NES_KEYS = ("format", "mapper", "submapper", "mirroring", "battery", "prg_kb", "chr_kb") + _NES2_ONLY[1:]


def _nes2(b: bytes) -> bool:
    return b[7] & 0x0C == 0x08


def _nes_old(b: bytes) -> bool:
    """iNES antigo, com lixo ("DiskDude!") nos bytes 7 a 15: só o byte 6 vale para o mapper."""
    return not _nes2(b) and (b[7] & 0x0C != 0 or any(b[12:16]))


def _nes_mapper(b: bytes) -> int:
    if _nes_old(b):
        return b[6] >> 4
    return (b[6] >> 4) | (b[7] & 0xF0) | ((b[8] & 0x0F) << 8 if _nes2(b) else 0)


def _nes_rom_bytes(b: bytes, lsb: int, shift: int, unit: int) -> int:
    msb = b[9] >> shift & 0x0F if _nes2(b) else 0
    if msb == 0x0F:                                             # forma de expoente do NES 2.0
        return (1 << min(b[lsb] >> 2, 40)) * ((b[lsb] & 3) * 2 + 1)
    return (msb << 8 | b[lsb]) * unit


def _nes_fields(b: bytes) -> list[Field]:
    out = [Field("format", "nes2" if _nes2(b) else "ines", _NES_FORMATS), Field("mapper", str(_nes_mapper(b)))]
    if _nes2(b):
        out.append(Field("submapper", str(b[8] >> 4)))
    out += [Field("mirroring", "four" if b[6] & 8 else _NES_MIRROR[b[6] & 1], _NES_MIRROR), Field("battery", str(b[6] >> 1 & 1), ("0", "1")),
            Field("prg_kb", _kb(_nes_rom_bytes(b, 4, 0, 16384))), Field("chr_kb", _kb(_nes_rom_bytes(b, 5, 4, 8192)))]
    if _nes2(b):
        out.append(Field("timing", _NES_TIMING[b[12] & 3], _NES_TIMING))
        for key, (at, shift) in _NES_RAMS.items():
            n = b[at] >> shift & 0x0F
            out.append(Field(key, str(64 << n if n else 0), _NES_RAM_SIZES))
    return out


def _kb(n: int) -> str:
    return str(n // 1024) if n % 1024 == 0 else f"{n} B"


def _nes_format(b: bytearray, value: str) -> None:
    want = _pick("format", value, _NES_FORMATS)
    if want == ("nes2" if _nes2(b) else "ines"):
        return
    if want == "nes2":
        # o iNES não diz a RAM e o emulador supõe 8 KB; no NES 2.0 zero quer dizer "não tem", então a suposição vai escrita
        ram, pal = (0x70 if b[6] & 2 else 0x07), b[9] & 1
        b[7] = b[7] & 0xF3 | 0x08
        b[8:16] = bytes([0, 0, ram, 0 if b[5] else 0x07, pal, 0, 0, 0])
        return
    if _nes_mapper(b) > 255:
        raise HeaderError("bad_value", field="mapper", value=str(_nes_mapper(b)), allowed="0-255")
    if b[9]:
        raise HeaderError("nes2_only", field="prg_kb" if b[9] & 0x0F else "chr_kb")
    pal = int(b[12] & 3 == 1)
    b[7] &= 0xF3
    b[8:16] = bytes([0, pal, 0, 0, 0, 0, 0, 0])


def _nes_put(b: bytearray, key: str, value: str) -> None:
    two = _nes2(b)
    if key in _NES2_ONLY and not two:
        raise HeaderError("nes2_only", field=key)
    if key == "mapper":
        m = _int_put(key, value, 4095 if two else 255)
        b[6], b[7] = b[6] & 0x0F | (m & 0x0F) << 4, b[7] & 0x0F | m & 0xF0
        if two:
            b[8] = b[8] & 0xF0 | m >> 8
    elif key == "submapper":
        b[8] = b[8] & 0x0F | _int_put(key, value, 15) << 4
    elif key == "mirroring":
        b[6] = b[6] & 0xF6 | {"horizontal": 0, "vertical": 1, "four": 8}[_pick(key, value, _NES_MIRROR)]
    elif key == "battery":
        b[6] = b[6] & 0xFD | int(_pick(key, value, ("0", "1"))) << 1
    elif key in ("prg_kb", "chr_kb"):
        lsb, shift, unit = (4, 0, 16) if key == "prg_kb" else (5, 4, 8)
        limit = (0xEFF if two else 0xFF) * unit
        kb = _int_put(key, value, limit)
        if kb % unit:
            raise HeaderError("bad_value", field=key, value=value, allowed=f"{unit} × N")
        n = kb // unit
        b[lsb] = n & 0xFF
        if two:
            b[9] = b[9] & (0xF0 if shift == 0 else 0x0F) | n >> 8 << shift
    elif key == "timing":
        b[12] = b[12] & 0xFC | _NES_TIMING.index(_pick(key, value, _NES_TIMING))
    else:
        at, shift = _NES_RAMS[key]
        n = _NES_RAM_SIZES.index(_pick(key, value, _NES_RAM_SIZES))
        b[at] = b[at] & (0xF0 if shift == 0 else 0x0F) | n << shift


def _nes_check_size(b: bytes, body: int) -> None:
    need = (512 if b[6] & 4 else 0) + _nes_rom_bytes(b, 4, 0, 16384) + _nes_rom_bytes(b, 5, 4, 8192)
    if need > body:
        raise HeaderError("nes_size", need=need, size=body)


# ---------------------------------------------------------------- entrada

_MIN = {"nes": 16, "n64": 0x1000, "gba": 0xC0, "gb": 0x150, "md": 0x200, "snes": 0x8000}


def detect_system(data: bytes) -> Optional[str]:
    """Sistema do arquivo pelas marcas do cabeçalho, ou None."""
    if data[:4] == b"NES\x1a" and len(data) >= 16:
        return "nes"
    if bytes(data[:4]) in _N64_ORDERS and len(data) >= _MIN["n64"]:
        return "n64"
    if len(data) >= _MIN["gba"] and data[4:8] == bytes([0x24, 0xFF, 0xAE, 0x51]) and data[0xB2] == 0x96:
        return "gba"
    if len(data) >= _MIN["md"] and b"SEGA" in data[0x100:0x105]:
        return "md"
    if len(data) >= _MIN["gb"] and data[0x104:0x108] == bytes([0xCE, 0xED, 0x66, 0x66]):
        return "gb"
    return "snes" if snes_base(data[_copier(data):]) is not None else None


def _copier(data: bytes) -> int:
    return 512 if len(data) % 1024 == 512 else 0                # cabeçalho de copiadora do SNES (.smc)


def _open(data: bytes, system: Optional[str]) -> tuple[str, int, int]:
    """(sistema, bytes antes da ROM, base do cabeçalho). `system` impõe o sistema: serve para o pirata sem a marca no lugar."""
    found = system or detect_system(data)
    if found is None:
        raise HeaderError("no_header")
    if found not in SYSTEMS:
        raise HeaderError("bad_system", system=found, systems=", ".join(SYSTEMS))
    skip = _copier(data) if found == "snes" else 0
    if len(data) - skip < _MIN[found]:
        raise HeaderError("no_header")
    if found == "nes" and data[:4] != b"NES\x1a" or found == "n64" and bytes(data[:4]) not in _N64_ORDERS:
        raise HeaderError("no_header")
    base = snes_base(data[skip:]) if found == "snes" else 0
    if base is None:
        raise HeaderError("no_header")
    return found, skip, base


_TABLES = {"snes": _SNES, "md": _MD, "gb": _GB, "gba": _GBA, "n64": _N64}


def _specs(system: str, b: bytes) -> tuple[_Spec, ...]:
    return ((_gb_title(b),) if system == "gb" else ()) + _TABLES[system]


def read(data: bytes, system: Optional[str] = None) -> tuple[str, list[Field]]:
    """(sistema, campos na ordem de exibição)."""
    system, skip, base = _open(data, system)
    if system == "nes":
        return system, _nes_fields(data[:16])
    b = _n64_reorder(data[:0x40], _N64_ORDERS[bytes(data[:4])]) if system == "n64" else data[skip:]
    out = [s.get(b, base) for s in _specs(system, b)]
    if system == "md":
        out.append(Field("sram", _md_sram_get(b)))
    return system, out


def checksums(data: bytes, system: Optional[str] = None) -> list[Checksum]:
    """Checksums do cabeçalho com o valor calculado. Lista vazia no NES (não tem) e no N64 (não depende do cabeçalho)."""
    system, skip, h = _open(data, system)
    b = data[skip:]
    if system == "snes":
        chk, total = int.from_bytes(b[h + 0x1E:h + 0x20], "little"), snes_sum(b)
        if total is not None and not snes_valid(b, h):         # o par gravado não soma 0x1FE: conta como se já estivesse certo
            total = snes_sum(b[:h + 0x1C] + b"\xff\xff\0\0" + b[h + 0x20:])
        return [Checksum("checksum", chk, total, 4, total == chk and snes_valid(b, h))]
    if system == "md":
        return [_sum("checksum", int.from_bytes(b[0x18E:0x190], "big"), md_sum(b), 4)]
    if system == "gb":
        return [_sum("header", b[0x14D], _gb_header_sum(b), 2), _sum("global", int.from_bytes(b[0x14E:0x150], "big"), _gb_global_sum(b), 4)]
    if system == "gba":
        return [_sum("header", b[0xBD], (-(sum(b[0xA0:0xBD]) + 0x19)) & 0xFF, 2)]
    return []


def _sum(key: str, stored: int, computed: int, digits: int) -> Checksum:
    return Checksum(key, stored, computed, digits, stored == computed)


def write(data: bytes, changes: dict[str, str], system: Optional[str] = None) -> bytes:
    """Cópia de `data` com os campos de `changes` trocados e os checksums refeitos. Sem mudanças, só refaz os checksums."""
    system, skip, base = _open(data, system)
    keys = _NES_KEYS if system == "nes" else tuple(s.key for s in _specs(system, data[skip:])) + (("sram",) if system == "md" else ())
    for k in changes:
        if k not in keys:
            raise HeaderError("unknown_field", field=k, fields=", ".join(keys))
    if system == "nes":
        head = bytearray(data[:16])
        if changes and _nes_old(head):
            head[7:16] = bytes(9)
        if "format" in changes:
            _nes_format(head, changes["format"])
        for k in keys:
            if k in changes and k != "format":
                _nes_put(head, k, changes[k])
        if "prg_kb" in changes or "chr_kb" in changes:
            _nes_check_size(head, len(data) - 16)
        return bytes(head) + data[16:]
    if system == "n64":
        xor = _N64_ORDERS[bytes(data[:4])]
        head = _n64_reorder(data[:0x40], xor)
        _apply(head, 0, _N64, changes)
        return bytes(_n64_reorder(head, xor)) + data[0x40:]
    b = bytearray(data[skip:])
    if system == "gb" and "cgb" in changes:                     # antes do título: a marca CGB muda o tamanho dele
        _apply(b, 0, _GB[:1], changes)
        changes = {k: v for k, v in changes.items() if k != "cgb"}
    _apply(b, base, _specs(system, b), changes)
    if system == "md" and "sram" in changes:
        _md_sram_put(b, changes["sram"])
    if system == "snes" and "map" in changes and not _snes_map_fits(b, base):
        raise HeaderError("map_position", value=changes["map"].strip())
    _fix(b, system, base)
    return data[:skip] + bytes(b)


def _apply(b: bytearray, base: int, specs: tuple[_Spec, ...], changes: dict[str, str]) -> None:
    for s in specs:
        if s.key in changes:
            s.put(b, base, changes[s.key])


def _fix(b: bytearray, system: str, h: int) -> None:
    if system == "snes":
        b[h + 0x1C:h + 0x20] = b"\xff\xff\0\0"
        total = snes_sum(b)
        if total is None:
            raise HeaderError("checksum_size", size=len(b))
        b[h + 0x1C:h + 0x20] = (total ^ 0xFFFF).to_bytes(2, "little") + total.to_bytes(2, "little")
    elif system == "md":
        b[0x18E:0x190] = md_sum(b).to_bytes(2, "big")
    elif system == "gb":
        b[0x14D] = _gb_header_sum(b)
        b[0x14E:0x150] = _gb_global_sum(b).to_bytes(2, "big")
    elif system == "gba":
        b[0xBD] = (-(sum(b[0xA0:0xBD]) + 0x19)) & 0xFF
