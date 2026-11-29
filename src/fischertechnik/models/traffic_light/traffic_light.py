import time

from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface


class TrafficLight:

    def __init__(self, interface: DftpUniversalInterface):
        self._interface = interface

        self._red = interface.motor(1)
        self._yellow = interface.motor(2)
        self._green = interface.motor(3)

    def red(self) -> None:
        self._red.forward()
        self._yellow.stop()
        self._green.stop()

    def red_yellow(self) -> None:
        self._red.forward()
        self._yellow.forward()
        self._green.stop()

    def green(self) -> None:
        self._green.forward()
        self._yellow.stop()
        self._red.stop()

    def yellow(self) -> None:
        self._yellow.forward()
        self._green.stop()
        self._red.stop()

    def run(self) -> None:
        while True:
            self.red()

            # Wait for request
            while not self._interface.read_digital(8):
                time.sleep(0.05)

            time.sleep(3)

            self.red_yellow()
            time.sleep(2)

            self.green()
            time.sleep(5)

            self.yellow()
            time.sleep(2)

            self.red()

            # Wait until button is released
            while self._interface.read_digital(8):
                time.sleep(0.05)