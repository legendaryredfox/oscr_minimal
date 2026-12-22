// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import oscr.cli.Msg
import oscr.cli.describeHeaderError
import oscr.cli.describeHeaderSum
import java.io.File
import java.io.IOException

/** Arquivo de ROM aberto no diálogo de dados (F-22, D325 e D326). */
internal class HeaderEdit(val file: File, val data: ByteArray)

/**
 * Dados de um arquivo de ROM: nome, capa e base ([RomFileSections]) e, se o sistema tem cabeçalho editável, o cabeçalho. Não usa o dispositivo.
 * O cabeçalho é gravado sempre em outro arquivo: o próprio arquivo aberto é recusado.
 * [pickSave] recebe o nome sugerido; [onSaved] recebe o arquivo gravado e o CRC32 dele.
 */
@Composable
internal fun RomHeaderDialog(lang: Lang, edit: HeaderEdit, files: RomFileDeps, pickSave: (name: String) -> File?, onSaved: (File, Int) -> Unit, onClose: () -> Unit) {
    fun t(k: S) = I18n.t(lang, k)
    var file by remember(edit) { mutableStateOf(edit.file) }                     // muda com "Renomear arquivo"
    val system = remember(edit) { try { RomHeader.read(edit.data).first } catch (_: HeaderError) { null } }
    var working by remember(edit) { mutableStateOf(edit.data) }                 // já com a troca de formato do NES, que muda a lista de campos
    val fields = remember(working) { if (system == null) emptyList() else RomHeader.read(working, system).second }
    val sums = remember(working) { if (system == null) emptyList() else RomHeader.checksums(working, system) }
    val typed = remember(edit) { mutableStateMapOf<String, String>() }          // só o que o usuário mudou
    var error by remember(edit) { mutableStateOf<String?>(null) }

    fun change(f: HeaderField, value: String) {
        error = null
        if (value == f.value) typed.remove(f.key) else typed[f.key] = value
        if (f.key != "format" || value == f.value) return
        try { working = RomHeader.write(working, typed.toMap(), system); typed.clear() }
        catch (e: HeaderError) { typed.remove(f.key); error = describeHeaderError(lang, e, true) }
    }

    fun save() {
        try {
            val out = RomHeader.write(working, typed.toMap(), system)
            val ext = file.extension.let { if (it.isEmpty()) "" else ".$it" }
            val target = pickSave(file.nameWithoutExtension + "_header" + ext) ?: return
            if (target.exists() && target.canonicalFile == file.canonicalFile) { error = Msg.tIn(lang, "romhdr.same_file"); return }
            target.writeBytes(out)
            onSaved(target, crc32(out))
        } catch (e: HeaderError) { error = describeHeaderError(lang, e, true)
        } catch (e: IOException) { error = e.message ?: e.toString() }
    }

    AlertDialog(
        onDismissRequest = onClose,
        title = { Text(t(S.HDR_TITLE)) },
        text = {
            Column(Modifier.heightIn(max = 520.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(file.name + (system?.let { " (${it.uppercase()})" } ?: ""), style = MaterialTheme.typography.titleSmall)
                RomFileSections(lang, file, edit.data, files) { file = it }
                HorizontalDivider()
                Text(t(S.HDR_SECTION), style = MaterialTheme.typography.titleSmall)
                if (system == null) Text(Msg.tIn(lang, "romhdr.no_header"), style = MaterialTheme.typography.bodySmall)
                error?.let { Callout(it, Tone.ERROR) }
                for (f in fields) {
                    val label = Msg.tIn(lang, "romhdr.f." + f.key); val value = typed[f.key] ?: f.value
                    if (f.choices.isNotEmpty()) LabeledField(label) {
                        ComboBox(value = value, modifier = Modifier.fillMaxWidth()) { close ->
                            f.choices.forEach { c -> DropdownMenuItem(text = { Text(c) }, onClick = { close(); change(f, c) }) }
                        }
                    } else OutlinedTextField(value, { change(f, it) }, label = { Text(label) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                }
                sums.forEach { Text(describeHeaderSum(lang, it), style = MaterialTheme.typography.bodyMedium, color = if (it.ok) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.error) }
                if (system != null) Text(t(S.HDR_NOTE), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            }
        },
        confirmButton = { if (system != null) Button(enabled = typed.isNotEmpty() || working !== edit.data || sums.any { !it.ok }, onClick = { save() }) { Text(t(S.HDR_SAVE)) } },
        dismissButton = { OutlinedButton(onClick = onClose) { Text(t(S.RF_CLOSE)) } },
    )
}
