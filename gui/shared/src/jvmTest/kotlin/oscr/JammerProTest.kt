// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

/** Bandai Little Jammer Pro (F-20, D272): sistema 43, sem opções (o firmware acha o tamanho pelo ID das duas flashes), com adaptador de 3,3 V, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_ljpro.py e pc-tests/test_ljpro.cpp. */
class JammerProTest {
    @Test fun idEExtensao() {
        assertEquals(43, CartSystem.JAMMERPRO.id); assertEquals(".bin", CartSystem.JAMMERPRO.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "jammerpro" })

    @Test fun semOpcoesEComAdaptador() {
        assertEquals(emptyList(), OPTIONS["jammerpro"])
        assertTrue(CartSystem.JAMMERPRO.needsAdapter)
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            val hint = I18n.t(l, S.JAMMERPRO_HINT)
            assertTrue(hint.contains("LittleJammerPro.cpp") && hint.contains("3") && hint.contains("U2"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.JAMMERPRO_HINT), hint)
        }
    }
}
