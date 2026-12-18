# SPDX-License-Identifier: GPL-3.0-or-later
"""PC Engine / TurboGrafx-16 (F-20, D267): sistema 40 no protocolo, na CLI e fora da lista de planejados; as mudanças no núcleo PCEngine.cpp.
As regras puras do firmware estão em firmware/oscr/pc-tests/test_pce.cpp."""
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
CORE = ROOT / "firmware/oscr/src/cores/PCEngine.cpp"
PCE_H = ROOT / "firmware/oscr/include/dumper/PceCore.h"


def test_id_e_extensao():
    assert P.SYSTEMS["pce"] == (40, ".pce")
    assert P.SYSTEM_BY_ID[40] == "pce"
    ids = [v[0] for v in P.SYSTEMS.values()]
    assert len(ids) == len(set(ids))


def test_saiu_dos_planejados():
    assert "pce" not in {k for k, _ in PLANNED}
    assert "pce" not in NEEDS_3V3


def test_opcoes():
    assert cmd_info.SYSTEM_OPTIONS["pce"] == ["mapper", "prg", "ram"]
    a = build_parser().parse_args(["dump", "-s", "pce", "--mapper", "1"])
    assert a.system == "pce" and a.mapper == 1 and not a.prg     # TurboChip, tamanho pelo núcleo
    a = build_parser().parse_args(["save-read", "-s", "pce", "--mapper", "3", "--ram", "2"])
    assert a.mapper == 3 and a.ram == 2                           # banco 4 do Tennokoe Bank


def test_id_igual_ao_do_firmware():
    assert re.search(r"SYS_PCE = 40\b", (ROOT / "firmware/oscr/src/dumper/oscr_proto.h").read_text())


def test_tamanho_forcado_corrigido_e_sem_matchcrc():
    """O upstream invertia o teste (`romSize == 0`): sem tamanho forçado não detectava nem lia nada (D267)."""
    core = CORE.read_text()
    corpo = core[core.index("void readROM()"):core.index("#ifdef HAS_FLASH\n  void flash_mode()")]
    assert "bool forcedSize = (romSize != 0);" in corpo
    i = corpo.index("bool forcedSize = (romSize != 0);")
    assert "# if OSCR_DUMPER" in corpo[:i]
    j = corpo.index("OSCR::Databases::Standard::matchCRC();")
    assert "# if !OSCR_DUMPER" in corpo[j - 200:j]
    assert "void setMode(uint8_t m)" in core


def test_regras_iguais_as_do_nucleo():
    """Tamanho forçado, bancos e tamanhos detectados de PceCore.h batem com o núcleo."""
    core = CORE.read_text()
    h = PCE_H.read_text()
    assert re.search(r"#define FORCED_SIZE 1024\b", core) and "kForcedKb = 1024" in h
    assert "if (tennokoe_bank_index < 3)" in core and "kBankCount = 4" in h     # bancos 0 a 3
    assert "fileSize != 2 * 1024UL" in core and "kBankBytes = 2048UL" in h
    corpo = core[core.index("void detect_rom_size()"):core.index("void read_bank_ROM(")]
    det = sorted({int(x) for x in re.findall(r"romSize = (\d+);", corpo)})
    tab = sorted(int(x) for x in re.search(r"kTab\[\] = \{ ([\d, ]+) \}", h).group(1).split(","))
    assert det == tab == [16, 32, 128, 256, 384, 512, 768, 1024, 2560]
    # a ordem dos modos é a do enum do núcleo
    enum = core[core.index("enum class Mode"):core.index("};", core.index("enum class Mode"))]
    assert enum.index("HuCard,") < enum.index("TurboChip,") < enum.index("Flash,")
    assert "kModeHuCard = 0" in h and "kModeTurboChip = 1" in h


def test_base_pce_embutida():
    recs = json.loads((ROOT / "database/oscr/json/pce.json").read_text())["records"]
    assert len(recs) > 400


def test_split_pce():
    """HuCard repro (D305): múltiplo de 8 KB até 1 MB, as regras de `writeSizeOk` em PceCore.h."""
    img = RI.split_pce(bytes(384 * 1024))
    assert (img.prg_kb, img.chr_kb, len(img.body)) == (384, 0, 384 * 1024) and RI.chip_code("pce-flash", img) == 1
    for n in (0, 512, 256 * 1024 + 512, 1024 * 1024 + 8192):
        with pytest.raises(RI.ImageError):
            RI.split_pce(bytes(n))
    h = PCE_H.read_text()
    assert "bytes % 8192UL == 0 && bytes <= 1048576UL" in h and (RI.PCE_STEP, RI.PCE_MAX_BYTES) == (8192, 1048576)


def test_rom_write_simulado(tmp_path, capsys):
    f = tmp_path / "jogo.pce"
    f.write_bytes(bytes(range(256)) * 1024)
    assert main(["--simulate", "--json", "rom-write", "-s", "mock", "-i", str(f), "--chip", "pce-flash", "--yes"]) == 0
    o = json.loads(capsys.readouterr().out)
    assert o["ok"] and o["chip"] == "pce-flash" and (o["prg_kb"], o["bytes"]) == (256, 262144)
    assert main(["--simulate", "--json", "rom-write", "-s", "pce", "-i", str(f), "--chip", "acan-flash", "--yes"]) == 64
    capsys.readouterr()
    assert begin_timeout_for("pce", "pce-flash") == FLASH_BEGIN_TIMEOUT


def test_conferencia_le_1_mb_e_compara_o_comeco():
    """A detecção pelo espelhamento pode dar menos que o arquivo gravado: a leitura de volta é sempre a de 1024 KB forçados."""
    rom = bytes(range(256)) * 1024

    class Cliente:
        def dump_rom(self, system, flags, progress, mapper, prg, chr_):
            assert (mapper, prg, chr_) == (0, 1024, 0)
            return types.SimpleNamespace(data=self.lido)

    c = Cliente()
    c.lido = rom * 4
    v = RI.verify_written(c, 40, "pce-flash", RI.split_pce(rom))
    assert v.ok and v.read_bytes == len(rom)
    c.lido = rom[:1000] + b"\xff" + rom[1001:] + rom * 3
    v = RI.verify_written(c, 40, "pce-flash", RI.split_pce(rom))
    assert not v.ok and v.first_diff == 1000


def test_flash_do_nucleo_com_espera_limitada():
    """O `flash` do OSCR repartido no fork: identificar e apagar antes do primeiro ACK; nenhuma espera sem limite no build do dumper."""
    core = CORE.read_text()
    corpo = core[core.index("bool flash_wait_status(uint8_t expected, uint32_t ms)"):]
    assert "millis() - t0 > ms" in corpo
    for trecho in ("uint32_t flash_identify()", "bool flash_erase()", "flash_wait_status(0xFF, kFlashEraseMs)", "flash_wait_status(b, kFlashProgramMs)"):
        assert trecho in corpo
    d = (ROOT / "firmware/oscr/src/dumper/Dumper.cpp").read_text()
    prep = d[d.index("uint16_t pceFlashPrepare("):d.index("void pceRead(")]
    assert prep.index("flash_identify()") < prep.index("size > chip") < prep.index("flash_erase()")
