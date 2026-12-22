# SPDX-License-Identifier: GPL-3.0-or-later
"""rom-header (F-22, D325): ver e editar o cabeçalho de um arquivo de ROM. As ROMs são sintéticas; os CRC32 de VETORES são os mesmos de
RomHeaderTest.kt, então as duas implementações têm que gerar os mesmos bytes."""
import json
import zlib

import pytest

from oscr_host import cli
from oscr_host import romheader as RH
from oscr_host.cli.messages import CATALOG
from oscr_host.verify import verify_rom


def fill(n: int) -> bytearray:
    return bytearray((i * 7 + (i >> 8)) & 0xFF for i in range(n))


def put(b: bytearray, at: int, data: bytes) -> None:
    b[at:at + len(data)] = data


def snes(size: int = 0x20000, base: int = 0x7FC0, mode: int = 0x20) -> bytes:
    b = fill(size)
    put(b, base, b"JOGO DE TESTE".ljust(21) + bytes([mode, 0x02, 7, 3, 1, 0x33, 0]) + b"\xff\xff\0\0")
    return RH.write(bytes(b), {}, "snes")


def md() -> bytes:
    b = fill(0x4000)
    put(b, 0x100, b"SEGA MEGA DRIVE ".ljust(16) + b"(C)TEST 2026.DEC" + b"JOGO".ljust(48) + b"GAME".ljust(48) + b"GM 00000000-00" + b"\0\0" + b"J".ljust(16))
    put(b, 0x1A0, bytes.fromhex("0000000000003FFF00FF000000FFFFFF") + b" " * 64 + b"JUE".ljust(16))
    return RH.write(bytes(b), {}, "md")


def gb(cgb: int = 0) -> bytes:
    b = fill(0x8000)
    put(b, 0x104, bytes([0xCE, 0xED, 0x66, 0x66]))
    put(b, 0x134, b"TESTE".ljust(15, b"\0") + bytes([cgb]) + b"01" + bytes([0, 0x13, 0, 3, 1, 0x33, 0]))
    return RH.write(bytes(b), {}, "gb")


def gba() -> bytes:
    b = fill(0x1000)
    put(b, 4, bytes([0x24, 0xFF, 0xAE, 0x51]))
    put(b, 0xA0, b"TESTE".ljust(12, b"\0") + b"ABCE01" + b"\x96" + bytes(9) + b"\0")
    return RH.write(bytes(b), {}, "gba")


def n64(xor: int = 0) -> bytes:
    b = fill(0x2000)
    put(b, 0, bytes.fromhex("80371240"))
    put(b, 0x20, b"TESTE".ljust(20))
    put(b, 0x3B, b"NTEE\x00")
    return bytes(b[i ^ xor] for i in range(len(b)))


def nes(b6: int = 0x10, b7: int = 0, tail: bytes = bytes(8), prg: int = 2, chr_: int = 1) -> bytes:
    return b"NES\x1a" + bytes([prg, chr_, b6, b7]) + tail + bytes(fill(prg * 16384 + chr_ * 8192))


def campos(data: bytes, system=None) -> dict:
    return {f.key: f.value for f in RH.read(data, system)[1]}


VETORES = {
    "snes": (snes, {"title": "NOVO \\x82\\xA0", "ram_kb": "8", "version": "2"}, "B24C246C"),
    "snes_hirom": (lambda: snes(0x30000, 0xFFC0, 0x31), {"region": "0x02", "rom_kb": "0x0C"}, "5C3C87D9"),
    "snes_smc": (lambda: bytes(512) + snes(), {"title": "COPIADORA"}, "A9A30582"),
    "md": (md, {"title_overseas": "NEW GAME", "region": "E", "sram": "200001-203FFF"}, "7CA687C5"),
    "gb": (gb, {"title": "SEIS", "cgb": "0x80", "ram_kb": "128"}, "7A4861C4"),
    "gba": (gba, {"title": "NOVO", "code": "XYZP", "version": "1"}, "7429A8C4"),
    "n64": (n64, {"title": "NOVO", "code": "NABP", "version": "3"}, "300E215B"),
    "n64_v64": (lambda: n64(1), {"title": "NOVO", "code": "NABP", "version": "3"}, "55061577"),
    "n64_n64": (lambda: n64(3), {"title": "NOVO", "code": "NABP", "version": "3"}, "C3FA231A"),
    "nes": (nes, {"mapper": "66", "mirroring": "vertical", "battery": "1"}, "D6A55D11"),
    "nes2": (nes, {"format": "nes2", "mapper": "355", "submapper": "2", "timing": "pal", "prg_nvram": "8192"}, "2E3312F5"),
}


@pytest.mark.parametrize("nome", VETORES)
def test_edicao_muda_so_o_pedido(nome):
    make, changes, crc = VETORES[nome]
    data = make()
    out = RH.write(data, changes)
    assert len(out) == len(data) and f"{zlib.crc32(out):08X}" == crc
    before, after = campos(data), campos(out)
    for k, v in changes.items():
        assert after[k] == {"rom_kb": "4096"}.get(k, v)
    if "format" not in changes:                                 # trocar o formato do NES acrescenta campos
        assert {k: v for k, v in after.items() if k not in changes} == {k: v for k, v in before.items() if k not in changes}
    assert all(c.ok for c in RH.checksums(out))


@pytest.mark.parametrize("nome", VETORES)
def test_gravar_os_mesmos_valores_nao_muda_nada(nome):
    data = VETORES[nome][0]()
    assert RH.write(data, campos(data)) == data and RH.write(data, {}) == data


def test_sistema_pelo_conteudo():
    assert [RH.detect_system(d) for d in (snes(), md(), gb(), gba(), n64(), n64(1), n64(3), nes())] == ["snes", "md", "gb", "gba", "n64", "n64", "n64", "nes"]
    assert RH.detect_system(bytes(0x20000)) is None and RH.detect_system(b"") is None


@pytest.mark.parametrize("make,system", [(snes, 1), (md, 4), (gb, 6), (gba, 5)])
def test_checksum_igual_ao_da_leitura(make, system):
    """O checksum refeito tem que passar na conferência que o `dump` já fazia (verify.py)."""
    assert verify_rom(system, RH.write(make(), {"version": "4"} if make is not md else {"serial": "GM X"})).status == "ok"


def test_snes_com_checksum_estragado_e_consertado():
    b = bytearray(snes())
    put(b, 0x7FDC, b"\x12\x34\x56\x78")
    assert RH.detect_system(bytes(b)) == "snes" and not RH.checksums(bytes(b))[0].ok
    assert RH.write(bytes(b), {}) == snes()


def test_snes_exhirom_usa_o_cabecalho_do_fim():
    b = bytearray(0x600000)
    put(b, 0x40FFC0, b"EXHIROM".ljust(21) + bytes([0x35, 0, 13, 0, 1, 0x33, 0]) + b"\xff\xff\0\0")
    out = RH.write(bytes(b), {"title": "OUTRO"})
    assert out[0x40FFC0:0x40FFC5] == b"OUTRO" and RH.checksums(out)[0].ok


def test_snes_recusas():
    with pytest.raises(RH.HeaderError) as e:
        RH.write(snes(), {"map": "0x21"})
    assert e.value.code == "map_position"
    assert campos(RH.write(snes(), {"map": "0x30"}))["map"] == "0x30"           # só a velocidade: pode
    b = bytearray(0x38000)                                                      # 128 + 96 KB: o resto não divide a parte maior
    put(b, 0x7FC0, b"X".ljust(21) + bytes([0x20, 0, 8, 0, 1, 0, 0]) + b"\xff\xff\0\0")
    with pytest.raises(RH.HeaderError) as e:
        RH.write(bytes(b), {"version": "1"})
    assert e.value.code == "checksum_size"


def test_md_soma_ate_o_fim_declarado_e_pirata_sem_marca():
    grande = md() + b"\xff" * 0x4000                            # arquivo completado: o jogo confere só até $1A4
    assert RH.checksums(grande)[0].ok
    b = bytearray(md())
    put(b, 0x100, b"PIRATA".ljust(16))
    assert RH.detect_system(bytes(b)) is None
    assert campos(bytes(b), "md")["console"] == "PIRATA"


def test_md_sram():
    assert campos(md())["sram"] == "none"
    for faixa, tipo in (("200001-203FFF", 0xF8), ("200000-203FFE", 0xF0), ("200000-20FFFF", 0xE0)):
        out = RH.write(md(), {"sram": faixa})
        assert out[0x1B0:0x1B4] == b"RA" + bytes([tipo, 0x20]) and campos(out)["sram"] == faixa
        assert RH.write(out, {"sram": "none"}) == md()
    b = bytearray(RH.write(md(), {"sram": "200001-203FFF"}))
    b[0x1B2] = 0xE8                                             # EEPROM: repetir a faixa não troca o tipo
    assert RH.write(bytes(b), {"sram": "200001-203fff"})[0x1B2] == 0xE8
    for ruim in ("", "200001", "203FFF-200001", "xyz-1", "0-1000000"):
        with pytest.raises(RH.HeaderError):
            RH.write(md(), {"sram": ruim})


def test_gb_titulo_menor_no_color():
    assert RH.write(gb(), {"title": "A" * 16})[0x134:0x144] == b"A" * 16
    with pytest.raises(RH.HeaderError) as e:
        RH.write(gb(0x80), {"title": "A" * 16})
    assert e.value.code == "text_long" and e.value.params == {"field": "title", "max": 15, "n": 16}
    out = RH.write(gb(), {"title": "B" * 15, "cgb": "0xC0"})
    assert out[0x134:0x144] == b"B" * 15 + b"\xc0"


def test_texto():
    for ruim in ("ação", "a\\", "\\xZZ", "a\\n", "\t"):
        with pytest.raises(RH.HeaderError) as e:
            RH.write(gba(), {"title": ruim})
        assert e.value.code == "text_char"
    out = RH.write(gba(), {"title": "A\\x5CB\\xff"})
    assert out[0xA0:0xAC] == b"A\\B\xff" + bytes(8) and campos(out)["title"] == "A\\x5CB\\xFF"


@pytest.mark.parametrize("campo,valor", [("version", "256"), ("version", "-1"), ("version", "x"), ("version", "\u0663"), ("region", "0x100"), ("ram_kb", "3"), ("ram_kb", "0x1FF")])
def test_valor_invalido(campo, valor):
    with pytest.raises(RH.HeaderError) as e:
        RH.write(snes(), {campo: valor})
    assert e.value.code == "bad_value" and e.value.params["field"] == campo


def test_nes_formato_vai_e_volta():
    two = RH.write(nes(), {"format": "nes2"})
    c = campos(two)
    assert c["format"] == "nes2" and c["prg_ram"] == "8192" and c["prg_nvram"] == "0" and c["chr_ram"] == "0"     # a suposição do iNES vai escrita
    assert campos(RH.write(nes(0x12, chr_=0), {"format": "nes2"}))["prg_nvram"] == "8192"
    assert campos(RH.write(nes(0x12, chr_=0), {"format": "nes2"}))["chr_ram"] == "8192"
    assert RH.write(two, {"format": "ines"}) == nes()
    with pytest.raises(RH.HeaderError) as e:
        RH.write(RH.write(two, {"mapper": "300"}), {"format": "ines"})
    assert e.value.code == "bad_value"
    with pytest.raises(RH.HeaderError) as e:
        RH.write(nes(), {"submapper": "1"})
    assert e.value.code == "nes2_only"


def test_nes_cabecalho_antigo_com_lixo():
    old = nes(0x10, 0x44, b"iskDude!")
    assert campos(old)["mapper"] == "1"                         # o "D" do byte 7 não é mapper
    out = RH.write(old, {"battery": "1"})
    assert out[6:16] == bytes([0x12]) + bytes(9) and campos(out)["mapper"] == "1"
    assert RH.write(old, {}) == old


def test_nes_tamanhos():
    assert campos(RH.write(nes(), {"prg_kb": "16"}))["prg_kb"] == "16"
    with pytest.raises(RH.HeaderError) as e:
        RH.write(nes(), {"prg_kb": "64"})
    assert e.value.code == "nes_size"
    with pytest.raises(RH.HeaderError) as e:
        RH.write(nes(), {"prg_kb": "20"})
    assert e.value.code == "bad_value"
    assert campos(nes(tail=b"\0\x0f" + bytes(6), b7=0x08, prg=0x34 >> 2 << 2 | 1))["prg_kb"] == "24"      # expoente: 2^13 × 3


def test_todo_campo_tem_nome_nos_idiomas():
    keys = {f.key for make, ch, _ in VETORES.values() for f in RH.read(RH.write(make(), ch))[1]}
    assert not [k for k in keys if "romhdr.f." + k not in CATALOG]


def _run(capsys, *argv):
    code = cli.main(["--json", "rom-header", *map(str, argv)])
    return code, json.loads(capsys.readouterr().out)


def test_comando(tmp_path, capsys):
    src = tmp_path / "jogo.gba"
    src.write_bytes(gba())
    code, r = _run(capsys, "-i", src)
    assert code == 0 and r["system"] == "gba" and r["fields"]["title"] == "TESTE" and r["checksums"][0]["ok"] and "output" not in r
    assert list(tmp_path.iterdir()) == [src]                    # só mostrar não grava nada
    code, r = _run(capsys, "-i", src, "--field", "title=A=B", "--field", "version=2")
    out = tmp_path / "jogo_header.gba"
    assert code == 0 and r["output"] == str(out) and r["changed"] == ["title", "version"] and r["fields"]["title"] == "A=B"
    assert r["crc32"] == f"{zlib.crc32(out.read_bytes()):08X}" and src.read_bytes() == gba()
    code, r = _run(capsys, "-i", src, "-o", src, "--field", "version=2")
    assert code == 64 and r["error"]["reason"] == "same_file" and src.read_bytes() == gba()


def test_comando_erros(tmp_path, capsys):
    src = tmp_path / "x.bin"
    src.write_bytes(bytes(0x9000))
    code, r = _run(capsys, "-i", src)
    assert code == 1 and r["error"]["kind"] == "bad_header" and r["error"]["reason"] == "no_header"
    src.write_bytes(gba())
    for extra, reason in ((["--field", "version"], "syntax"), (["--field", "nada=1"], "unknown_field"), (["--field", "version=999"], "bad_value")):
        code, r = _run(capsys, "-i", src, *extra)
        assert code == 64 and r["error"]["kind"] == "usage" and r["error"]["reason"] == reason
    assert list(tmp_path.iterdir()) == [src]


def test_comando_so_com_saida_refaz_o_checksum(tmp_path, capsys):
    b = bytearray(gba()); b[0xBD] ^= 0xFF
    src = tmp_path / "ruim.gba"; src.write_bytes(bytes(b))
    code, r = _run(capsys, "-i", src)
    assert code == 0 and not r["checksums"][0]["ok"]
    code, r = _run(capsys, "-i", src, "-o", tmp_path / "bom.gba")
    assert code == 0 and r["checksums"][0]["ok"] and r["changed"] == [] and (tmp_path / "bom.gba").read_bytes() == gba()
