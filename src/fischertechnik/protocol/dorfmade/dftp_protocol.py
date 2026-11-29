import struct
from threading import Lock

from fischertechnik.protocol.dorfmade.dftp_command import DftpCommand
from fischertechnik.protocol.dorfmade.dftp_device_info import DftpDeviceInfo
from fischertechnik.protocol.dorfmade.dftp_interface_type import DftpInterfaceType
from fischertechnik.protocol.dorfmade.dftp_packet import DftpPacket
from fischertechnik.protocol.dorfmade.dftp_sequence_state import DftpSequenceStatus
from fischertechnik.protocol.dorfmade.dftp_status import DftpStatus
from fischertechnik.transport.transport import Transport

MAX_REQUEST_ID = 255


class DftpProtocol:

    def __init__(self, transport: Transport):
        self._lock = Lock()
        self._transport = transport
        self._request_id = 0

    def ping(self, payload: bytes = b"") -> bytes:
        """
        Ping method - ping the connect box
        """
        response = self._request(DftpCommand.PING, payload)
        return response.response_data

    def get_info(self) -> DftpDeviceInfo:
        """
        fetches information for the connected device
        """
        response = self._request(DftpCommand.GET_INFO)
        data = response.response_data
        if len(data) != 9:
            raise ValueError("Invalid GET_INFO response")
        return DftpDeviceInfo(*data[:4],
                              DftpInterfaceType(data[4]),
                              *data[5:])

    def exchange(self, outputs: int) -> int:
        if outputs not in range(0, 256):
            raise ValueError("Invalid outputs value")
        response = self._request(DftpCommand.EXCHANGE, bytes([outputs]))
        if len(response.response_data) != 1:
            raise ValueError("Invalid EXCHANGE response")
        return response.response_data[0]

    def read_inputs(self) -> int:
        read_inputs = self._request(DftpCommand.READ_INPUTS)
        if len(read_inputs.response_data) != 1:
            raise ValueError("Invalid READ_INPUTS response")
        return read_inputs.response_data[0]

    def write_outputs(self, outputs: int) -> None:
        if not 0 <= outputs <= 255:
            raise ValueError("Invalid outputs value")

        self._request(DftpCommand.WRITE_OUTPUTS, bytes([outputs]))

    def stop_all(self) -> None:
        """
        stops all consumer M1-M4 / M8)
        """
        self._request(DftpCommand.STOP_ALL)

    def read_analog_x(self) -> int:
        response = self._request(DftpCommand.READ_ANALOG_X)
        if (len(response.response_data) != 4):
            raise ValueError("Invalid READ_ANALOG_X response")
        return int.from_bytes(response.response_data, byteorder="little", signed=True)

    def read_analog_y(self) -> int:
        response = self._request(DftpCommand.READ_ANALOG_Y)
        if (len(response.response_data) != 4):
            raise ValueError("Invalid READ_ANALOG_Y response")
        return int.from_bytes(response.response_data, byteorder="little", signed=True)

    def execute_sequence(
            self,
            sequence: bytes,
            repeats: int,
            interval_us: int
    ) -> None:
        """
        executes a sequence of steps controlled by the arduino firmware
        """
        if not 1 <= len(sequence) <= 128:
            raise ValueError("Invalid sequence length")

        if not 1 <= repeats <= 0xFFFFFFFF:
            raise ValueError("Invalid repeat count")

        if not 2000 <= interval_us <= 0xFFFFFFFF:
            raise ValueError("Invalid interval")

        header = struct.pack("<IIH", repeats, interval_us, len(sequence))
        self._request(DftpCommand.EXECUTE_SEQUENCE, header + sequence)

    def stop_sequence(self) -> None:
        self._request(DftpCommand.STOP_SEQUENCE)

    def sequence_status(self) -> DftpSequenceStatus:
        response = self._request(DftpCommand.SEQUENCE_STATUS)
        if len(response.response_data) != 5:
            raise ValueError("Invalid SEQUENCE_STATUS response")
        running, executed_steps = struct.unpack(
            "<BI", response.response_data
        )
        return DftpSequenceStatus(running == 1, executed_steps)

    def set_motor(self, motor: int, direction: int, speed: int = 100) -> None:
        # Validate parameters
        if not 1 <= motor <= 4:
            raise ValueError("Invalid motor number")
        if not 0 <= direction <= 2:
            raise ValueError("Invalid motor direction")
        if speed not in (0, 25, 50, 75, 100):
            raise ValueError("Invalid speed value")
        # Send request
        self._request(DftpCommand.SET_MOTOR, bytes([motor, direction, speed]))

    """
    helper methods
    """

    def _next_request_id(self) -> int:
        if self._request_id == MAX_REQUEST_ID:
            self._request_id = 0
        else:
            self._request_id += 1
        return self._request_id

    def _request(
            self,
            command: DftpCommand,
            payload: bytes = b""
    ) -> DftpPacket:

        with self._lock:
            packet = DftpPacket(command, self._next_request_id(), payload)
            self._transport.write(packet.encode())
            response = self._read_packet()

            # validate response
            if not response.is_response:
                raise ValueError("Received packet is no response")
            if response.request_id != packet.request_id:
                raise ValueError("Received does not match request id")
            if response.command != packet.command:
                raise ValueError("Received command does not match requested command")
            if not response.payload:
                raise ValueError("Status byte is missing in response")

            status = DftpStatus(response.payload[0])
            if not status == DftpStatus.OK:
                raise ValueError(f"Response status is not OK: {status.name}")
            return response

    def _read_packet(self) -> DftpPacket:
        header = self._read_exact(5)
        if header[:2] != bytes.fromhex("AA 55"):
            raise ValueError("Wrong packet")

        payload_length = header[4]
        payload_crc = self._read_exact(payload_length + 2)

        return DftpPacket.decode(header + payload_crc)

    def _read_exact(self, size: int) -> bytes:
        result = b""
        while len(result) < size:
            chunk = self._transport.read(size - len(result))
            if not chunk:
                raise TimeoutError("Timeout while reading DFTP packet")
            result += chunk
        return result
