// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.toComposeImageBitmap
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import oscr.cli.Msg
import oscr.cli.describeFileError
import java.io.File
import java.io.IOException

/** O que o diálogo da ROM usa de fora, para os testes poderem trocar. [db] é null enquanto a base carrega; [onUserDb] avisa que a base do usuário mudou. */
internal class RomFileDeps(val db: Database?, val pickOpen: () -> File?, val fetch: (String) -> ByteArray?, val onUserDb: () -> Unit)

private fun decode(b: ByteArray): ImageBitmap? = try { org.jetbrains.skia.Image.makeFromEncoded(b).toComposeImageBitmap() } catch (_: Exception) { null }

/**
 * Nome do arquivo, capa e base de dados de uma ROM (F-22, D326). O campo do nome vale para as três coisas: renomear, procurar a capa e guardar na
 * base do usuário. Nada aqui muda os bytes da ROM.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun RomFileSections(lang: Lang, file: File, data: ByteArray, deps: RomFileDeps, onRenamed: (File) -> Unit) {
    fun t(k: S) = I18n.t(lang, k)
    val scope = rememberCoroutineScope()
    val crc = remember(data) { crc32(data) }; val crcText = "%08X".format(crc)
    var version by remember { mutableStateOf(0) }                               // sobe quando a capa ou a base do usuário mudam
    var match by remember(data) { mutableStateOf<DbMatch?>(null) }
    var mine by remember(data) { mutableStateOf<String?>(null) }                // nome na base do usuário
    var typed by remember(data) { mutableStateOf<String?>(null) }               // null: o usuário ainda não mexeu no nome
    var error by remember(data) { mutableStateOf<String?>(null) }
    var done by remember(data) { mutableStateOf<String?>(null) }
    var loading by remember(data) { mutableStateOf(false) }
    var newCover by remember(data) { mutableStateOf<ByteArray?>(null) }         // capa nova à espera do "trocar", quando já há uma
    LaunchedEffect(deps.db, data, version) {
        try {
            val (m, u) = withContext(Dispatchers.IO) { RomFiles.findGame(deps.db, data, file.extension) to UserDb.entries(UserDb.file()).firstOrNull { it.crc == crc }?.name }
            match = m; mine = u
        } catch (e: DatabaseError) { error = e.message }
    }
    val name = typed ?: mine ?: match?.entry?.name ?: file.nameWithoutExtension
    val cover = remember(file, version) { RomFiles.covers(file).firstOrNull() }
    val coverImage = remember(cover, version) { cover?.let { c -> try { decode(c.readBytes()) } catch (_: IOException) { null } } }

    fun act(block: () -> String?) {
        error = null; done = null
        try { done = block() }
        catch (e: FileError) { error = describeFileError(lang, e) }
        catch (e: DatabaseError) { error = e.message ?: e.toString() }
        catch (e: IOException) { error = e.message ?: e.toString() }
    }
    fun store(image: ByteArray): String { val out = RomFiles.saveCover(file, image); newCover = null; version++; return Msg.tIn(lang, "romfile.cover_saved", "path" to out.path) }
    fun offer(image: ByteArray): String? { if (decode(image) == null) throw FileError("bad_image"); if (cover == null) return store(image); newCover = image; return null }
    fun rename() = act {
        val plan = RomFiles.planRename(file, name)
        if (plan.moves.isEmpty()) return@act Msg.tIn(lang, "romfile.same_name", "name" to file.name)
        RomFiles.rename(plan)
        val (old, new) = plan.moves[0]; onRenamed(new)
        Msg.tIn(lang, "romfile.renamed", "old" to old.name, "new" to new.name) + if (plan.shared) "\n" + Msg.tIn(lang, "romfile.shared") else ""
    }
    fun download() {
        error = null; done = null
        val repos = RomFiles.coverRepos(data, file.extension, match?.entry?.source.orEmpty())
        if (repos.isEmpty()) { error = Msg.tIn(lang, "romfile.cover_system"); return }
        loading = true
        scope.launch {
            try {
                val found = withContext(Dispatchers.IO) { RomFiles.findCover(repos, name, deps.fetch) }
                if (found == null) error = Msg.tIn(lang, "romfile.cover_not_found", "name" to name) else act { offer(found.second) }
            } catch (e: IOException) { error = Msg.tIn(lang, "romfile.network", "error" to (e.message ?: e)) }
            finally { loading = false }
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        error?.let { Callout(it, Tone.ERROR) }
        done?.let { Callout(it, Tone.INFO) }
        OutlinedTextField(name, { typed = it; error = null }, label = { Text(t(S.RF_NAME)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
        val m = match
        Text(if (mine != null) I18n.f(lang, S.RF_IN_MINE, crcText) else if (m != null) I18n.f(lang, S.RF_IN_DB, m.entry.name, m.entry.source, crcText) else Msg.tIn(lang, "romfile.not_in_db", "crc" to crcText), style = MaterialTheme.typography.bodySmall)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            OutlinedButton(enabled = !loading, onClick = { rename() }) { Text(t(S.RF_RENAME)) }
            OutlinedButton(enabled = name.isNotBlank() && name.trim() != mine, onClick = {
                act { val f = UserDb.file(); UserDb.add(f, name.trim(), data); version++; deps.onUserDb(); Msg.tIn(lang, "userdb.added", "name" to name.trim(), "crc" to crcText, "path" to f.path) }
            }) { Text(t(S.RF_DB_ADD)) }
            if (mine != null) OutlinedButton(onClick = {
                act { val f = UserDb.file(); val n = UserDb.remove(f, crc); version++; deps.onUserDb(); Msg.tIn(lang, "userdb.removed", "name" to n, "crc" to crcText, "path" to f.path) }
            }) { Text(t(S.RF_DB_REMOVE)) }
        }
        Text(t(S.RF_COVER), style = MaterialTheme.typography.titleSmall)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            coverImage?.let { Image(it, cover?.name, Modifier.size(140.dp)) }
            newCover?.let { b -> Image(remember(b) { decode(b)!! }, t(S.RF_COVER_NEW), Modifier.size(140.dp)) }
            if (coverImage == null && newCover == null) Text(cover?.name ?: Msg.tIn(lang, "romfile.no_cover"), style = MaterialTheme.typography.bodySmall)
        }
        newCover?.let { b ->
            Text(Msg.tIn(lang, "romfile.has_cover", "path" to cover?.name), style = MaterialTheme.typography.bodySmall)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { act { store(b) } }) { Text(t(S.RF_COVER_REPLACE)) }
                Button(onClick = { newCover = null }) { Text(t(S.RF_COVER_KEEP)) }                 // o botão destacado é o seguro: manter
            }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            OutlinedButton(enabled = !loading, onClick = { deps.pickOpen()?.let { f -> act { if (f.length() > RomFiles.MAX_COVER) throw FileError("bad_image"); offer(f.readBytes()) } } }) { Text(t(S.RF_COVER_PICK)) }
            OutlinedButton(enabled = !loading && name.isNotBlank(), onClick = { download() }) { Text(t(if (loading) S.RF_COVER_LOADING else S.RF_COVER_GET)) }
        }
        Text(t(S.RF_COVER_HINT), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
    }
}
