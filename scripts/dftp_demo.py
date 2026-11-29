from abc import ABC, abstractmethod

from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol


class DftpDemo(ABC):

    PORT="/dev/cu.usbserial-140"


    def execute(self) -> None:
        with DorfmadeSerialTransport(self.PORT) as transport:
            protocol = DftpProtocol(transport)

            try:
                protocol.stop_all()
                self.run(protocol)
            finally:
                protocol.stop_all()

    @abstractmethod
    def run(self, protocol: DftpProtocol) -> None:
        pass