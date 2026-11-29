import serial
import time
from .transport import Transport


class DorfmadeSerialTransport(Transport):

    def __init__(self, port: str, baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.device = None

    def open(self):
        self.device = serial.Serial(
            port=self.port,
            baudrate=self.baudrate,
            timeout=1,
            write_timeout=1
        )

        # Wait for Arduino reset
        time.sleep(2)

        self.device.reset_input_buffer()

    def close(self):
        if self.device is not None:
            self.device.close()
            self.device = None

    def write(self, data: bytes):
        return self.device.write(data)

    def read(self, size: int) -> bytes:
        return self.device.read(size)

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()