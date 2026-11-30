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

/** Bandai WonderSwan (F-20, D268): sistema 41, tamanho opcional (o cabeçalho diz), com adaptador, fora dos planejados, textos nos 4 idiomas. Espelha host/tests/test_ws.py e pc-tests/test_ws.cpp. */
class WsTest {
    @Test fun idEExtensao() {
        assertEquals(41, CartSystem.WS.id); assertEquals(".ws", CartSystem.WS.ext)
        assertEquals(CartSystem.entries.size, CartSystem.entries.map { it.id }.toSet().size)
    }

    @Test fun saiuDosPlanejados() = assertFalse(PLANNED_SYSTEMS.any { it.key == "ws" })

    @Test fun opcoesEComAdaptador() {
        assertEquals(listOf("prg"), OPTIONS["ws"])
        assertEquals("2048", parseArgs(listOf("dump", "-s", "ws", "--prg", "2048")).opts["prg"])
        assertTrue(CartSystem.WS.needsAdapter)
    }

    @Test fun tamanhos() {
        for (kb in listOf(0, 64, 256, 3072, 16384)) assertNull(Rules.romSize(CartSystem.WS, kb), "$kb")
        for (kb in listOf(32, 100, 16448, 32768)) assertNotNull(Rules.romSize(CartSystem.WS, kb), "$kb")
    }

    @Test fun textosNosQuatroIdiomas() {
        for (l in Lang.entries) {
            assertTrue(I18n.t(l, S.WS_HINT).contains("WonderSwan.cpp"), "$l")
            assertTrue(I18n.t(l, S.WS_HINT).contains("3"), "$l")
            assertTrue(I18n.t(l, S.V_WS_SIZE).contains("16384"), "$l")
            if (l != Lang.EN) assertNotEquals(I18n.t(Lang.EN, S.WS_HINT), I18n.t(l, S.WS_HINT))
        }
    }
}
