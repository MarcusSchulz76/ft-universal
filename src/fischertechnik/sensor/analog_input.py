from fischertechnik.sensor.analog_channel import AnalogChannel


class AnalogInput:

    def __init__(self, interface, channel: AnalogChannel):
        self._interface = interface
        self._channel = channel

    def read(self) -> int:
        return self._interface.read_analog(self._channel)