from unittest.mock import Mock

from fischertechnik.motor.motor import Motor, MotorDirection


def test_motor_forward():
    interface = Mock()
    motor = Motor(interface, 1)

    motor.forward()

    interface.set_motor.assert_called_once_with(
        1, MotorDirection.FORWARD
    )

def test_motor_backward():
    interface = Mock()
    motor = Motor(interface, 1)

    motor.backward()

    interface.set_motor.assert_called_once_with(
        1, MotorDirection.BACKWARD
    )

def test_motor_stop():
    interface = Mock()
    motor = Motor(interface, 1)

    motor.stop()

    interface.set_motor.assert_called_once_with(
        1, MotorDirection.STOP
    )