# SPDX-License-Identifier: GPL-3.0-or-later
"""Cliente do protocolo v1 (lado do PC)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional

from . import protocol as P
from .transport import Transport

Progress = Callable[[int, int], None]


class TimeoutError_(Exception):
    pass


@dataclass
class DumpResult:
    data: bytes
    crc32: int
    kind: int


class Client:
    def __init__(self, transport: Transport, timeout: float = 1.0, long_timeout: float = 10.0,
                 retries: int = 3):
        self.t = transport
        self.dec = P.FrameDecoder()
        self.timeout, self.long_timeout, self.retries = timeout, long_timeout, retries
        self.size_hint = 0                                    # D199: tamanho esperado do próximo dump/leitura, só para o progresso
        self._seq = 0
        self._queue: list[P.Frame] = []
        self.on_stage: Optional[Callable[[int, int, int], None]] = None   # F-1: (etapa, offset, total) do PROGRESSO do firmware

    # ---------------------------------------------------------------- baixo nível
    def _next_seq(self) -> int:
        self._seq = (self._seq + 1) & 0xFF
        return self._seq

    def _send(self, type_: int, payload: bytes, seq: int) -> None:
        self.t.write(P.encode_frame(type_, seq, payload))

    def _recv(self, timeout: float, seq: Optional[int] = None) -> Optional[P.Frame]:
        end = time.monotonic() + timeout
        while True:
            for i, f in enumerate(self._queue):
                if seq is None or f.seq == seq:
                    return self._queue.pop(i)
            left = end - time.monotonic()
            if left <= 0:
                return None
            data = self.t.read(1100, min(left, 0.2))
            if data:
                self._queue += self.dec.feed(data)

    def _request(self, type_: int, payload: bytes, seq: int, expect: set[int], timeout: float,
                 accept: Optional[Callable[[P.Frame], bool]] = None, retries: Optional[int] = None) -> P.Frame:
        """Envia e espera uma resposta de tipo esperado (ERRO vira exceção). Reenvia em timeout (`retries` = 0: nunca reenvia)."""
        for _ in range((self.retries if retries is None else retries) + 1):
            self._send(type_, payload, seq)
            end = time.monotonic() + timeout
            while True:
                f = self._recv(max(0.0, end - time.monotonic()), seq)
                if f is None:
                    break
                if f.type == P.T_ERRO:
                    raise P.parse_error(f.payload)
                if f.type == P.T_PROGRESSO:
                    self._stage(f)
                    continue
                if f.type in expect and (accept is None or accept(f)):
                    return f
        raise TimeoutError_(f"sem resposta ao comando 0x{type_:02X}")

    def _stage(self, f: P.Frame) -> None:
        """PROGRESSO: avisa a etapa (apagando, gravando...) a quem escuta; um quadro torto não derruba o comando."""
        if self.on_stage is None:
            return
        try:
            off, total, stage = P.parse_progress(f.payload)
        except P.ProtocolError:
            return
        if stage != P.STAGE_NONE:
            self.on_stage(stage, off, total)

    # ---------------------------------------------------------------- comandos
    def info(self) -> dict:
        f = self._request(P.T_INFO, b"", self._next_seq(), {P.T_INFO_RESP}, self.timeout)
        return P.parse_info_resp(f.payload)

    def voltage(self, action: int = P.VOLT_STATUS) -> dict:
        """VOLT: consulta (0) ou escolhe 3,3 V (1) ou 5 V (2) nos slots (seletor, D138). O firmware espera o rail assentar (~0,2 s)."""
        f = self._request(P.T_VOLT, bytes([action]), self._next_seq(), {P.T_VOLT_RESP}, self.long_timeout)
        return P.parse_volt_resp(f.payload)

    def board(self, action: int = P.BOARD_STATUS, flags: int = 0) -> dict:
        """BOARD (D162): consulta (0) ou grava (1) o perfil da placa na EEPROM do firmware. Só existe se o `INFO` tiver `board_profile`."""
        payload = bytes([action]) if action == P.BOARD_STATUS else bytes([action, flags])
        f = self._request(P.T_BOARD, payload, self._next_seq(), {P.T_BOARD_RESP}, self.long_timeout)
        return P.parse_board_resp(f.payload)

    def clock(self, action: int = P.CLOCK_STATUS, ppb: int = 0) -> dict:
        """CLOCK (F-3): consulta, grava o fator do Si5351 na EEPROM (vale já) ou liga/desliga as saídas de teste. Firmware sem o comando: DeviceError 1."""
        f = self._request(P.T_CLOCK, P.build_clock(action, ppb), self._next_seq(), {P.T_CLOCK_RESP}, self.long_timeout)
        return P.parse_clock_resp(f.payload)

    def selftest(self) -> dict:
        """SELFTEST: autoteste da placa sem cartucho (curtos entre pinos, pull-up do D7, Si5351; P-12). Demora cerca de 45 s no firmware."""
        f = self._request(P.T_SELFTEST, b"", self._next_seq(), {P.T_SELFTEST_RESP}, max(self.long_timeout, 90.0))
        return P.parse_selftest_resp(f.payload)

    def detect(self, system: int, chip: int = 0, prg_kb: int = 0, chr_kb: int = 0) -> dict:
        f = self._request(P.T_DETECT, P.build_detect(system, chip, prg_kb, chr_kb), self._next_seq(), {P.T_DETECT_RESP},
                          self.long_timeout)
        return P.parse_detect_resp(f.payload)

    def erase(self, system: int, chip: int, prg_kb: int, chr_kb: int, timeout: float = 90.0) -> None:
        """ERASE: apaga o chip inteiro e só responde no fim (o comando nunca é reenviado: reenviar apagaria de novo)."""
        self._request(P.T_ERASE, P.build_erase(system, chip, prg_kb, chr_kb), self._next_seq(), {P.T_D_ACK}, timeout, retries=0)

    def abort(self) -> None:
        self._send(P.T_ABORT, b"", self._next_seq())

    def _stream_in(self, cmd: int, payload: bytes, progress: Optional[Progress], expect_kind: int = 0) -> DumpResult:
        estimate = self.size_hint                             # tamanho esperado (do DETECT) para o progresso quando o firmware só diz o tamanho no END (núcleos do OSCR); 0 = sem progresso
        seq = self._next_seq()
        begin = self._request(cmd, payload, seq, {P.T_BEGIN}, self.long_timeout)
        kind, size, block = P.parse_begin(begin.payload)
        if expect_kind and kind != expect_kind:
            self.abort()
            raise P.ProtocolError(f"o dispositivo respondeu com o tipo de dados {kind}, esperado {expect_kind}")
        unknown = size == P.UNKNOWN_SIZE                      # núcleos do OSCR: o tamanho só se sabe no fim (vem no END)
        if not unknown and size > P.MAX_STREAM_BYTES:
            self.abort()
            raise P.ProtocolError(f"tamanho anunciado absurdo: {size} bytes (máximo {P.MAX_STREAM_BYTES})")
        self._send(P.T_ACK, P.build_offset(0), seq)
        buf = bytearray() if unknown else bytearray(size)
        expected, idle = 0, 0
        while True:
            f = self._recv(self.long_timeout if expected == 0 else self.timeout * 3, seq)
            if f is None:
                idle += 1
                if idle > self.retries:
                    raise TimeoutError_("o dispositivo parou de enviar dados")
                self._send(P.T_NAK, P.build_offset(expected), seq)
                continue
            idle = 0
            if f.type == P.T_DATA:
                off, data = P.parse_data(f.payload)
                if off == expected and (unknown or off + len(data) <= size):
                    if unknown:
                        if expected + len(data) > P.MAX_STREAM_BYTES:
                            self.abort()
                            raise P.ProtocolError(f"fluxo maior que o máximo ({P.MAX_STREAM_BYTES} bytes)")
                        buf += data
                    else:
                        buf[off:off + len(data)] = data
                    expected += len(data)
                    self._send(P.T_ACK, P.build_offset(off), seq)
                    if progress:
                        progress(expected, (max(estimate, expected) if estimate else 0) if unknown else size)
                elif off < expected:
                    self._send(P.T_ACK, P.build_offset(off), seq)  # duplicado: confirma de novo
                else:
                    self._send(P.T_NAK, P.build_offset(expected), seq)
            elif f.type == P.T_END:
                total, crc = P.parse_end(f.payload)
                if (not unknown and total != size) or expected != total:
                    self.abort()
                    raise P.ProtocolError(f"END com total {total}, recebido {expected}, esperado {'?' if unknown else size}")
                mine = P.crc32(bytes(buf))
                if mine != crc:
                    self.abort()
                    raise P.DeviceError(6, f"calculado {mine:08X}, dispositivo {crc:08X}")
                self._send(P.T_ACK, P.build_offset(total), seq)
                return DumpResult(bytes(buf), mine, kind)
            elif f.type == P.T_ERRO:
                raise P.parse_error(f.payload)
            elif f.type == P.T_BEGIN:
                self._send(P.T_ACK, P.build_offset(0), seq)
            elif f.type == P.T_PROGRESSO:
                self._stage(f)
            # outros tipos: ignorados

    def dump_rom(self, system: int, block: int = 0, progress: Optional[Progress] = None,
                 mapper: int = 0, prg_kb: int = 0, chr_kb: int = 0) -> DumpResult:
        return self._stream_in(P.T_DUMP_ROM, P.build_dump(system, block, mapper, prg_kb, chr_kb), progress, P.KIND_ROM)

    def read_save(self, system: int, block: int = 0, progress: Optional[Progress] = None, mapper: int = 0, ram_kb: int = 0, snes_type: int = 0) -> DumpResult:
        return self._stream_in(P.T_READ_SAVE, P.build_dump(system, block, mapper, ram_kb, snes_type), progress, P.KIND_SAVE)

    def write_save(self, system: int, data: bytes, block: int = 512, progress: Optional[Progress] = None, mapper: int = 0, ram_kb: int = 0, snes_type: int = 0,
                   block_timeout: Optional[float] = None) -> int:
        """`block_timeout`: espera por ACK de cada bloco (padrão `long_timeout`); a EEPROM do Leapster precisa de mais (D278)."""
        seq = self._next_seq()
        block = block or P.DEFAULT_BLOCK
        bt = self.long_timeout if block_timeout is None else block_timeout
        f = self._request(P.T_WRITE_SAVE, P.build_write_save(system, len(data), block, mapper, ram_kb, snes_type), seq,
                          {P.T_D_ACK}, self.long_timeout)
        if P.parse_offset(f.payload) != 0:
            raise P.ProtocolError("ACK inicial com offset diferente de 0")
        for off in range(0, len(data), block):
            chunk = data[off:off + block]
            self._request(P.T_H_DATA, P.build_data(off, chunk), seq, {P.T_D_ACK}, bt,   # EEPROM/Flash demoram para gravar
                          accept=lambda fr, o=off: P.parse_offset(fr.payload) == o)
            if progress:
                progress(off + len(chunk), len(data))
        crc = P.crc32(data)
        self._request(P.T_H_END, P.build_end(len(data), crc), seq, {P.T_D_ACK}, self.long_timeout,
                      accept=lambda fr: P.parse_offset(fr.payload) == len(data))
        return crc

    def write_rom(self, system: int, data: bytes, chip: int, prg_kb: int, chr_kb: int, block: int = 512,
                  progress: Optional[Progress] = None, begin_timeout: float = 90.0) -> int:
        """Grava `data` (PRG e depois CHR, sem cabeçalho) numa flash. O dispositivo confere o chip e apaga ANTES do primeiro ACK
        (até ~20 s no A29040B), por isso o comando espera `begin_timeout` e nunca é reenviado (reenviar apagaria de novo)."""
        seq = self._next_seq()
        block = block or P.DEFAULT_BLOCK
        f = self._request(P.T_WRITE_ROM, P.build_write_rom(system, len(data), block, chip, prg_kb, chr_kb), seq,
                          {P.T_D_ACK}, begin_timeout, retries=0)
        if P.parse_offset(f.payload) != 0:
            raise P.ProtocolError("ACK inicial com offset diferente de 0")
        for off in range(0, len(data), block):
            chunk = data[off:off + block]
            self._request(P.T_H_DATA, P.build_data(off, chunk), seq, {P.T_D_ACK}, self.long_timeout,
                          accept=lambda fr, o=off: P.parse_offset(fr.payload) == o)
            if progress:
                progress(off + len(chunk), len(data))
        crc = P.crc32(data)
        self._request(P.T_H_END, P.build_end(len(data), crc), seq, {P.T_D_ACK}, self.long_timeout,
                      accept=lambda fr: P.parse_offset(fr.payload) == len(data))
        return crc

