#pragma once
#if !defined(OSCR_CORE_PCENGINE_H_)
# define OSCR_CORE_PCENGINE_H_

# include "config.h"

# if HAS_PCE
#   include "syslibinc.h"
#   include "common/Types.h"

/**
 * @brief System core for PC Engine & TurboGrafx
 */
namespace OSCR::Cores::PCEngine
{
  void menu();
  void hucardMenu();
  void turbochipMenu();

#if HAS_FLASH
  void flashMenu();
#endif

  void openCRDB();
  void closeCRDB();

  void cartOn();
  void cartOff();

  void printHeader();

  void pin_read_write(void);
  void reset_cart();
  uint8_t read_byte(uint32_t address);
  void data_output();
  void data_input();
  void write_byte(uint32_t address, uint8_t data);
  void detect_rom_size();
  void read_bank_ROM(uint32_t address_start, uint32_t address_end);
  void read_bank_RAM(uint32_t address_start, int block_index);
  void unlock_tennokoe_bank_RAM();
  void lock_tennokoe_bank_RAM();
  void read_tennokoe_bank(int bank_index);
  void write_tennokoe_bank(int bank_index);
  void readROM();
#if OSCR_DUMPER
  void setMode(uint8_t m);   // fork oscr_minimal (D267): 0 HuCard, 1 TurboChip, 2 Flash (enum `Mode` de PCEngine.cpp)
#endif
  void flash_mode();
#if OSCR_DUMPER
  // fork oscr_minimal (D305): esperas com limite; a identificação e o apagamento rodam antes do primeiro ACK do WRITE_ROM
  constexpr uint32_t const kFlashEraseMs = 120000UL;   ///< apagar o chip inteiro (o mesmo limite do Super A'can, D277)
  constexpr uint32_t const kFlashProgramMs = 50;       ///< programar um byte (idem)
  uint32_t flash_identify();                           ///< bytes do chip achado pelo ID, 0 = fora da lista do OSCR
  bool flash_erase();
  bool flash_wait_status(uint8_t expected, uint32_t ms);
#else
  void flash_wait_status(uint8_t expected);
#endif
  void flash();
  void set_cs_rd_low();
} /* namespace OSCR::Cores::PCEngine */

# endif /* HAS_PCE */
#endif /* OSCR_CORE_PCENGINE_H_ */
