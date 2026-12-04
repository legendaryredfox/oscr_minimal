#pragma once
#if !defined(OSCR_CORE_LITTLEJAMMERPRO_H_)
# define OSCR_CORE_LITTLEJAMMERPRO_H_

# include "config.h"

# if HAS_LJPRO
#   include "syslibinc.h"
#   include "common/Types.h"

/**
 * @brief System core for the Little Jammer Pro
 */
namespace OSCR::Cores::LittleJammerPro
{
  void menu();

  void openCRDB();
  void closeCRDB();

  void cartOn();
  void cartOff();

  void printHeader();

  void pulseClock(uint16_t times);
  void readROM();
#   if OSCR_DUMPER
  // fork oscr_minimal (D272): o DETECT identifica os dois chips (o começo do `readROM`) para saber o tamanho antes da leitura
  void identify();
  extern uint8_t flash1size;
  extern uint8_t flash2size;
#   endif /* OSCR_DUMPER */
} /* namespace OSCR::Cores::LittleJammerPro */

# endif /* HAS_LJPRO */
#endif /* OSCR_CORE_LITTLEJAMMERPRO_H_ */
