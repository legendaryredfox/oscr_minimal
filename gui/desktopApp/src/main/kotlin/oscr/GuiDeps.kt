// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File

/** O que a janela usa de fora: portas, abertura da porta, imagens, `.hex`, avrdude e a escolha de arquivos. Os testes passam versões simuladas. */
class GuiDeps(
    val ports: () -> List<PortInfo> = { SerialTransport.ports() },
    val open: (port: String, baud: Int) -> Transport = { p, b -> SerialTransport(p, b) },
    val images: () -> List<FirmwareImage> = { BoardPlanner.loadImages(null) },
    val findHex: (given: String?) -> File = { FirmwareFlash.findHex(it) },
    val findAvrdude: () -> String = { FirmwareFlash.findAvrdude(null) },
    val flash: (cmd: List<String>, onProgress: (label: String, percent: Int) -> Unit) -> Pair<Int, String> = { cmd, p -> FirmwareFlash.run(cmd, p) },
    val pickOpen: (title: String) -> File? = { pickFile(it, false) },
    val pickSave: (title: String, name: String) -> File? = { t, n -> pickFile(t, true, n) },
    val fetch: (url: String) -> ByteArray? = RomFiles::httpGet,      // baixa a capa de uma ROM, só quando o usuário pede; null = não existe
)
