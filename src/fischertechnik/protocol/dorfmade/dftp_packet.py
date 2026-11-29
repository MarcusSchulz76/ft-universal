import binascii
import struct
from dataclasses import dataclass
from .dftp_command import DftpCommand
from typing import Self

from .dftp_status import DftpStatus


@dataclass(frozen=True)
class DftpPacket:

    command: DftpCommand
    request_id: int
    payload: bytes = b""
    is_response: bool = False


    def encode(self) -> bytes:
        """
        Encodes the packet into its binary representation.

        Returns:
            bytes: The complete packet including header,
                payload and CRC checksum.
        """
        magic_byte=bytes.fromhex("AA 55")
        command_byte=self.command.value
        if self.is_response:
            command_byte |= 0x80
        header = struct.pack(
        "<BBB",
        command_byte,
        self.request_id,
        len(self.payload)
        )
        data=header + self.payload
        calculated_crc = binascii.crc_hqx(data, 0xFFFF)
        return magic_byte + data + calculated_crc.to_bytes(2, byteorder="little")

    @classmethod
    def decode(cls,data:bytes) -> Self:
        """
        Decode the packet from byte stream
        :param data as bytes:
        :return: DftpPacket
        """
        if data is None or len(data) < 7:
            raise ValueError("DFTP packet too short")

        if data[:2] != b"\xAA\x55":
            raise ValueError("Invalid magic bytes")

        if len(data) != data[4] + 7:
            raise ValueError("Invalid packet length")

        command_byte = data[2]
        is_response = (command_byte & 0x80) != 0
        command = DftpCommand(command_byte & 0x7F)
        request_id = data[3]
        payload = data[5:-2]
        crc = struct.unpack("<H", data[-2:])[0]
        calculated_crc = binascii.crc_hqx(data[2:-2], 0xFFFF)
        valid = crc == calculated_crc
        if not valid:
            raise ValueError(f"Invalid CRC: {calculated_crc}")

        return cls(command, request_id,payload,is_response)

    @property
    def status(self) -> DftpStatus:
        if not self.is_response or not self.payload:
            raise ValueError("Packet contains no status")

        return DftpStatus(self.payload[0])


    @property
    def response_data(self) -> bytes:
        if not self.is_response or not self.payload:
            raise ValueError("Invalid response packet")

        return self.payload[1:]