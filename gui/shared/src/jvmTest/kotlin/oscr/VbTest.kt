// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import oscr.cli.OPTIONS
import oscr.cli.parseArgs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Nintendo Virtual Boy (F-20, D264): sistema 38, tamanho opcional (o cabeçalho diz), com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_vb.py e pc-tests/test_vb.cpp. */
class VbTest {
    @Test fun idEExtensao() {
        assertEquals(38, CartSystem.VB.id); assertEquals(".vb", CartSystem.VB.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "vb" })

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("prg", "ram"), OPTIONS["vb"])
        assertEquals("8", parseArgs(listOf("save-read", "-s", "vb", "--ram", "8")).opts["ram"])
        assertTrue(CartSystem.VB.needsAdapter)
    }

    @Test fun tamanhos() {
        for (kb in listOf(0, 64, 512, 1024, 2048, 4096)) assertNull(Rules.romSize(CartSystem.VB, kb), "$kb")
        for (kb in listOf(8, 128, 256, 8192)) assertNotNull(Rules.romSize(CartSystem.VB, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.VB_HINT).contains("VirtualBoy.cpp"), "$l")
            assertTrue(I18n.t(l, S.V_VB_SIZE).contains("4096"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.VB_HINT), I18n.t(l, S.VB_HINT))
        }
    }
}
