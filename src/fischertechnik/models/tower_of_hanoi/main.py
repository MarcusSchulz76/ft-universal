from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport
from tower_of_hanoi import TowerOfHanoi

PORT = "/dev/cu.usbserial-140"
with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    interface = DftpUniversalInterface(protocol)

    interface.start()

    try:
        tower = TowerOfHanoi(interface)
        tower.run()
    except KeyboardInterrupt:
        pass
    finally:
        interface.stop()