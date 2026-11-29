import time

from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.models.tower_of_hanoi.toh_settings import Settings
from fischertechnik.motor.motor import MotorDirection
from fischertechnik.sensor.analog_channel import AnalogChannel


class TowerOfHanoi:
    def __init__(self, interface: DftpUniversalInterface):
        self._confirm_pressed = False
        self._confirm_start = None
        self._positions_reset = False
        self._interface = interface
        self._position=1
        self._setting=Settings()

    SAFE_Z_THRESHOLD = 1400  # Beispielwert, noch ermitteln
    MOTOR_X = 1
    MOTOR_Z = 2
    MOTOR_MAGNET = 3

    SENSOR_X = AnalogChannel.EY
    SENSOR_Z = AnalogChannel.EX

    BUTTON_CONTACT = 1
    BUTTON_TOP_LIMIT = 2

    BUTTON_LEFT = 3
    BUTTON_RIGHT = 4
    BUTTON_UP = 6
    BUTTON_DOWN = 5
    BUTTON_CONFIRM = 7


    def initialize(self): ...
    def teach_in(self): ...
    def move_left(self): ...
    def move_right(self): ...
    def move_up(self): ...
    def move_down(self): ...

    def control_horizontal(self):
        left = self._interface.read_digital(self.BUTTON_LEFT)
        right = self._interface.read_digital(self.BUTTON_RIGHT)

        z = self._interface.read_analog(self.SENSOR_Z)

        direction = MotorDirection.STOP

        if z >= self.SAFE_Z_THRESHOLD:
            if left and not right:
                direction = MotorDirection.BACKWARD
            elif right and not left:
                direction = MotorDirection.FORWARD
        self._interface.set_motor(self.MOTOR_X, direction, 75)

    def control_vertical(self):
        up = self._interface.read_digital(self.BUTTON_UP)
        down = self._interface.read_digital(self.BUTTON_DOWN)

        top = self._interface.read_digital(self.BUTTON_TOP_LIMIT)
        contact = self._interface.read_digital(self.BUTTON_CONTACT)

        if up and not down and not top:
            direction = MotorDirection.BACKWARD
        elif down and not up and not contact:
            direction = MotorDirection.FORWARD
        else:
            direction = MotorDirection.STOP
        self._interface.set_motor(
            self.MOTOR_Z, direction, 75)

    def save_position(self) -> None:
        confirm = self._interface.read_digital(self.BUTTON_CONFIRM)

        if confirm and not self._confirm_pressed:
            self._confirm_start = time.monotonic()
            self._positions_reset = False

        if confirm and not self._positions_reset:
            if time.monotonic() - self._confirm_start >= 2.0:
                self._setting.position1 = None
                self._setting.position2 = None
                self._setting.position3 = None
                self._position = 1
                self._positions_reset = True
                print("Teach-in reset")
                self.blink(4,50000)

        if not confirm and self._confirm_pressed:
            if not self._positions_reset and self._position <= 3:
                cur_pos = self._interface.read_analog(self.SENSOR_X)

                match self._position:
                    case 1:
                        self._setting.position1 = cur_pos
                    case 2:
                        self._setting.position2 = cur_pos
                    case 3:
                        self._setting.position3 = cur_pos

                print(f"Position {self._position}: {cur_pos}")
                self.blink(self._position)
                self._position += 1

        self._confirm_pressed = confirm

    def blink(self, repeats: int, intervall: int=250_000) -> None:
        self._interface.stop_all()

        self._interface.execute_sequence(
            bytes([0x10, 0x00]),
            repeats,
            intervall
        )

        while True:
            status = self._interface.sequence_status()

            if not status.running:
                break

            time.sleep(0.05)

        self._interface.stop_all()
    def run(self):
        try:
            while True:
                self.control_horizontal()
                self.control_vertical()
                self.save_position()
               #  print(f" EX: {self._interface.read_analog(self.SENSOR_Z)}")
                time.sleep(0.05)
        finally:
            self._interface.stop_all()