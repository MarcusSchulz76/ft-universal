import logging

from fischertechnik.transport.dorfmade_serial_transport import (
    DorfmadeSerialTransport
)

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


def main() -> None:

    packet = bytes.fromhex("AA 55 02 01 02 46 54 40 F0")

    with DorfmadeSerialTransport("/dev/cu.usbserial-140") as transport:

        logger.info("TX: %s", packet.hex(" "))

        written = transport.write(packet)
        logger.info("Written: %d bytes", written)

        response = transport.read(10)
        logger.info("RX: %s", response.hex(" "))

        expected = bytes.fromhex(
            "AA 55 82 01 03 00 46 54 E6 DD"
        )

        assert response == expected, "Unexpected response"

        logger.info("PING successful")


if __name__ == "__main__":
    main()