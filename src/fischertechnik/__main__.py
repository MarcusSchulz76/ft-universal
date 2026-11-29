import time
import logging

from .interface.devices import DeviceType
from .transport.knobloch_usb_transport import KnoblochUsbTransport
from .protocol.knobloch import KnoblochProtocol

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s [%(name)s] %(message)s"
)

logger = logging.getLogger(__name__)


def main() -> None:
    phases = (0x05, 0x06, 0x0A, 0x09)

    with KnoblochUsbTransport(DeviceType.ROBO_CONNECT_BOX) as transport:
        protocol = KnoblochProtocol(transport)

        try:
            protocol.exchange(0)

            for delay in (0.2, 0.1, 0.075, 0.05, 0.03, 0.02, 0.01, 0.005, 0.002, 0.0):
                logger.info("Delay: %.0f ms", delay * 1000)
                for _ in range(20):
                    for phase in phases:
                        protocol.exchange(phase)

                        if delay > 0:
                            time.sleep(delay)

        finally:
            protocol.exchange(0)


if __name__ == "__main__":
    main()