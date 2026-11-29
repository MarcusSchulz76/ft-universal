from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.models.aerial_rotor.aerial_rotor import AerialRotor
from fischertechnik.models.traffic_light.traffic_light import TrafficLight
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport

PORT = "/dev/cu.usbserial-140"
with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    interface = DftpUniversalInterface(protocol)

    interface.start()

    try:
        aerial_rotor = AerialRotor(interface)
        aerial_rotor.run()
    except KeyboardInterrupt:
        pass
    finally:
        interface.stop()