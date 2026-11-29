from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.models.tool_machine.tool_machine import ToolMachine
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport

PORT = "/dev/cu.usbserial-140"
with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    interface = DftpUniversalInterface(protocol)

    interface.start()

    try:
        tool_machine = ToolMachine(interface)
        tool_machine.run()
    except KeyboardInterrupt:
        pass
    finally:
        interface.stop()