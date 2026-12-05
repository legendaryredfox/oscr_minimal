// SPDX-License-Identifier: GPL-3.0-or-later
// Camada de protocolo serial v1 (docs/referencia/protocolo.md). Sem dependência do Arduino:
// compila no AVR e no PC (testes). C++11.
#pragma once
#include <stddef.h>
#include <stdint.h>

#ifndef OSCR_MAX_PAYLOAD
# if defined(ARDUINO) && defined(__AVR__)
#  define OSCR_MAX_PAYLOAD 520   // AVR: poupa RAM (bloco padrão de 512 + 4 de offset cabe)
# else
#  define OSCR_MAX_PAYLOAD 1024  // limite do protocolo
# endif
#endif

namespace oscr {

constexpr uint8_t  PROTO_VERSION = 1;
constexpr uint16_t DEFAULT_BLOCK = 512;
constexpr uint8_t  MAGIC0 = 0xA5, MAGIC1 = 0x5A;

enum : uint8_t {  // host -> dispositivo
  T_INFO = 0x01, T_DETECT = 0x02, T_DUMP_ROM = 0x03, T_READ_SAVE = 0x04, T_WRITE_SAVE = 0x05,
  T_ACK = 0x06, T_NAK = 0x07, T_ABORT = 0x08, T_H_DATA = 0x09, T_H_END = 0x0A, T_WRITE_ROM = 0x0B, T_ERASE = 0x0C, T_VOLT = 0x0D, T_SELFTEST = 0x0E, T_BOARD = 0x0F, T_CLOCK = 0x10,
  // dispositivo -> host
  T_INFO_RESP = 0x81, T_DETECT_RESP = 0x82, T_BEGIN = 0x83, T_DATA = 0x84, T_END = 0x85,
  T_D_ACK = 0x86, T_ERRO = 0x87, T_PROGRESSO = 0x88, T_VOLT_RESP = 0x89, T_SELFTEST_RESP = 0x8A, T_BOARD_RESP = 0x8B, T_CLOCK_RESP = 0x8C,
};

enum : uint8_t { KIND_ROM = 1, KIND_SAVE = 2 };

// Etapa do PROGRESSO (F-1): o firmware avisa antes de um trabalho longo que bloqueia o laço (os núcleos do OSCR não devolvem o controle). 0 = não informada.
enum : uint8_t { STAGE_NONE = 0, STAGE_ERASE = 1, STAGE_WRITE = 2, STAGE_READ = 3, STAGE_SELFTEST = 4 };

// Achados do SELFTEST (P-12): 1 pino em curto com GND (a), 2 curto entre os pinos a e b, 3 sem o pull-up de 1 kΩ no D7, 4 sem Si5351. Pinos na numeração do Arduino (54 = A0).
enum : uint8_t { ST_GND = 1, ST_PAIR = 2, ST_NO_PULLUP = 3, ST_NO_CLOCKGEN = 4 };

enum : uint8_t { VOLT_STATUS = 0, VOLT_3V3 = 1, VOLT_5V = 2 };   // ação do VOLT: consulta ou escolhe a tensão dos slots (seletor 3,3 V/5 V, D138; docs/referencia/protocolo.md)

// Relógio do Si5351 (CLOCK, F-3): consulta, grava o fator de correção (ppb) na EEPROM e vale já, liga/desliga as saídas de teste para medir com frequencímetro.
enum : uint8_t { CLOCK_STATUS = 0, CLOCK_SET = 1, CLOCK_TEST_ON = 2, CLOCK_TEST_OFF = 3 };
constexpr int32_t CLOCK_MAX_PPB = 1000000;   // limite de segurança do projeto (0,1 %); cristais reais ficam em dezenas de ppm (a biblioteca aceita mais)

// Perfil da placa (BOARD, D162): o PC diz que placa está ligada e o firmware guarda na EEPROM. Ação: consulta ou grava. Bits dos `flags` do perfil.
enum : uint8_t { BOARD_STATUS = 0, BOARD_SET = 1 };
enum : uint8_t { BOARD_VOLT_SELECT = 1 };   // bit 0: a placa tem o seletor de tensão 3,3 V/5 V (D138); os demais bits são 0 e a gravação os recusa

enum : uint16_t {  // códigos de ERRO
  E_COMANDO = 1, E_SISTEMA = 2, E_SEM_CARTUCHO = 3, E_ARGUMENTO = 4, E_REENVIOS = 5,
  E_CRC = 6, E_CARTUCHO_IO = 7, E_OCUPADO = 8, E_ABORTADO = 9, E_SEM_SAVE = 10, E_FLASH = 11,   // 12 reservado (era E_DESLIGADO, retirado em D139)

};

enum : uint8_t { SYS_SNES = 1, SYS_NES = 2, SYS_FAMICOM = 3, SYS_MD = 4, SYS_GBA = 5, SYS_GB = 6, SYS_FLASH = 7, SYS_SMS = 8, SYS_GG = 9, SYS_SG1000 = 10, SYS_N64 = 11, SYS_COLV = 12, SYS_NGP = 13, SYS_VEC = 14, SYS_A26 = 15, SYS_A52 = 16, SYS_A78 = 17, SYS_A8 = 18, SYS_LYNX = 19, SYS_JAG = 20, SYS_ARC = 21, SYS_RCA2 = 22, SYS_PYU = 23, SYS_SV = 24, SYS_PV = 25, SYS_BALLY = 26, SYS_CHF = 27, SYS_ODY2 = 28, SYS_POKE = 29, SYS_VSMILE = 30, SYS_MSX = 31, SYS_TRS80 = 32, SYS_GBSMART = 33, SYS_GBMEM = 34, SYS_VIC20 = 35, SYS_C64 = 36, SYS_LJ = 37, SYS_VB = 38, SYS_INTV = 39, SYS_PCE = 40, SYS_WS = 41, SYS_PCW = 42, SYS_LJPRO = 43, SYS_TI99 = 44, SYS_LOOPY = 45, SYS_ACAN = 46, SYS_LEAP = 47, SYS_CPS3 = 48, SYS_MOCK = 255 };

// CRC32 IEEE (igual ao zlib). `start` é o CRC acumulado anterior (0 no começo).
uint32_t crc32_update(uint32_t start, const uint8_t* data, size_t len);

// Codifica um quadro em `out` (precisa de 10 + len bytes). Devolve o tamanho total.
size_t encode_frame(uint8_t* out, uint8_t type, uint8_t seq, const uint8_t* payload, uint16_t len);

inline void put_u16(uint8_t* p, uint16_t v) { p[0] = v & 0xFF; p[1] = v >> 8; }
inline void put_u32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (v >> (8 * i)) & 0xFF; }
inline uint16_t get_u16(const uint8_t* p) { return p[0] | (uint16_t(p[1]) << 8); }
inline uint32_t get_u32(const uint8_t* p) { return p[0] | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24); }

// Decodificador byte a byte. O payload fica em `buf` (capacidade `cap`).
class Decoder {
 public:
  Decoder(uint8_t* buf, uint16_t cap) : buf_(buf), cap_(cap) { reset(); }
  void reset() { st_ = S_M0; }
  bool idle() const { return st_ == S_M0; }
  // true quando um quadro válido está pronto (type, seq, len, payload()).
  bool push(uint8_t b);
  const uint8_t* payload() const { return buf_; }
  uint8_t type = 0, seq = 0;
  uint16_t len = 0;
  uint32_t bad = 0;  // quadros descartados (CRC ruim, tamanho inválido)

 private:
  enum State : uint8_t { S_M0, S_M1, S_TYPE, S_SEQ, S_L0, S_L1, S_PAY, S_C0, S_C1, S_C2, S_C3 };
  uint8_t* buf_;
  uint16_t cap_, got_ = 0;
  State st_;
  uint32_t crc_ = 0, rx_ = 0;
  void fail() { bad++; st_ = S_M0; }
};

}  // namespace oscr
