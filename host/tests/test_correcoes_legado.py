# SPDX-License-Identifier: GPL-3.0-or-later
"""Correções do OSCR legado (sanni/cartreader) trazidas para os núcleos do fork (D314). Cada teste recorta do núcleo o trecho mudado, compila no PC
e o roda contra um modelo do cartucho; nada disto rodou em hardware."""
from __future__ import annotations

import pathlib
import shutil
import subprocess

import pytest

from oscr_host import atari as A

CORES = pathlib.Path(__file__).parents[2] / "firmware/oscr/src/cores"
BASE = "#include <cstdint>\n#include <cstdio>\n#include <cstring>\n#include <string>\n#include <vector>\nusing std::size_t;\n"


def bloco(txt: str, ini: str, depois: str = "") -> str:
    """Do texto `ini` (procurado depois de `depois`) até a chave que fecha o primeiro bloco."""
    i = txt.index(ini, txt.index(depois) if depois else 0)
    k = txt.index("{", i)
    n = 0
    for j in range(k, len(txt)):
        n += {"{": 1, "}": -1}.get(txt[j], 0)
        if n == 0:
            return txt[i:j + 1]
    raise AssertionError(ini)


def roda(tmp_path, src: str) -> list[str]:
    cxx = shutil.which("g++")
    if cxx is None:
        pytest.skip("sem g++")
    (tmp_path / "t.cpp").write_text(BASE + src)
    subprocess.run([cxx, "-std=c++17", "-O1", "-o", str(tmp_path / "t"), str(tmp_path / "t.cpp")], check=True)
    return subprocess.run([str(tmp_path / "t")], check=True, capture_output=True, text=True).stdout.split()


def mmc1_src(nes: str) -> str:
    corpo = nes[nes.index("    case 1:\n    case 155:\n", nes.index("  void readCHR(bool readrom)")):]
    corpo = corpo[corpo.index("banks ="):corpo.index("break;")]
    return """
static uint8_t ctrl, chr0, chr1, sh, n; static int errado;
void poe(uint16_t a, uint8_t v) { if (a < 0xA000) ctrl = v; else if (a < 0xC000) chr0 = v; else if (a < 0xE000) chr1 = v; }
void write_prg_byte(uint16_t a, uint8_t d) { if (d & 0x80) { sh = n = 0; ctrl |= 0x0C; return; } sh |= (d & 1) << n; if (++n == 5) { poe(a, sh); sh = n = 0; } }
void write_reg_byte(uint16_t a, uint8_t d) { write_prg_byte(a, d); }
static int lido;
void dumpBankCHR(size_t de, size_t ate) { for (size_t a = de; a < ate; a += 0x1000) { int b = (ctrl & 0x10) ? (a ? chr1 : chr0) : (chr0 & 0x1E) + (a ? 1 : 0); if (b != lido++) errado++; } }
""" + bloco(nes, "  void write_mmc1_byte(uint16_t address, uint8_t data)") + """
void le(int NES_CHR) { uint16_t banks; """ + corpo.replace("OSCR::Util::power<2>(NES_CHR)", "1 << NES_CHR") + """ }
int main() { for (int c = 1; c <= 5; c++) for (int sobra = 0; sobra < 32; sobra++) { ctrl = sobra; chr0 = 3; chr1 = 5; sh = n = lido = 0; le(c); if (lido != 1 << c) errado++; } printf("%d\\n", errado); }
"""


def test_mmc1_chr_em_qualquer_modo_inicial(tmp_path):
    assert roda(tmp_path, mmc1_src((CORES / "NES.cpp").read_text())) == ["0"]


def test_mapper_206_de_32_kb_acerta_os_dois_bancos(tmp_path):
    trecho = bloco((CORES / "NES.cpp").read_text(), "        if ((NES_MAPPER == 206) && (NES_PRG == 1))")
    assert roda(tmp_path, """
static uint8_t sel, reg[8]; static int base, NES_MAPPER = 206, NES_PRG = 1;
void write_prg_byte(uint16_t a, uint8_t d) { if (a & 1) reg[sel & 7] = d; else sel = d; }
void dumpBankPRG(size_t de, size_t ate, int) { for (size_t a = de; a < ate; a += 0x2000) printf("%d\\n", a < 0x2000 ? reg[6] : a < 0x4000 ? reg[7] : int(a >> 13)); }
int main() { memset(reg, 3, 8); """ + trecho + " }\n") == ["0", "1", "2", "3"]


def test_sa1_regrava_os_16_primeiros_bytes_do_ultimo_ao_primeiro(tmp_path):
    txt = (CORES / "SNES.cpp").read_text()
    i = txt.index("      uint8_t firstBytes[16]")
    trecho = txt[i:txt.index("# if defined(ENABLE_CLOCKGEN)", i)]
    out = roda(tmp_path, """
static uint8_t mem[0x40000], dado[0x40000], bloco_; static size_t pos; static std::vector<uint16_t> fim;
namespace OSCR { namespace Storage { namespace Shared { uint8_t buffer[512]; void fill() { memcpy(buffer, dado + pos, 512); pos += 512; } } } }
void writeBank(uint8_t, uint16_t a, uint8_t v) { if (a == 0x2224) { bloco_ = v; fim.clear(); } else if (a >= 0x6000) { mem[bloco_ * 0x2000 + a - 0x6000] = v; fim.push_back(a); } }
int main() { for (size_t i = 0; i < sizeof dado; i++) dado[i] = uint8_t(i * 7 + (i >> 9)); uint8_t lastBlock = 4;
""" + trecho + """
  printf("%d\\n%d\\n", memcmp(mem, dado, 0x8000), int(pos)); for (auto a : fim) printf("%x\\n", a); }
""")
    assert out[:2] == ["0", str(0x8000)] and out[2:] == [f"{0x6000 + c:x}" for c in range(15, -1, -1)]


def test_atari_7800_ordem_dos_segmentos(tmp_path):
    txt = (CORES / "Atari7800.cpp").read_text()
    sw = bloco(txt, "    switch (", "  void readROM()")
    sw = "    switch (mapper)" + sw[sw.index("\n"):]
    casos = [(1, 0), (1, 128), (1, 256), (8, 0), (8, 32), (8, 48), (8, 64), (8, 128), (8, 144), (2, 0), (7, 32), (7, 128)]
    src = """
static uint32_t romSize; static int banco;
void setHalt(int) {} void bankSwitch(uint16_t) {}
void writeData(uint16_t, uint8_t d) { banco = d; }
void readSegment(uint16_t de, uint32_t ate) { printf(de == 0x8000 && ate == 0xC000 ? "b%d:" : "%.0d%x:", de == 0x8000 && ate == 0xC000 ? banco : 0, de); printf("%u ", unsigned((ate - de) >> 10)); }
void readSupergame(uint8_t endbank = 7);
""".replace('printf(de == 0x8000 && ate == 0xC000 ? "b%d:" : "%.0d%x:", de == 0x8000 && ate == 0xC000 ? banco : 0, de);', 'if (de == 0x8000 && ate == 0xC000) printf("b%d:", banco); else printf("%x:", de);')
    src += "\n".join(bloco(txt, f) for f in ("  void readSegmentBank(", "  void readStandard()", "  void readSupergame("))
    src += "\nvoid le(int mapper, uint32_t kb) { romSize = kb;\n" + sw + '\n  printf("| "); }\nint main() { ' + "".join(f"le({m}, {k}); " for m, k in casos) + "}\n"
    grupos = [g.split() for g in " ".join(roda(tmp_path, src)).split("|")[:-1]]
    for (m, k), g in zip(casos, grupos, strict=True):
        assert sum(int(x.split(":")[1]) for x in g) == A.a7800_kb(m, k), (m, k, g)
    por = dict(zip(casos, ([x.split(":")[0] for x in g] for g in grupos)))
    assert por[8, 32] == ["b0", "c000"] and por[8, 48] == ["4000", "b0", "c000"] and por[8, 64] == ["4000", "b0", "b1", "c000"]
    assert por[8, 128] == ["4000", *(f"b{i}" for i in range(6)), "c000"] and por[8, 144] == por[8, 0] == ["4000", *(f"b{i}" for i in range(7)), "c000"]
    assert por[1, 256] == [*(f"b{i}" for i in range(15)), "c000"] and por[1, 128] == por[1, 0] == [*(f"b{i}" for i in range(7)), "c000"]


def test_mega_drive_true_galactic_mission():
    md = (CORES / "MegaDrive.cpp").read_text()
    b = bloco(md, "    if (cartSize == 0x100000)")
    assert "case 0x4581:" in b and b.index("case 0x4581:") < b.index("cartSize = 0x400000;", b.index("case 0x4581:")) < b.index("chksum = 0x0694;")
