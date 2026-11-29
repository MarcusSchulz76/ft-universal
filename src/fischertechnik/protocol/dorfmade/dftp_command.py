from enum import IntEnum


class DftpCommand(IntEnum):

    GET_INFO = 0x01
    PING = 0x02

    WRITE_OUTPUTS = 0x10
    READ_INPUTS = 0x11
    EXCHANGE = 0x12
    STOP_ALL = 0x13
    SET_MOTOR = 0x14

    READ_ANALOG_X = 0x20
    READ_ANALOG_Y = 0x21

    EXECUTE_SEQUENCE = 0x30
    STOP_SEQUENCE = 0x31
    SEQUENCE_STATUS = 0x32