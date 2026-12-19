// SPDX-License-Identifier: GPL-3.0-or-later
package oscr

import java.io.File

/** O que a conexão e a troca de firmware usam de fora da janela: portas, abertura da porta, imagens, `.hex` e avrdude. Os testes passam versões simuladas. */
class GuiDeps(
    val ports: () -> List<PortInfo> = { SerialTransport.ports() },
    val open: (port: String, baud: Int) -> Transport = { p, b -> SerialTransport(p, b) },
    val images: () -> List<FirmwareImage> = { BoardPlanner.loadImages(null) },
    val findHex: (given: String?) -> File = { FirmwareFlash.findHex(it) },
    val findAvrdude: () -> String = { FirmwareFlash.findAvrdude(null) },
    val flash: (cmd: List<String>, onProgress: (label: String, percent: Int) -> Unit) -> Pair<Int, String> = { cmd, p -> FirmwareFlash.run(cmd, p) },
)
