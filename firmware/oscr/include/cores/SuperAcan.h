#pragma once
#if !defined(OSCR_CORE_SUPERACAN_H_)
# define OSCR_CORE_SUPERACAN_H_

# include "config.h"

# if HAS_SUPERACAN
#   include "syslibinc.h"
#   include "common/Types.h"

/**
 * @brief System core for the Super A'can
 */
namespace OSCR::Cores::SuperAcan
{
  enum class MenuOption : uint8_t
  {
    ReadROM,
    ReadSave,
    WriteSave,
    WriteFlash,
    RefreshCart,
    UM6650,
    Back,
  };

  constexpr uint8_t const kMenuOptionMax = 7;

  void menu();

  void cartOn();
  void cartOff();

  void openCRDB();
  void closeCRDB();

  void printHeader();

  void writeCommand(uint32_t offset, uint16_t command);
  void readROM();
  void readSRAM();
  void writeSRAM();
  void verifySRAM();
  void readUM6650();
  void writeUM6650();
  void flashCart();
  bool checkROM();
  uint32_t getRomSize();
  void resetCart();
  void writeWord(uint32_t addr, uint16_t data);
  uint16_t readWord(uint32_t addr);
  uint32_t getFlashChipSize(uint16_t chip_id);
#   if OSCR_DUMPER
  // fork oscr_minimal (D277): esperas com limite e o apagamento antes do primeiro ACK do WRITE_ROM
  constexpr uint32_t const kEraseMs = 120000UL;   ///< apagar um chip (29LV de até 16 Mbit: ~30 s típicos)
  constexpr uint32_t const kProgramMs = 50;       ///< programar uma palavra (microssegundos típicos)
  bool waitWord(uint32_t addr, uint16_t want, uint32_t ms);
  uint32_t flashChipBytes();
  bool eraseFlash(uint32_t length);
#   endif
} /* namespace OSCR::Cores::SuperAcan */

# endif /* HAS_SUPERACAN */
#endif /* OSCR_CORE_SUPERACAN_H_ */
