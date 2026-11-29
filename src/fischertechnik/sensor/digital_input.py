class DigitalInput:

    def __init__(self, interface, number: int):
        self._interface = interface
        self._number = number

    def read(self) -> bool:
        return self._interface.read_digital(self._number)