import time
import logging

from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import (
    DorfmadeSerialTransport
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s"
)

logger = logging.getLogger(__name__)

PORT = "/dev/cu.usbserial-140"

FORWARD = bytes([0x05, 0x06, 0x0A, 0x09])
BACKWARD = bytes([0x09, 0x0A, 0x06, 0x05])


def run_sequence(
        protocol: DftpProtocol,
        sequence: bytes,
        repeats: int,
        interval_us: int
) -> None:

    protocol.execute_sequence(
        sequence=sequence,
        repeats=repeats,
        interval_us=interval_us
    )

    while True:
        status = protocol.sequence_status()

        logger.info(
            "Running: %s | Steps: %d / %d",
            status.running,
            status.executed_steps,
            repeats * len(sequence)
        )

        if not status.running:
            break

        time.sleep(0.2)


def main() -> None:

    with DorfmadeSerialTransport(PORT) as transport:
        protocol = DftpProtocol(transport)

        logger.info("Connected: %s", protocol.get_info())

        try:
            protocol.stop_all()

            protocol.execute_sequence(
                bytes([0x01, 0x00, 0x00, 0x00]),
                10000,
                2500
            )
            while protocol.sequence_status().running:
                time.sleep(0.1)

        finally:
            protocol.stop_all()
            logger.info("All motors stopped")


if __name__ == "__main__":
    main()