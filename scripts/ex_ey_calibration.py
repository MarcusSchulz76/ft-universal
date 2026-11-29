from time import sleep

from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport
import logging
logger = logging.getLogger("ex_ey_calibration")
PORT = "/dev/cu.usbserial-140"
with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    protocol.stop_all()

    x_min = y_min = float("inf")
    x_max = y_max = float("-inf")

    try:
        while True:
            try:
                x = protocol.read_analog_x()
                y = protocol.read_analog_y()
            except ValueError as e:
                logger.warning("Analog measurement failed: %s", e)
                sleep(0.1)
                continue

            x_min = min(x_min, x)
            x_max = max(x_max, x)

            y_min = min(y_min, y)
            y_max = max(y_max, y)

            print(
                f"EX: {x:4d} | Min: {x_min:4.0f} | Max: {x_max:4.0f} "
                f"EY: {y:4d} | Min: {y_min:4.0f} | Max: {y_max:4.0f}"
            )

            sleep(0.1)

    finally:
        protocol.stop_all()