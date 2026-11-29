import time

from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import (
    DorfmadeSerialTransport
)


def main():
    with DorfmadeSerialTransport("/dev/cu.usbserial-140") as transport:
        protocol = DftpProtocol(transport)

        response = protocol.ping(b"FT")
        print(response)

        assert response == b"FT"

        response = protocol.get_info()
        print(response)

        try:
            inputs = protocol.exchange(0x01)
            print(f"Inputs: {inputs:08b}")

            time.sleep(1)

        finally:
            protocol.write_outputs(0x00)

        response = protocol.read_analog_x()
        print(response)
        response = protocol.read_analog_y()
        print(response)

if __name__ == "__main__":
    main()