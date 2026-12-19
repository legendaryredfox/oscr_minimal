// SPDX-License-Identifier: GPL-3.0-or-later
// Núcleo da gravação de flash de cartucho de Mega Drive: tabela de chips, escolha do conjunto de comandos, apagar por layout e programar,
// tudo com limite de tempo. Não inclui nada do Arduino: o barramento e a origem dos dados entram como parâmetros de template, para os
// testes do PC (pc-tests/test_mdflash.cpp) rodarem ESTE código contra um modelo de chip. No Mega, `MdFlash.cpp` liga o barramento às
// funções do OSCR (`MD::writeFlash`, `MD::readFlash`, `MD::dataOut`, `MD::dataIn`).
//
// Origem dos algoritmos: firmware 1.1 do md_rewriter (MD.c, flashid.c), já testado lá contra o mesmo tipo de modelo.
// Os dois chips que o OSCR já gravava (MX29F1610 e S29GL064N) continuam sendo gravados pelas funções do OSCR (`write29F1610`, `write29GL`);
// este núcleo só os identifica. Todos os outros chips usam o código daqui.
//
// Barramento (`B`), endereços em PALAVRAS de 16 bits:
//   void out();                       // dados como saída
//   void in();                        // dados como entrada
//   void w(uint32_t a, uint16_t d);   // um ciclo de escrita (dados já como saída)
//   uint16_t r(uint32_t a);           // um ciclo de leitura (dados já como entrada)
//   uint32_t ms();                    // relógio em ms
//   void wait_ms(uint32_t n);
// Origem dos dados (`S`):
//   uint8_t const * block(size_t & n);   // próximo trecho do arquivo (até 512 bytes); n = 0 no fim
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#ifdef __AVR__
# include <avr/pgmspace.h>
# define MDF_PROGMEM PROGMEM
# define MDF_LOAD(dst, src) memcpy_P(&(dst), &(src), sizeof(dst))
#else
# define MDF_PROGMEM
# define MDF_LOAD(dst, src) memcpy(&(dst), &(src), sizeof(dst))
#endif

namespace OSCR { namespace Dumper { namespace MdFlashCore {

enum CmdSet : uint8_t { kAmd555 = 0, kAmd5555 = 1, kIntel = 2 };
enum Layout : uint8_t { kLayoutUnknown = 0, kBottomBoot, kTopBoot, kUniform };
/// Quem grava o chip: `kNative` = este núcleo; os outros dois = funções do OSCR em MegaDrive.cpp.
enum Impl : uint8_t { kNative = 0, kOscrF1610, kOscrGl };

enum Result : uint8_t { kOk = 0, kNoChip, kTooBig, kEraseFail, kProgramFail, kShortFile, kNotBlank };

constexpr uint32_t kPollMax = 2000;             ///< leituras de DQ7 por palavra antes de desistir (cada uma leva alguns µs)
constexpr uint32_t kEraseTimeoutMs = 15000;     ///< por setor ou bloco; o pior caso dos datasheets é bem menor
constexpr uint32_t kW64 = 0x400000UL, kW32 = 0x200000UL, kW16 = 0x100000UL;     ///< tamanho do chip em palavras

struct Chip
{
  uint8_t mfr;
  uint8_t dev;
  char name[14];
  uint8_t layout;
  uint8_t cmd;
  uint8_t impl;
  uint8_t eraseCode;      ///< comando de apagar setor: 30h, ou 50h (bloco de 32 KWord das SST39VF320x)
  uint32_t words;         ///< tamanho do chip em palavras
};

/// IDs: fabricante e dispositivo (byte baixo do ciclo 1 do autoselect), de datasheets e do flashlist.csv do MD_Dumper.
/// Só o MX29LV640EB foi confirmado em chip real (firmware 1.0 do md_rewriter). O resto: não confirmado.
static const Chip kChips[] MDF_PROGMEM = {
  { 0xC2, 0xF1, "MX29F1610",   kUniform,    kAmd5555, kOscrF1610, 0x30, 0x100000UL },       // o que o OSCR já gravava: 2 MB
  { 0xC2, 0xCB, "MX29LV640EB", kBottomBoot, kAmd555,  kNative,    0x30, kW64 },
  { 0xC2, 0xC9, "MX29LV640ET", kTopBoot,    kAmd555,  kNative,    0x30, kW64 },
  { 0x20, 0xDF, "M29W640DB",   kBottomBoot, kAmd555,  kNative,    0x30, kW64 },
  { 0x20, 0xDE, "M29W640DT",   kTopBoot,    kAmd555,  kNative,    0x30, kW64 },
  { 0x20, 0x7E, "M29W640G",    kLayoutUnknown, kAmd555, kNative,  0x30, kW64 },
  { 0xBF, 0x6D, "SST39VF6401B", kUniform,   kAmd555,  kNative,    0x30, kW64 },           // 30h = bloco de 32 KWord (datasheet)
  { 0xBF, 0x6C, "SST39VF6402B", kUniform,   kAmd555,  kNative,    0x30, kW64 },
  { 0xBF, 0x5B, "SST39VF3201", kUniform,    kAmd555,  kNative,    0x50, kW32 },           // 30h apaga só 2 KWord: bloco = 50h
  { 0xBF, 0x5A, "SST39VF3202", kUniform,    kAmd555,  kNative,    0x50, kW32 },
  { 0x20, 0xCA, "M29W320DT",   kTopBoot,    kAmd555,  kNative,    0x30, kW32 },
  { 0x20, 0xCB, "M29W320DB",   kBottomBoot, kAmd555,  kNative,    0x30, kW32 },
  { 0x20, 0x56, "M29W320ET",   kTopBoot,    kAmd555,  kNative,    0x30, kW32 },
  { 0x20, 0x57, "M29W320EB",   kBottomBoot, kAmd555,  kNative,    0x30, kW32 },
  { 0xC2, 0xA7, "MX29LV320T",  kTopBoot,    kAmd555,  kNative,    0x30, kW32 },
  { 0xC2, 0xA8, "MX29LV320B",  kBottomBoot, kAmd555,  kNative,    0x30, kW32 },
  { 0x01, 0xD6, "AM29F800BT",  kTopBoot,    kAmd555,  kNative,    0x30, 0x80000UL },      // 8 Mbit; boot de 16, 8, 8 e 32 KB (o passo de 8 KB do apagar cobre)
  { 0x01, 0x58, "AM29F800BB",  kBottomBoot, kAmd555,  kNative,    0x30, 0x80000UL },
  { 0xC2, 0xF9, "MX29L3211",   kLayoutUnknown, kAmd5555, kNative, 0x30, kW32 },           // desbloqueio 5555h/2AAAh
  { 0x89, 0x70, "PA28F400T",   kTopBoot,    kIntel,   kNative,    0x20, 0x40000UL },      // Intel: apagar bloco 20h+D0h
  { 0x89, 0x71, "PA28F400B",   kBottomBoot, kIntel,   kNative,    0x20, 0x40000UL },
  { 0xB0, 0xE3, "LH28F320BJE", kLayoutUnknown, kIntel, kNative,   0x20, kW32 },            // Sharp: mesmos comandos; blocos de 4 e 32 KWord (ver sharpBlock)
};
constexpr size_t kChipCount = sizeof(kChips) / sizeof(kChips[0]);

/// S29GL: o OSCR trata todo 017Eh como o chip de 4 MB. O ciclo 2 (0Ch ou 10h) é do S29GL064N, de 8 MB.
inline void glChip(uint8_t const id[4], Chip & out)
{
  memset(&out, 0, sizeof(out));
  out.mfr = 0x01; out.dev = 0x7E;
  out.cmd = kAmd555; out.impl = kOscrGl; out.eraseCode = 0x30;
  bool gl064 = id[2] == 0x0C || id[2] == 0x10;
  strcpy(out.name, gl064 ? "S29GL064N" : "S29GL-7E");
  out.words = gl064 ? kW64 : kW32;
  out.layout = id[2] == 0x10 ? kUniform : (id[2] == 0x0C ? (id[3] == 0x01 ? kTopBoot : (id[3] == 0x00 ? kBottomBoot : kLayoutUnknown)) : kLayoutUnknown);
}

/// Procura o chip pelo ID (fabricante, dispositivo, ciclos 2 e 3).
inline bool identify(uint8_t const id[4], Chip & out)
{
  if (id[0] == 0x01 && id[1] == 0x7E) { glChip(id, out); return true; }
  for (size_t i = 0; i < kChipCount; i++)
  {
    MDF_LOAD(out, kChips[i]);
    if (out.mfr == id[0] && out.dev == id[1]) return true;
  }
  return false;
}

struct Probe
{
  bool known = false;
  Chip chip;
  uint8_t id[4] = { 0, 0, 0, 0 };
  uint16_t u1 = 0x555, u2 = 0x2AA;       ///< endereços de desbloqueio AMD
  bool cfi = false;                      ///< chip fora da tabela que respondeu à consulta CFI ("QRY"): só informação, não grava
  uint32_t cfiWords = 0;                 ///< capacidade dita pelo CFI, em palavras
  bool cfiWritable = false;              ///< CFI com conjunto de comandos AMD e mapa de setores que fecha com o tamanho: o chip entra em `chip` e grava (D183)
  uint32_t cfiSmall = 0, cfiLarge = 0, cfiSpan = 0;   ///< setor menor e maior, em palavras, e o trecho de cada ponta que não é de setores grandes
  uint32_t reachWords = 0;               ///< até que palavra a flash responde no slot (2, 4 ou 8 MiB); 0 = não deu para saber ou o chip tem até 2 MiB
  Probe() { memset(&chip, 0, sizeof(chip)); }
};

// ---------- conjunto de comandos AMD ----------
template <class B> void resetAmd(B & b, uint32_t u1, uint32_t u2)
{
  b.out();
  b.w(u1, 0xAA); b.w(u2, 0x55); b.w(u1, 0xF0);
}

/// Reset, autoselect (ciclos 1 a 3, bytes baixos) e reset; como `resetFlash(); idFlash(); resetFlash();` do OSCR.
template <class B> void autoselectAmd(B & b, uint32_t u1, uint32_t u2, uint8_t id[4])
{
  resetAmd(b, u1, u2);
  b.out();
  b.w(u1, 0xAA); b.w(u2, 0x55); b.w(u1, 0x90);
  b.in();
  id[0] = uint8_t(b.r(0x00));
  id[1] = uint8_t(b.r(0x01));
  id[2] = uint8_t(b.r(0x0E));
  id[3] = uint8_t(b.r(0x0F));
  resetAmd(b, u1, u2);
}

/// Intel/Sharp: FFh (ler matriz), 90h (ler ID), fabricante na palavra 0 e dispositivo na 1, FFh de novo.
template <class B> void autoselectIntel(B & b, uint8_t id[4])
{
  b.out();
  b.w(0, 0xFF); b.w(0, 0x90);
  b.in();
  id[0] = uint8_t(b.r(0)); id[1] = uint8_t(b.r(1)); id[2] = 0; id[3] = 0;
  b.out();
  b.w(0, 0xFF);
}

/// Consulta CFI (menu "Flash CFI" do `MD.ino` do OSCR legado, `identifyFlashCFIChip_MD`): reset duplo, 98h no endereço 55h, "QRY" nas palavras 10h a 12h,
/// o conjunto de comandos em 13h (2 e 4 = AMD/Fujitsu grava; 1 e 3 = Intel/Sharp só informa, sem teste no modelo), o tamanho 2^n bytes em 27h e o mapa de setores a partir de 2Ch (número de
/// regiões e, por região, blocos - 1 e tamanho em unidades de 256 bytes). `p.cfi` e `p.cfiWords` ficam zerados se não houver resposta ou se o tamanho for
/// absurdo (fora de 128 KB a 128 MB). O mapa só vale (`cfiWritable`) se as regiões somam o tamanho do chip e o trecho fora dos setores maiores é múltiplo
/// deles; a ordem das regiões (de baixo ou do lado do boot) não é usada, ver `edgeBlock`.
template <class B> void queryCfi(B & b, Probe & p)
{
  p.cfi = false; p.cfiWords = 0; p.cfiWritable = false; p.cfiSmall = p.cfiLarge = p.cfiSpan = 0;
  b.out();
  b.w(0x555, 0xF0); b.wait_ms(2);
  b.w(0x555, 0xF0); b.wait_ms(2);
  b.w(0x55, 0x98);
  b.in();
  bool qry = (b.r(0x10) & 0xFF) == 0x51 && (b.r(0x11) & 0xFF) == 0x52 && (b.r(0x12) & 0xFF) == 0x59;
  uint8_t exp = uint8_t(b.r(0x27) & 0xFF);
  uint8_t set = uint8_t(b.r(0x13) & 0xFF);
  uint8_t nreg = uint8_t(b.r(0x2C) & 0xFF);
  uint32_t cnt[4] = { 0, 0, 0, 0 }, sz[4] = { 0, 0, 0, 0 };
  if (nreg >= 1 && nreg <= 4)
    for (uint8_t i = 0; i < nreg; i++)
    {
      uint32_t base = 0x2D + 4UL * i;
      cnt[i] = 1UL + ((b.r(base) & 0xFF) | ((b.r(base + 1) & 0xFF) << 8));
      sz[i] = 128UL * ((b.r(base + 2) & 0xFF) | ((b.r(base + 3) & 0xFF) << 8));         // 256 bytes = 128 palavras
    }
  b.out();
  b.w(0x555, 0xF0);
  if (!(qry && exp >= 17 && exp <= 27)) return;
  p.cfi = true; p.cfiWords = (1UL << exp) / 2;
  if (nreg < 1 || nreg > 4 || !(set == 2 || set == 4)) return;
  uint32_t total = 0, small = 0xFFFFFFFFUL, large = 0;
  for (uint8_t i = 0; i < nreg; i++)
  {
    if (sz[i] == 0 || (sz[i] & (sz[i] - 1)) != 0) return;                            // setor de tamanho zero ou que não é potência de 2: mapa que não se entende
    total += cnt[i] * sz[i];
    if (sz[i] < small) small = sz[i];
    if (sz[i] > large) large = sz[i];
  }
  if (total != p.cfiWords) return;
  uint32_t span = 0;                                                                   // o que não é setor grande: fica nas pontas
  for (uint8_t i = 0; i < nreg; i++) if (sz[i] != large) span += cnt[i] * sz[i];
  if (span % large != 0 || span * 2 > total) return;
  p.cfiWritable = true;
  p.cfiSmall = small; p.cfiLarge = large; p.cfiSpan = span;
  memset(&p.chip, 0, sizeof(p.chip));
  p.chip.mfr = p.id[0]; p.chip.dev = p.id[1];
  p.chip.cmd = kAmd555;                              // desbloqueio 555h/2AAh (o CFI não diz); chip que só entende 5555h não responde e nada é apagado
  p.chip.impl = kNative; p.chip.eraseCode = 0x30; p.chip.layout = kLayoutUnknown;
  p.chip.words = p.cfiWords;
  {
    uint32_t mbit = p.cfiWords >> 16;                  // palavras de 16 bits: 2^16 palavras = 1 Mbit
    char digits[11]; uint8_t nd = 0;
    do { digits[nd++] = char('0' + mbit % 10); mbit /= 10; } while (mbit && nd < 4);
    strcpy(p.chip.name, "CFI ");
    uint8_t k = 4;
    while (nd) p.chip.name[k++] = digits[--nd];
    strcpy(p.chip.name + k, "Mbit");                   // "CFI 32Mbit"
  }
}

/// Até onde a placa do cartucho liga a flash (MD-13): em autoselect o chip devolve o ID no começo de qualquer setor, e nos cartuchos KY / FlashKit os 2 MiB de
/// cima selecionam a SRAM de save, que não devolve. Só lê. As palavras têm que ser iguais às do endereço 0 nos 16 bits (a SRAM deixa FFh num dos bytes), e a
/// leitura de antes é sempre a do dispositivo: um barramento solto que guarda o último valor não passa por fabricante.
/// Não separa a flash ligada inteira da que se repete (linha de endereço solta): nos dois casos o ID aparece; a leitura de volta depois de gravar pega o erro.
template <class B> void probeReach(B & b, Probe & p)
{
  p.reachWords = 0;
  if (!p.known || p.chip.words <= kW16) return;
  b.out();
  if (p.chip.cmd == kIntel) { b.w(0, 0xFF); b.w(0, 0x90); }
  else { b.w(p.u1, 0xAA); b.w(p.u2, 0x55); b.w(p.u1, 0x90); }
  b.in();
  uint16_t mfr = b.r(0), dev = b.r(1);
  if (uint8_t(mfr) == p.id[0] && uint8_t(dev) == p.id[1] && mfr != dev)
  {
    uint32_t top = kW16;
    while (top < p.chip.words && b.r(top) == mfr && b.r(top + 1) == dev) top <<= 1;
    p.reachWords = top;
  }
  b.out();
  if (p.chip.cmd == kIntel) b.w(0, 0xFF);
  else { b.w(p.u1, 0xAA); b.w(p.u2, 0x55); b.w(p.u1, 0xF0); }
}

/// Descobre o conjunto de comandos. Ordem: o desbloqueio 5555h/2AAAh que o OSCR já usa (os chips de 11 bits de decodificação respondem
/// igual), depois 555h/2AAh exato, depois Intel. O ID do primeiro acerto vale. Chip fora da tabela: `known` = false e `id` = a primeira leitura.
template <class B> void probe(B & b, Probe & p)
{
  uint8_t first[4], alt[4];
  Chip c;
  p = Probe();
  autoselectAmd(b, 0x5555, 0x2AAA, first);
  memcpy(p.id, first, 4);
  if (identify(first, c) && c.cmd != kIntel) { p.known = true; p.chip = c; }
  else
  {
    autoselectAmd(b, 0x555, 0x2AA, alt);
    if (identify(alt, c) && c.cmd != kIntel) { p.known = true; p.chip = c; memcpy(p.id, alt, 4); }
    else
    {
      autoselectIntel(b, alt);
      if (identify(alt, c) && c.cmd == kIntel) { p.known = true; p.chip = c; memcpy(p.id, alt, 4); }
    }
  }
  if (p.known && p.chip.cmd == kAmd5555) { p.u1 = 0x5555; p.u2 = 0x2AAA; }
  if (!p.known)
  {
    queryCfi(b, p);
    if (p.cfiWritable) p.known = true;                // chip fora da tabela, mas o CFI deu comandos, tamanho e setores (D183); `chip.name` = "CFI"
  }
  probeReach(b, p);
}

// ---------- apagar ----------

/// Bloco do Intel 28F400 que contém a palavra `a`: 16 KB, 8, 8, 96 e três de 128 KB (em palavras: 2000h, 1000h, 1000h, C000h, 3 x 10000h).
/// Boot embaixo no -B; no -T o mapa é espelhado. Mapa de memória do datasheet: conferir em chip real.
inline void intelBlock(bool top, uint32_t a, uint32_t & start, uint32_t & size)
{
  static const uint32_t bs[7] = { 0x0000, 0x2000, 0x3000, 0x4000, 0x10000, 0x20000, 0x30000 };
  static const uint32_t bn[7] = { 0x2000, 0x1000, 0x1000, 0xC000, 0x10000, 0x10000, 0x10000 };
  if (a >= 0x40000UL) { start = a & ~0xFFFFUL; size = 0x10000; return; }
  uint32_t m = top ? (0x3FFFFUL - a) : a;
  int i = 6;
  while (i > 0 && bs[i] > m) i--;
  if (top) { start = 0x40000UL - (bs[i] + bn[i]); size = bn[i]; }
  else { start = bs[i]; size = bn[i]; }
}

/// Bloco do Sharp LH28F320BJE (32 Mbit): oito blocos de parâmetro de 4 KWord numa ponta e blocos principais de 32 KWord no resto. O ID da tabela não diz em
/// que ponta ficam os de parâmetro (top ou bottom): por isso as duas pontas (32 KWord de cada lado) são percorridas em passos de 4 KWord. Um passo a mais
/// só apaga de novo um bloco já apagado; um a menos deixaria dado, e o `blankRange` pegaria.
/// Mesma conta, parametrizada: `span` palavras em cada ponta em passos de `small`, o meio em passos de `large` (a quantidade que o CFI diz, D183).
inline void edgeBlock(uint32_t chipWords, uint32_t span, uint32_t small, uint32_t large, uint32_t a, uint32_t & start, uint32_t & size)
{
  if (a < span || a >= chipWords - span) { start = a & ~(small - 1); size = small; }
  else { start = a & ~(large - 1); size = large; }
}
inline void sharpBlock(uint32_t chipWords, uint32_t a, uint32_t & start, uint32_t & size) { edgeBlock(chipWords, 0x8000UL, 0x1000UL, 0x8000UL, a, start, size); }

/// Sharp: destrava o bloco (60h, D0h). Alguns chips da família saem do reset com os blocos travados; no que não trava, o comando é inofensivo.
/// O resultado não é conferido: se o bloco continuar travado, o apagar devolve erro.
template <class B> void unlockBlockSharp(B & b, uint32_t a)
{
  b.out();
  b.w(a, 0x60); b.w(a, 0xD0);
  b.in();
  uint32_t t0 = b.ms();
  while (b.ms() - t0 <= 100)
    if (uint8_t(b.r(a)) & 0x80) break;
  b.out();
  b.w(a, 0xFF);
}

/// Apaga o setor (ou bloco) que contém `sa`. DQ7 e DQ6 (AMD) com limite de tempo; falha se DQ5 ficou preso ou estourou o tempo (e dá reset).
template <class B> bool eraseSectorAmd(B & b, Probe const & p, uint32_t sa)
{
  b.out();
  b.w(p.u1, 0xAA); b.w(p.u2, 0x55); b.w(p.u1, 0x80); b.w(p.u1, 0xAA); b.w(p.u2, 0x55); b.w(sa, p.chip.eraseCode);
  b.in();
  uint32_t t0 = b.ms();
  for (;;)
  {
    uint8_t s1 = uint8_t(b.r(sa)), s2 = uint8_t(b.r(sa));
    if ((s1 & 0x40) == (s2 & 0x40) && (s2 & 0x80)) return true;
    if (s2 & 0x20)
    {
      // DQ5 também é dado (FFh) quando o apagamento acabou de terminar: olhar de novo antes de desistir
      uint8_t s3 = uint8_t(b.r(sa)), s4 = uint8_t(b.r(sa));
      if ((s3 & 0x40) == (s4 & 0x40) && (s4 & 0x80)) return true;
      resetAmd(b, p.u1, p.u2);
      return false;
    }
    if (b.ms() - t0 > kEraseTimeoutMs) { resetAmd(b, p.u1, p.u2); return false; }
  }
}

/// 20h, D0h no bloco e espera o bit 7 do registrador de status. Erros: bits 5, 4, 3 e 1. Termina sempre com FFh.
template <class B> bool eraseBlockIntel(B & b, uint32_t a)
{
  b.out();
  b.w(a, 0x20); b.w(a, 0xD0);
  b.in();
  uint32_t t0 = b.ms();
  uint8_t sr = 0;
  bool ready = false;
  while (b.ms() - t0 <= kEraseTimeoutMs)
  {
    sr = uint8_t(b.r(a));
    if (sr & 0x80) { ready = true; break; }
  }
  b.out();
  if (!ready || (sr & 0x3A)) { b.w(a, 0x50); b.w(a, 0xFF); return false; }
  b.w(a, 0xFF);
  return true;
}

/// Apaga o que uma ROM de `words` palavras ocupa, por layout. AMD: o início de chip *bottom boot* e o fim de chip *top boot* são oito setores de 8 KB
/// (um 30h apaga um só); o resto, setores de 32 KWord. Chip de layout desconhecido: passos de 8 KB no começo (comportamento do md_rewriter 1.0).
/// Intel: bloco a bloco, conforme o mapa.
template <class B> bool eraseRange(B & b, Probe const & p, uint32_t words)
{
  Chip const & c = p.chip;
  if (c.cmd == kIntel)
  {
    bool top = c.layout != kBottomBoot;
    for (uint32_t a = 0; a < words;)
    {
      uint32_t bs, bn;
      if (c.mfr == 0xB0) { sharpBlock(c.words, a, bs, bn); unlockBlockSharp(b, a); }
      else intelBlock(top, a, bs, bn);
      if (!eraseBlockIntel(b, a)) return false;
      a = bs + bn;
    }
    return true;
  }

  if (p.cfiWritable)                                  // AMD pelo mapa do CFI: pontas em passos do menor setor (D183)
  {
    for (uint32_t a = 0; a < words;)
    {
      uint32_t bs, bn;
      edgeBlock(c.words, p.cfiSpan, p.cfiSmall, p.cfiLarge, a, bs, bn);
      if (!eraseSectorAmd(b, p, a)) return false;
      a = bs + bn;
    }
    return true;
  }
  bool smallStart = c.layout == kBottomBoot || c.layout == kLayoutUnknown;
  for (uint32_t a = 0; a < words;)
  {
    if (c.layout == kTopBoot && c.words && a >= c.words - 0x8000UL)
    {
      for (uint8_t k = 0; k < 8; k++)
        if (!eraseSectorAmd(b, p, a + uint32_t(k) * 0x1000UL)) return false;
      a += 0x8000UL;
      continue;
    }
    if (!eraseSectorAmd(b, p, a)) return false;
    a += (a < 0x8000UL && smallStart) ? 0x1000UL : 0x8000UL;
  }
  return true;
}

// ---------- programar ----------

/// A0h, o dado, e DQ7 (polling): ocupado lê o complemento do bit 7 do dado. DQ5 = o chip desistiu (ex.: 0 -> 1 numa célula não apagada).
template <class B> bool programWordAmd(B & b, Probe const & p, uint32_t a, uint16_t d)
{
  b.out();
  b.w(p.u1, 0xAA); b.w(p.u2, 0x55); b.w(p.u1, 0xA0); b.w(a, d);
  b.in();
  for (uint32_t n = 0; n < kPollMax; n++)
  {
    uint8_t v = uint8_t(b.r(a));
    if ((v & 0x80) == (d & 0x80)) return true;
    if (v & 0x20)
    {
      v = uint8_t(b.r(a));
      if ((v & 0x80) == (d & 0x80)) return true;
      break;
    }
  }
  resetAmd(b, p.u1, p.u2);
  return false;
}

/// 40h, o dado, e status (bit 7 = pronto). Erros: bits 4, 3 e 1. Termina com FFh.
template <class B> bool programWordIntel(B & b, uint32_t a, uint16_t d)
{
  b.out();
  b.w(a, 0x40); b.w(a, d);
  b.in();
  uint8_t sr = 0;
  bool ready = false;
  for (uint32_t n = 0; n < kPollMax; n++)
  {
    sr = uint8_t(b.r(a));
    if (sr & 0x80) { ready = true; break; }
  }
  b.out();
  if (!ready || (sr & 0x1A)) { b.w(a, 0x50); b.w(a, 0xFF); return false; }
  b.w(a, 0xFF);
  return true;
}

/// Apaga a área da ROM. Só para `kNative`; os dois chips do OSCR são apagados por `MD::eraseFlash`.
/// Confere que as `words` primeiras palavras leem FFFFh. Lição da bancada do md_rewriter: um apagamento pode "terminar" sem erro e deixar setores
/// gravados (setores de boot de 8 KB tratados como um de 64 KB); gravar por cima falha no primeiro bit 0 -> 1.
template <class B> bool blankRange(B & b, uint32_t words)
{
  b.in();
  for (uint32_t a = 0; a < words; a++)
    if (b.r(a) != 0xFFFF) return false;
  return true;
}

template <class B> Result prepare(B & b, Probe const & p, uint32_t sizeBytes)
{
  if (!p.known || p.chip.impl != kNative) return kNoChip;
  uint32_t words = (sizeBytes + 1) / 2;
  if (words == 0 || words > p.chip.words) return kTooBig;
  if (!eraseRange(b, p, words))
  {
    if (p.chip.cmd == kIntel) { b.out(); b.w(0, 0xFF); } else resetAmd(b, p.u1, p.u2);
    return kEraseFail;
  }
  if (p.chip.cmd == kIntel) { b.out(); b.w(0, 0xFF); } else resetAmd(b, p.u1, p.u2);
  if (!blankRange(b, words)) return kNotBlank;          // apagou "sem erro" mas sobrou dado: não grava por cima
  return kOk;
}

/// Programa `sizeBytes` bytes (par) vindos de `src`, palavra a palavra, depois do `prepare`. Palavras FFFFh não são gravadas: o chip
/// já está apagado ali. Para na primeira palavra que não gravou.
template <class B, class S> Result program(B & b, Probe const & p, uint32_t sizeBytes, S & src)
{
  if (!p.known || p.chip.impl != kNative) return kNoChip;
  uint32_t aw = 0, done = 0;
  while (done < sizeBytes)
  {
    size_t n = 0;
    uint8_t const * blk = src.block(n);
    if (!blk || n == 0) return kShortFile;
    if (n > sizeBytes - done) n = sizeBytes - done;
    for (size_t i = 0; i + 1 < n; i += 2, aw++)
    {
      uint16_t w = uint16_t((uint16_t(blk[i]) << 8) | blk[i + 1]);
      if (w == 0xFFFF) continue;
      bool ok = p.chip.cmd == kIntel ? programWordIntel(b, aw, w) : programWordAmd(b, p, aw, w);
      if (!ok) return kProgramFail;
    }
    done += uint32_t(n);
  }
  if (p.chip.cmd == kIntel) { b.out(); b.w(0, 0xFF); } else resetAmd(b, p.u1, p.u2);
  return kOk;
}

}}}   // namespace OSCR::Dumper::MdFlashCore
