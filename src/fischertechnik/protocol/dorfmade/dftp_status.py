from enum import IntEnum


class DftpStatus(IntEnum):

    OK = 0x00
    UNKNOWN_COMMAND = 0x01
    INVALID_LENGTH = 0x02
    INVALID_PARAMETER = 0x03
    BUSY = 0x04
    TIMEOUT = 0x05