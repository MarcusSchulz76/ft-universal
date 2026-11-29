from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.models.traffic_light.traffic_light import TrafficLight
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport

PORT = "/dev/cu.usbserial-140"
with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    interface = DftpUniversalInterface(protocol)

    interface.start()

    try:
        traffic_light = TrafficLight(interface)
        traffic_light.run()
    except KeyboardInterrupt:
        pass
    finally:
        interface.stop()