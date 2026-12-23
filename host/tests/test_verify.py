# SPDX-License-Identifier: GPL-3.0-or-later
import random

from oscr_host import protocol as P
from oscr_host.verify import eeprom_is_4k, gba_save_hint, verify_rom


def _rom(n, seed=1):
    random.seed(seed)
    return bytearray(random.randrange(256) for _ in range(n))


def test_mega_drive_ok_e_mismatch():
    d = _rom(0x40000)
    d[0x100:0x104] = b"SEGA"
    total = sum(int.from_bytes(d[i:i + 2], "big") for i in range(0x200, len(d), 2)) & 0xFFFF
    d[0x18E:0x190] = total.to_bytes(2, "big")
    assert verify_rom(4, bytes(d)).status == "ok"
    d[0x300] ^= 0x01
    c = verify_rom(4, bytes(d))
    assert c.status == "mismatch" and "NÃO confere" in str(c)


def test_mega_drive_flash_maior_que_o_jogo():
    """Repro lido inteiro: depois do fim declarado sobra $FF, que o console não soma. Um erro dentro do jogo continua sendo acusado."""
    d = _rom(0x40000)
    d[0x100:0x105] = b" SEGA"
    d[0x1A4:0x1A8] = (len(d) - 1).to_bytes(4, "big")
    d[0x18E:0x190] = (sum(int.from_bytes(d[i:i + 2], "big") for i in range(0x200, len(d), 2)) & 0xFFFF).to_bytes(2, "big")
    big = bytes(d) + b"\xff" * 0x3FE00
    assert verify_rom(4, big).status == "ok"
    assert verify_rom(4, big[:0x301] + bytes([big[0x301] ^ 1]) + big[0x302:]).status == "mismatch"
    d[0x1A4:0x1A8] = (0xFFFF).to_bytes(4, "big")                # fim declarado errado, soma do arquivo todo certa
    d[0x18E:0x190] = (sum(int.from_bytes(d[i:i + 2], "big") for i in range(0x200, len(d), 2)) & 0xFFFF).to_bytes(2, "big")
    assert verify_rom(4, bytes(d)).status == "ok"


def test_gba_complemento_do_cabecalho():
    d = _rom(0x1000, 2)
    d[4:8] = bytes([0x24, 0xFF, 0xAE, 0x51])
    d[0xBD] = (-(sum(d[0xA0:0xBD]) + 0x19)) & 0xFF
    assert verify_rom(5, bytes(d)).status == "ok"
    d[0xA2] ^= 0xFF
    assert verify_rom(5, bytes(d)).status == "mismatch"


def _snes(n, pos):
    d = _rom(n, 3)
    d[pos + 0x1C:pos + 0x20] = bytes([0xFF, 0xFF, 0x00, 0x00])
    total = sum(d) & 0xFFFF
    d[pos + 0x1E:pos + 0x20] = total.to_bytes(2, "little")
    d[pos + 0x1C:pos + 0x1E] = (total ^ 0xFFFF).to_bytes(2, "little")
    return d


def test_snes_lorom_e_hirom_potencia_de_2():
    assert verify_rom(1, bytes(_snes(0x80000, 0x7FC0))).status == "ok"
    assert verify_rom(1, bytes(_snes(0x100000, 0xFFC0))).status == "ok"
    d = _snes(0x80000, 0x7FC0); d[0x1000] ^= 1
    assert verify_rom(1, bytes(d)).status == "mismatch"


def test_snes_tamanho_nao_potencia_de_2():
    # 1,5 MB: 1 MB + 512 KB espelhado até 2 MB
    n = 0x180000
    d = _rom(n, 4); pos = 0xFFC0
    d[pos + 0x1C:pos + 0x20] = bytes([0xFF, 0xFF, 0, 0])
    total = (sum(d[:0x100000]) + sum(d[0x100000:]) * 2) & 0xFFFF
    d[pos + 0x1E:pos + 0x20] = total.to_bytes(2, "little"); d[pos + 0x1C:pos + 0x1E] = (total ^ 0xFFFF).to_bytes(2, "little")
    assert verify_rom(1, bytes(d)).status == "ok"


def test_snes_exhirom():
    """Só o cabeçalho de $40FFC0 vale; 6 MB: os 2 MB do fim contam duas vezes."""
    d = bytearray(random.Random(7).randbytes(0x600000)); pos = 0x40FFC0
    d[pos + 0x15] = 0x35
    d[pos + 0x1C:pos + 0x20] = bytes([0xFF, 0xFF, 0, 0])
    total = (sum(d[:0x400000]) + sum(d[0x400000:]) * 2) & 0xFFFF
    d[pos + 0x1E:pos + 0x20] = total.to_bytes(2, "little"); d[pos + 0x1C:pos + 0x1E] = (total ^ 0xFFFF).to_bytes(2, "little")
    assert verify_rom(1, bytes(d)).status == "ok"
    d[0x500000] ^= 1
    assert verify_rom(1, bytes(d)).status == "mismatch"


def test_sem_cabecalho_ou_sistema_sem_checksum():
    assert verify_rom(1, bytes(_rom(0x80000, 5))).status == "na"
    assert verify_rom(2, bytes(_rom(0x8000, 6))).status == "na"
    assert verify_rom(4, b"\x00" * 100).status == "na"
    assert verify_rom(255, P.mock_data()).status == "na"


def test_gba_tipo_de_save_pela_rom():
    d = bytearray(_rom(0x4000, 3))
    assert gba_save_hint(bytes(d)) is None
    d[0x1000:0x1000 + 12] = b"FLASH1M_V103"
    assert gba_save_hint(bytes(d)) == (5, "Flash 128 KB", "FLASH1M_V103")
    d[0x1000:0x1000 + 12] = b"\x00" * 12
    d[0x2000:0x2000 + 12] = b"FLASH512_V13"
    assert gba_save_hint(bytes(d))[0] == 4
    d[0x2000:0x2000 + 12] = b"\x00" * 12
    d[0x3000:0x3000 + 11] = b"EEPROM_V124"
    assert gba_save_hint(bytes(d))[0] == 2
    d[0x3000:0x3000 + 11] = b"SRAM_V113\x00\x00"
    assert gba_save_hint(bytes(d)) == (3, "SRAM 32 KB", "SRAM_V113")


def test_eeprom_4k_lida_como_8k_repete():
    blk = bytes(_rom(512, 4))
    assert eeprom_is_4k(blk * 16)
    assert not eeprom_is_4k(bytes(_rom(8192, 5)))
    assert not eeprom_is_4k(blk)


def test_gb_checksum_do_cabecalho():
    from oscr_host.verify import verify_rom

    rom = bytearray(0x8000)
    rom[0x104:0x108] = bytes([0xCE, 0xED, 0x66, 0x66])
    rom[0x134:0x13B] = b"TESTE  "
    x = 0
    for b in rom[0x134:0x14D]:
        x = (x - b - 1) & 0xFF
    rom[0x14D] = x
    assert verify_rom(6, bytes(rom)).status == "ok"
    rom[0x14D] ^= 1
    assert verify_rom(6, bytes(rom)).status == "mismatch"
    assert verify_rom(6, b"\x00" * 0x200).status == "na"                  # sem o logo: não é um cabeçalho de GB


def test_h8_status_do_detect_que_pede_aviso():
    from oscr_host.verify import detect_suspect

    assert [s for s in range(6) if detect_suspect(s)] == [1, 3, 4]       # 2 (sem DETECT) e 5 (índice do GB Smart) não avisam


def test_h8_dump_avisa_quando_o_detect_nao_reconhece(tmp_path, capsys, monkeypatch):
    """Cartucho de SNES no slot e leitura de Mega Drive (relato de 2026-12-01): o DETECT antes da leitura dá status 4 e a CLI avisa."""
    import json
    from oscr_host.cli import main
    from oscr_host.client import Client

    real = Client.detect

    def fake(self, system, chip=0, prg_kb=0, chr_kb=0):
        r = real(self, system, chip, prg_kb, chr_kb)
        return {**r, "status": 4}
    monkeypatch.setattr(Client, "detect", fake)
    assert main(["--simulate", "--json", "dump", "-s", "mock", "-o", str(tmp_path / "a")]) == 0
    o = json.loads(capsys.readouterr().out)
    assert o["ok"] and o["detect_status"] == 4
    assert main(["--simulate", "--lang", "en", "dump", "-s", "mock", "-o", str(tmp_path / "t")]) == 0
    out = capsys.readouterr()
    assert "the mock DETECT answered" in out.out + out.err
    monkeypatch.setattr(Client, "detect", real)
    assert main(["--simulate", "--json", "dump", "-s", "mock", "-o", str(tmp_path / "b")]) == 0
    assert "detect_status" not in json.loads(capsys.readouterr().out)
