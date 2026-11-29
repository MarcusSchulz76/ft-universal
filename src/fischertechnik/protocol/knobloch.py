# Based on protocol implementation in libroboint
# Copyright (C) 2013 Erik Andresen
# SPDX-License-Identifier: LGPL-2.1-or-later

import logging

logger: logging.Logger = logging.getLogger(__name__)

class KnoblochProtocol:

    COMMAND_EXCHANGE = 0xF2

    def __init__(self, transport):
        self.transport = transport
        self.write_size = transport.device_type.write_size
        self.read_size = transport.device_type.read_size

    def exchange(self, outputs: int = 0) -> bytes:
        packet = bytearray(self.write_size)

        packet[0] = self.COMMAND_EXCHANGE
        packet[1] = outputs
        packet[2:5] = bytes([0xFF, 0xFF, 0xFF])

        logger.debug(f"Device: {self.transport.device_type}")
        logger.debug(f"Write size: {self.write_size}")
        logger.debug(f"Read size: {self.read_size}")
        logger.debug(f"TX: {packet.hex(' ')}")
        written = self.transport.write(bytes(packet))

        if written != len(packet):
            raise IOError("Incomplete USB write")

        response = self.transport.read(self.read_size)

        if len(response) != self.read_size:
            raise IOError("Incomplete USB response")

        return response

    def stop_all(self):
        return self.exchange(0x00)