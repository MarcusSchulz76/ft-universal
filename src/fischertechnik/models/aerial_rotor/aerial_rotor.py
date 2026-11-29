import time

from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.motor.motor import MotorDirection
from fischertechnik.sensor.analog_channel import AnalogChannel

# to be checked with your model! you can use ex_ey_calbration.py in scripts
EX_MIN = 216
EX_MAX = 2176
EY_MIN = 232
EY_MAX = 2201


POSITION_TOLERANCE = 30
SLOW_DOWN_ZONE = 100
ROTATION_TIMEOUT = 15.0

TARGET_STABILITY_TIME = 0.5
TARGET_STABILITY_TOLERANCE = 15

class AerialRotor:
    def __init__(self, interface: DftpUniversalInterface):
        self._interface = interface
        self._rotation=interface.motor(1)
        self._target_position=AnalogChannel.EX
        self._current_position=AnalogChannel.EY

    def initialize(self) -> None:
        ey = self._interface.read_analog(AnalogChannel.EY)
        ex = self._interface.read_analog(AnalogChannel.EX)
        if not EY_MIN <= ey <= EY_MAX:
            raise ValueError(f"EY out of range({EY_MIN},{EY_MAX}):{ey}. aborting.")
        if not EX_MIN <= ex <= EX_MAX:
            raise ValueError("EX out of range. aborting.")

    def rotate(self,target: int) -> None:
        """
        check wiring and switch positions if backward  / forward are wrong
        :param target:
        :return:
        """
        current = self._interface.read_analog(AnalogChannel.EY)
        self.may_stop(current)
        try:
            if target -current> 0:
                self._rotation.backward()
            else:
                self._rotation.forward()
            start = time.monotonic()
            slowed_down = False
            while True:
                if time.monotonic() - start > ROTATION_TIMEOUT:
                    raise TimeoutError("Target position not reached")
                current = self._interface.read_analog(AnalogChannel.EY)
                self.may_stop(current)
                time.sleep(0.05)
                distance = abs(current - target)

                if distance <= POSITION_TOLERANCE:
                    break

                elif not slowed_down and distance < SLOW_DOWN_ZONE:
                    direction = self._rotation.get_direction()

                    if direction == MotorDirection.FORWARD:
                        self._rotation.forward(50)
                    elif direction == MotorDirection.BACKWARD:
                        self._rotation.backward(50)
                    slowed_down = True
        finally:
            self._rotation.stop()

    def may_stop(self,current:int) -> None:
         if not EY_MIN <= current <= EY_MAX:
             self._rotation.stop()
             raise ValueError("Rotor in inconsistent state. Aborting.")

    def run(self):
        self.initialize()
        last_target:int | None = None
        last_target_change = time.monotonic()
        while True:
            current = self._interface.read_analog(AnalogChannel.EY)
            ex = self._interface.read_analog(AnalogChannel.EX)
            normalized = self.normalize(ex, EX_MIN, EX_MAX)
            target = self.denormalize(normalized, EY_MIN, EY_MAX)
            time.sleep(0.05)
            if last_target is None or abs(target - last_target) > TARGET_STABILITY_TOLERANCE:
                last_target = target
                last_target_change = time.monotonic()
            elif ((time.monotonic() - last_target_change > TARGET_STABILITY_TIME) and abs(current - target) > POSITION_TOLERANCE):
                    self.rotate(target)


    """
    helper methods
    """

    @staticmethod
    def normalize(value: int, minimum: int, maximum: int) -> float:
        return (value - minimum) / (maximum - minimum)

    @staticmethod
    def denormalize(value: float, minimum: int, maximum: int) -> int:
        return round(minimum + value * (maximum - minimum))

