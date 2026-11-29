from enum import IntEnum


class MotorDirection(IntEnum):
    STOP = 0b00
    FORWARD = 0b01
    BACKWARD = 0b10


class Motor:

    def __init__(self, interface, number: int):
        self._interface = interface
        self._number = number
        self._direction = MotorDirection.STOP

    def forward(self, speed: int = 100) -> None:
        self._interface.set_motor(
            self._number, MotorDirection.FORWARD,speed
        )
        self._direction = MotorDirection.FORWARD

    def backward(self, speed: int = 100) -> None:
        self._interface.set_motor(
            self._number, MotorDirection.BACKWARD,speed
        )
        self._direction = MotorDirection.BACKWARD

    def stop(self) -> None:
        self._interface.set_motor(
            self._number, MotorDirection.STOP,0
        )
        self._direction = MotorDirection.STOP
    def get_direction(self) -> MotorDirection:
        return self._direction
