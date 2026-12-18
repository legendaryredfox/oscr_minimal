# SPDX-License-Identifier: GPL-3.0-or-later
"""Bandai WonderSwan (F-20, D268): sistema 41 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo WonderSwan.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_ws.cpp."""
from __future__ import annotations

import json
import pathlib
import re
import types

import pytest

from oscr_host import protocol as P
from oscr_host import romimage as RI
from oscr_host.cli import cmd_info, main
from oscr_host.cli.cmd_rom import FLASH_BEGIN_TIMEOUT, begin_timeout_for
from oscr_host.cli.parser import build_parser
from oscr_host.planned import NEEDS_3V3, PLANNED

ROOT = pathlib.Path(__file__).parents[2]
CORE = ROOT / "firmware/oscr/src/cores/WonderSwan.cpp"
HDR = ROOT / "firmware/oscr/include/cores/WonderSwan.h"
WSCORE = ROOT / "firmware/oscr/include/dumper/WsCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["ws"] == (41, ".ws")
    assert P.SYSTEM_BY_ID[41] == "ws"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "ws" not in {k for k, _ in PLANNED}
    assert "ws" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["ws"] == ["prg"]
    a = build_parser().parse_args(["dump", "-s", "ws"])
    assert a.system == "ws" and not a.prg                     # sem --prg: o cabeçalho diz o tamanho
    a = build_parser().parse_args(["dump", "-s", "ws", "--prg", "2048"])
    assert a.prg == 2048


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_WS = 41\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())
    assert re.search(r"^wonderswan = true", (ROOT / "firmware/oscr/user.ini").read_text(), re.M)


def test_clk_no_pe5():
    """O slot SNES do HW5 tem o PE5 (pino 33), não o PE3: o fork usa o OPTION_WS_ADAPTER_V2 do HW5 legado (D268)."""
    h = HDR.read_text()
    assert "#   if defined(OPTION_WS_ADAPTER_V2) || OSCR_DUMPER" in h
    assert "#     define WS_CLK_BIT 5" in h


def test_mudancas_no_nucleo():
    core = CORE.read_text()
    corpo = core[core.index("void cartOn()"):core.index("void cartOff()")]
    assert "if (t >= 31) OSCR::UI::fatalError(FS(OSCR::Strings::Errors::TimedOut));" in corpo   # o laço do upstream não termina sem cartucho
    for alvo in ("OSCR::Databases::Basic::matchCRC();", "if (OSCR::Databases::Basic::matchMapper(OSCR::Storage::Shared::buffer[6]))"):
        i = core.index(alvo)
        assert "# if !OSCR_DUMPER" in core[i - 300:i], alvo
    for fn, prox in (("void writeSRAM()", "void readEEPROM()"), ("void writeEEPROM()", "bool canWriteWitchOS()")):
        corpo = core[core.index(fn):core.index(prox)]
        assert "# if OSCR_DUMPER" in corpo and "    cartOn();" in corpo and "    cartOff();" in corpo, fn   # o upstream gravava com os pinos soltos
    corpo = core[core.index("void writeEEPROM()"):core.index("bool canWriteWitchOS()")]
    assert "if (++tries > 300) OSCR::UI::fatalError(FS(OSCR::Strings::Errors::TimedOut));" in corpo
    assert corpo.index("return;") < corpo.index("OSCR::UI::printSync(FS(OSCR::Strings::Status::Verifying));")   # a conferência relê o arquivo: é do PC


def test_tamanhos_iguais_aos_do_nucleo():
    """A tabela de WsCore.h é o `switch (romSize)` do `getCartInfo` (casos comentados de fora)."""
    core = CORE.read_text()
    corpo = core[core.index("switch (romSize)"):core.index("switch (sramSize)")]
    nucleo = {int(b, 16): int(m) for b, m in re.findall(r"^\s*case (0x0[0-9]):\s*cartSize = 131072 \* (\d+);", corpo, re.M)}
    assert nucleo == {1: 2, 2: 4, 3: 8, 4: 16, 6: 32, 8: 64, 9: 128}
    h = WSCORE.read_text()
    meu = {int(b, 16): int(m) for b, m in re.findall(r"case (0x0[0-9]): return 131072UL \* (\d+);", h)}
    assert meu == nucleo


def test_saves_do_nucleo():
    """Os tamanhos de save (Kbit) do `switch (sramSize)`: SRAM 64 a 4096, EEPROM 1, 8 e 16; bytes = Kbit << 7."""
    core = CORE.read_text()
    corpo = core[core.index("switch (sramSize)"):core.index("if (saveType == 2)")]
    pares = re.findall(r"saveType = (\d);\s*sramSize = (\d+);", corpo)
    assert {(int(t), int(k)) for t, k in pares} == {(0, 0), (1, 64), (1, 256), (1, 1024), (1, 2048), (1, 4096), (2, 1), (2, 16), (2, 8)}
    assert "uint32_t bank_size = (sramSize << 7);" in core and "uint32_t eepromSize = (sramSize << 7);" in core


def test_base_de_jogos():
    recs = json.loads((ROOT / "database/oscr/json/ws.json").read_text())["records"]
    assert len(recs) > 400 and all(re.fullmatch(r"[0-9A-F]{8}", r["crc32"]) for r in recs)


# ---------------------------------------------------------------- sistema do WonderWitch (D306)
FBIN = bytes((i * 7 + i // 251) & 0xFF for i in range(384 * 128))


def nucleo(fbin: bytes) -> bytes:
    """O banco que o laço do `writeWitchOS` do OSCR deixa na flash apagada, palavra a palavra, copiado do C++."""
    flash = bytearray(b"\xff" * 65536)
    for i in range(0, len(fbin), 128):
        key, buf = 0xFF, fbin[i:i + 128]
        for j in range(0, len(buf), 2):
            pd = (buf[j] ^ key) | ((buf[j + 1] ^ buf[j]) << 8)
            key = buf[j + 1]
            flash[i + j:i + j + 2] = pd.to_bytes(2, "little")
    flash[0xFFF0:0xFFF8] = bytes((0xEA, 0, 0, 0, 0xE0, 0)) + ((len(fbin) >> 7) & 0xFFFF).to_bytes(2, "little")
    return bytes(flash)


def test_split_ww():
    for f in (FBIN, FBIN[:128], FBIN[:1002], bytes(65520)):
        img = RI.split_ww(f)
        assert img.body == f and img.rom == nucleo(f) and RI.ww_encode(RI.ww_decode(f)) == f
    for n in (0, 126, 129, 65522, 65536):
        with pytest.raises(RI.ImageError):
            RI.split_ww(bytes(n))
    h, core = WSCORE.read_text(), CORE.read_text()
    assert "kWitchMaxBytes = 65520;" in h and "bytes >= 128 && bytes % 2 == 0 && bytes <= kWitchMaxBytes" in h and RI.WW_MAX_BYTES == 65520
    launch = re.findall(r"0x([0-9A-F]{2}),", core[core.index("wwLaunchCode[] = {"):core.index("};", core.index("wwLaunchCode[] = {"))])
    assert bytes(int(x, 16) for x in launch)[:6] == RI.WW_LAUNCH


def test_backup_volta_a_ser_gravavel():
    """O backup (128 KB: o sistema e a BIOS) e um dump inteiro (512 KB) servem de entrada e dão o mesmo .fbin; um dump de outro jogo é recusado."""
    bios = bytes(range(256)) * 256
    for dump in (nucleo(FBIN) + bios, bytes(6 * 65536) + nucleo(FBIN) + bios):
        assert RI.split_ww(dump).body == FBIN
    with pytest.raises(RI.ImageError):
        RI.split_ww(bytes(range(256)) * 512)
    assert RI.backup_params("ww-os") == (0, 128, 0) and "ww-os" in RI.BACKUP_CHIPS


def test_conferencia_do_banco_inteiro():
    img = RI.split_ww(FBIN)
    lido = nucleo(FBIN) + bytes(65536)

    class Cliente:
        def dump_rom(self, system, flags, progress, mapper, prg, chr_):
            assert (mapper, prg, chr_) == (0, 128, 0)
            return types.SimpleNamespace(data=lido)

    assert RI.verify_written(Cliente(), 41, "ww-os", img).ok
    lido = lido[:0xFFF6] + b"\x00" + lido[0xFFF7:]          # o número de blocos errado também reprova
    v = RI.verify_written(Cliente(), 41, "ww-os", img)
    assert not v.ok and v.first_diff == 0xFFF6


def test_rom_write_simulado(tmp_path, capsys):
    f = tmp_path / "sistema.fbin"
    f.write_bytes(FBIN)
    assert main(["--simulate", "--json", "rom-write", "-s", "mock", "-i", str(f), "--chip", "ww-os", "--yes", "--backup-dir", str(tmp_path)]) == 0
    o = json.loads(capsys.readouterr().out)
    assert o["ok"] and o["chip"] == "ww-os" and o["bytes"] == len(FBIN)
    assert main(["--simulate", "--json", "rom-write", "-s", "ws", "-i", str(f), "--chip", "pce-flash", "--yes"]) == 64
    capsys.readouterr()
    assert begin_timeout_for("ws", "ww-os") == FLASH_BEGIN_TIMEOUT


def test_gravacao_do_nucleo_com_espera_limitada():
    core = CORE.read_text()
    assert core.count("millis() - t0 > kWitchProgramMs") == 1 and core.count("millis() - t0 > kWitchEraseMs") == 1
    ab = core[core.index("static void abortWitchOS()"):core.index("void writeWitchOS()")]
    assert ab.index("0x9090") < ab.index("cartOff();") < ab.index("OSCR::UI::error(")       # sai do modo rápido antes do erro
    corpo = core[core.index("void writeWitchOS()"):core.index("fastProgramWitchFlash(uint32_t addr")]
    assert corpo.count("abortWitchOS();") == 3
    d = (ROOT / "firmware/oscr/src/dumper/Dumper.cpp").read_text()
    assert "if (wsWitch && WS::eraseWitchOS()) rc = 0;" in d
