// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

/** Benesse Pocket Challenge W (F-20, D269): sistema 42, sem opções (o núcleo acha o tamanho), com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_pcw.py e pc-tests/test_pcw.cpp. */
class PcwTest {
    @Test fun idEExtensao() {
        assertEquals(42, CartSystem.PCW.id); assertEquals(".pcw", CartSystem.PCW.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "pcw" })

    @Test fun semOpcoesEComAdaptador() {
        assertEquals(emptyList(), OPTIONS["pcw"])
        assertTrue(CartSystem.PCW.needsAdapter)
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.PCW_HINT).contains("PocketChallengeW.cpp"), "$l")
            assertTrue(I18n.t(l, S.PCW_HINT).contains("32"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.PCW_HINT), I18n.t(l, S.PCW_HINT))
        }
    }
}
