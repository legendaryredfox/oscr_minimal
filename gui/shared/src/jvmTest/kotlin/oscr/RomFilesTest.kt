// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File
import java.io.IOException
import kotlin.test.*

/** Nome do arquivo, capa e base do usuário (F-22, D326). Os mesmos casos de host/tests/test_rom_files.py. */
class RomFilesTest {
    private val dir = java.nio.file.Files.createTempDirectory("romfiles").toFile()
    @AfterTest fun limpa() { dir.deleteRecursively() }
    private fun arq(n: String, b: ByteArray = n.encodeToByteArray()) = File(dir, n).also { it.writeBytes(b) }
    private fun nomes() = dir.listFiles()!!.filter { it.isFile }.map { it.name }.sorted()
    private val png = byteArrayOf(0x89.toByte(), 0x50, 0x4E, 0x47, 13, 10, 26, 10) + ByteArray(600) { 'p'.code.toByte() }
    private val jpg = byteArrayOf(-1, 0xD8.toByte(), -1, 0xE0.toByte()) + ByteArray(40) { 'j'.code.toByte() }
    private fun bytes(hex: String) = hex.chunked(2).map { it.toInt(16).toByte() }.toByteArray()

    @Test fun nomeDeArquivo() {
        for ((n, w) in listOf("Super Mario World (USA)" to "Super Mario World (USA)", "A/B: \"C\"?" to "A_B_ _C__", " Dr. Mario. " to "Dr. Mario", "con" to "_con", "NUL.x" to "_NUL.x", "ドラゴン" to "ドラゴン", "a\tb" to "a_b"))
            assertEquals(w, RomFiles.fileName(n))
        for (n in listOf("", "   ", "..", "/", "???")) assertEquals("bad_name", assertFailsWith<FileError> { RomFiles.fileName(n) }.code)
    }

    @Test fun renomearLevaCapaSaveERelatorio() {
        listOf("a.sfc", "a.png", "a.srm", "a.sfc.txt", "ab.srm").forEach { arq(it) }
        val plan = RomFiles.planRename(File(dir, "a.sfc"), "Jogo (USA).sfc"); assertFalse(plan.shared); RomFiles.rename(plan)
        assertEquals(listOf("Jogo (USA).png", "Jogo (USA).sfc", "Jogo (USA).sfc.txt", "Jogo (USA).srm", "ab.srm"), nomes())
    }

    @Test fun renomearComOutraRomDeMesmoNome() {
        listOf("a.sfc", "a.nes", "a.png").forEach { arq(it) }
        val plan = RomFiles.planRename(File(dir, "a.sfc"), "b"); RomFiles.rename(plan)
        assertTrue(plan.shared); assertEquals(listOf("a.nes", "a.png", "b.sfc"), nomes())
    }

    @Test fun renomearNuncaGravaPorCimaEDesfaz() {
        arq("a.sfc"); arq("a.srm"); val b = arq("b.srm")
        assertEquals("exists", assertFailsWith<FileError> { RomFiles.planRename(File(dir, "a.sfc"), "b") }.code); assertEquals("b.srm", b.readText())
        assertFailsWith<IOException> { RomFiles.rename(RenamePlan(listOf(File(dir, "a.sfc") to File(dir, "c.sfc"), File(dir, "nada") to File(dir, "c.srm")))) }
        assertEquals(listOf("a.sfc", "a.srm", "b.srm"), nomes()); assertTrue(RomFiles.planRename(File(dir, "a.sfc"), "a").moves.isEmpty())
    }

    @Test fun achaOJogoSemCabecalhoDeCopiadoraENaOrdemDoN64() {
        val snes = ByteArray(0x20000).also { ("JOGO DE TESTE".padEnd(21).encodeToByteArray() + bytes("20020703013300") + bytes("0ff0f00f")).copyInto(it, 0x7FC0) }
        val z64 = bytes("80371240") + ByteArray(4096) { it.toByte() } + "wxyz".encodeToByteArray()
        val db = Database().also { it.add(DbEntry("S", crc32(snes), snes.size.toLong(), "snes.txt")); it.add(DbEntry("N", crc32(z64), z64.size.toLong(), "n64.txt")) }
        val v64 = ByteArray(z64.size) { z64[it xor 1] }; val n64 = ByteArray(z64.size) { z64[it xor 3] }
        for ((d, e, w) in listOf(Triple(snes, "sfc", "S"), Triple(ByteArray(512) + snes, "smc", "S"), Triple(z64, "z64", "N"), Triple(v64, "v64", "N"), Triple(n64, "n64", "N")))
            assertEquals(w, RomFiles.findGame(db, d, e)?.entry?.name)
        assertNull(RomFiles.findGame(db, "outro".encodeToByteArray(), "sfc")); assertNull(RomFiles.findGame(null, ByteArray(1), "sfc"))
    }

    @Test fun capaNomesRepositoriosEUrl() {
        assertEquals(listOf("Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr) (Rev 1)", "Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr)", "Donkey Kong Country 2 - Diddy's Kong Quest (USA)"),
            RomFiles.coverNames("Donkey Kong Country 2 - Diddy's Kong Quest (USA) (En,Fr) (Rev 1)"))
        assertEquals(listOf("Dig _ Spike Volleyball (USA) (Beta)", "Dig _ Spike Volleyball (USA)"), RomFiles.coverNames("Dig & Spike Volleyball (USA) (Beta)"))
        assertEquals(listOf("Nintendo_-_Super_Nintendo_Entertainment_System"), RomFiles.coverRepos(ByteArray(0), "sfc"))
        assertEquals(listOf("Sega_-_Master_System_-_Mark_III"), RomFiles.coverRepos(ByteArray(0), "bin", "sms.txt"))
        assertEquals(listOf("Nintendo_-_Game_Boy_Color", "Nintendo_-_Game_Boy"), RomFiles.coverRepos(ByteArray(0x143) + byteArrayOf(-128) + ByteArray(100), "gb", "my-games.dat"))
        assertEquals(emptyList(), RomFiles.coverRepos(ByteArray(0), "xyz"))
        assertEquals("https://raw.githubusercontent.com/libretro-thumbnails/R/master/Named_Boxarts/Pok%C3%A9mon%20%28USA%2C%20Europe%29.png", RomFiles.coverUrl("R", "Pokémon (USA, Europe)"))
    }

    @Test fun capaSegueOAtalhoETrocaAAnterior() {
        val web = mapOf(RomFiles.coverUrl("R1", "J (USA)") to "<html>".encodeToByteArray(), RomFiles.coverUrl("R2", "J (USA)") to "K (USA).png".encodeToByteArray(), RomFiles.coverUrl("R2", "K (USA)") to png)
        var asked = 0; val found = RomFiles.findCover(listOf("R1", "R2"), "J (USA) (Rev 1)") { asked++; web[it] }
        assertEquals(RomFiles.coverUrl("R2", "K (USA)"), found?.first); assertEquals(5, asked); assertNull(RomFiles.findCover(listOf("R1"), "Z") { web[it] })
        val rom = arq("a.sfc"); assertEquals("a.jpg", RomFiles.saveCover(rom, jpg).name); assertEquals("a.png", RomFiles.saveCover(rom, png).name); assertEquals(listOf("a.png", "a.sfc"), nomes())
        assertFailsWith<FileError> { RomFiles.saveCover(rom, "GIF89a".encodeToByteArray()) }; assertContentEquals(png, File(dir, "a.png").readBytes())
    }

    @Test fun baseDoUsuario() {
        val f = File(dir, "x/my-games.dat"); val rom = "123456789".encodeToByteArray()
        assertFalse(UserDb.add(f, "A & \"B\" <c>", rom))
        assertEquals("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<datafile>\n\t<header><name>oscr_minimal</name></header>\n\t<game name=\"A &amp; &quot;B&quot; &lt;c&gt;\"><rom name=\"A &amp; &quot;B&quot; &lt;c&gt;\" size=\"9\" crc=\"CBF43926\"/></game>\n</datafile>\n", f.readText())
        assertEquals("A & \"B\" <c>", UserDb.entries(f).single().name); assertTrue(UserDb.add(f, "Ação", rom)); assertEquals("Ação", UserDb.entries(f).single().name)
        assertEquals("Ação", DatabaseLoader.loadAll(emptyList(), user = f).identify(CartSystem.MOCK, rom)?.entry?.name)
        assertNull(UserDb.remove(f, 1)); assertEquals("Ação", UserDb.remove(f, crc32(rom))); assertTrue(UserDb.entries(f).isEmpty())
        f.writeText("<datafile><game"); assertFailsWith<DatabaseError> { UserDb.add(f, "x", rom) }; assertEquals("<datafile><game", f.readText())
    }
}
