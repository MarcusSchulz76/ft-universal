from dataclasses import dataclass

from fischertechnik.protocol.dorfmade.dftp_interface_type import DftpInterfaceType


@dataclass (frozen=True)
class DftpDeviceInfo:
    protocol_major: int
    protocol_minor: int
    firmware_major: int
    firmware_minor: int
    interface_type: DftpInterfaceType
    motor_count: int
    digital_input_count: int
    analog_input_count: int
    max_sequence_length: int

