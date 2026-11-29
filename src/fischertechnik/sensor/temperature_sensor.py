import math

from .analog_input import AnalogInput


class TemperatureSensor:

    def __init__(
            self,
            analog_input: AnalogInput,
            r0: float = 1500.0,
            beta: float = 3900.0,
            t0: float = 25.0):

        self._input = analog_input
        self._r0 = r0
        self._beta = beta
        self._t0 = t0 + 273.15

    def read_raw(self) -> int:
        return self._input.read()

    def read_resistance(self) -> float:
        raw = self.read_raw()

        # Vorläufige Annahme: lineare Umrechnung
        return raw * 5000.0 / 1023.0

    def read(self) -> float:
        resistance = self.read_resistance()

        if resistance <= 0:
            raise ValueError("Invalid NTC resistance")

        temperature = 1.0 / (
                1.0 / self._t0
                + math.log(resistance / self._r0) / self._beta
        )

        return temperature - 273.15