import struct

from .dftp_command import DftpCommand
from .dftp_packet import DftpPacket
from .dftp_status import DftpStatus


class DftpPacketFormatter:

    @staticmethod
    def format(packet: DftpPacket) -> str:

        request_id = packet.request_id

        command_byte = packet.command.value
        is_response = packet.is_response
        if is_response:
            command_byte |= 0x80
        command_hex = f"0x{command_byte:02X}"

        block = "\n"
        block += "DFTP " + (
            "RESPONSE" if is_response else "REQUEST"
        ) + "\n"

        command = packet.command
        block += f"\t Command: {command.name} ({command_hex})\n"

        payload_bytes = packet.payload
        block += f"\t RequestId: {request_id}\n"
        block += f"\t Length: {len(payload_bytes)}\n"

        if is_response:
            block += DftpPacketFormatter.print_response(
                command, payload_bytes
            )

        else:
            block += DftpPacketFormatter.print_payload(
                command, payload_bytes
            )

        return block

    @staticmethod
    def print_payload(command: DftpCommand, payload: bytes) -> str:

        result = "\t Payload:\n"

        match command:

            case DftpCommand.PING:
                result += f"\t\t Data: {payload!r}\n"

            case DftpCommand.WRITE_OUTPUTS | DftpCommand.EXCHANGE:

                if len(payload) != 1:
                    return "\t Invalid output payload\n"

                result += f"\t\t Outputs: {payload[0]:08b}\n"
                result += f"\t\t Hex: 0x{payload[0]:02X}\n"

            case DftpCommand.EXECUTE_SEQUENCE:

                if len(payload) < 10:
                    return "\t Invalid sequence payload\n"

                repeats, interval, length = struct.unpack(
                    "<IIH", payload[:10]
                )

                if len(payload) != 10 + length:
                    return "\t Invalid sequence length\n"

                if not 1 <= length <= 128:
                    return "\t Invalid sequence size\n"

                result += f"\t\t Repeats: {repeats}\n"
                result += f"\t\t Interval: {interval} µs\n"
                result += f"\t\t Length: {length}\n"

                sequence = payload[10:10 + length]

                result += f"\t\t Sequence: {sequence.hex(' ')}\n"

                result += (
                    f"\t\t Total steps: {repeats * length}\n"
                )

                duration = repeats * length * interval / 1_000_000

                result += (
                    f"\t\t Nominal duration: {duration:.3f} s\n"
                )

            case (
            DftpCommand.GET_INFO
            | DftpCommand.READ_INPUTS
            | DftpCommand.READ_ANALOG_X
            | DftpCommand.READ_ANALOG_Y
            | DftpCommand.STOP_ALL
            | DftpCommand.STOP_SEQUENCE
            | DftpCommand.SEQUENCE_STATUS
            ):

                if len(payload) != 0:
                    return "\t Unexpected request payload\n"

                result += "\t\t Empty\n"

        return result

    @staticmethod
    def print_response(command: DftpCommand, payload: bytes) -> str:

        if len(payload) == 0:
            return "\t Missing response status\n"

        result = "\t Payload:\n"

        status_hex = f"0x{payload[0]:02X}"

        try:
            status = DftpStatus(payload[0])
        except ValueError:
            result += f"\t\t Unknown status: {status_hex}\n"
            result += f"\t\t Raw: {payload[1:].hex(' ')}\n"
            return result

        result += f"\t\t Status: {status.name} ({status_hex})\n"

        # Remove status byte
        response_data = payload[1:]

        if status != DftpStatus.OK:
            if response_data:
                result += f"\t\t Raw: {response_data.hex(' ')}\n"
            return result

        match command:

            case DftpCommand.GET_INFO:

                if len(response_data) != 9:
                    return result + "\t\t Invalid GET_INFO response\n"

                interface_type = (
                    "UNIVERSAL_INTERFACE"
                    if response_data[4] == 1
                    else f"UNKNOWN ({response_data[4]})"
                )

                result += (
                    f"\t\t Protocol version: "
                    f"{response_data[0]}.{response_data[1]}\n"
                )

                result += (
                    f"\t\t Firmware version: "
                    f"{response_data[2]}.{response_data[3]}\n"
                )

                result += f"\t\t Interface type: {interface_type}\n"
                result += f"\t\t Motor outputs: {response_data[5]}\n"
                result += f"\t\t Digital inputs: {response_data[6]}\n"
                result += f"\t\t Analog inputs: {response_data[7]}\n"

                result += (
                    f"\t\t Max sequence length: {response_data[8]}\n"
                )

            case DftpCommand.PING:

                result += f"\t\t Echo: {response_data!r}\n"

            case DftpCommand.READ_INPUTS | DftpCommand.EXCHANGE:

                if len(response_data) != 1:
                    return result + "\t\t Invalid input response\n"

                inputs = response_data[0]

                result += f"\t\t Inputs: {inputs:08b}\n"
                result += f"\t\t Hex: 0x{inputs:02X}\n"

                for i in range(8):

                    active = bool(inputs & (1 << i))

                    result += (
                        f"\t\t E{i + 1}: "
                        f"{'HIGH' if active else 'LOW'}\n"
                    )

            case DftpCommand.READ_ANALOG_X | DftpCommand.READ_ANALOG_Y:

                if len(response_data) != 4:
                    return result + "\t\t Invalid analog response\n"

                value = struct.unpack("<i", response_data)[0]

                channel = (
                    "EX"
                    if command == DftpCommand.READ_ANALOG_X
                    else "EY"
                )

                result += f"\t\t {channel}: {value} µs\n"

            case DftpCommand.SEQUENCE_STATUS:

                if len(response_data) != 5:
                    return result + "\t\t Invalid sequence status\n"

                running, steps = struct.unpack(
                    "<BI", response_data
                )

                result += f"\t\t Running: {bool(running)}\n"
                result += f"\t\t Executed steps: {steps}\n"

            case (
            DftpCommand.WRITE_OUTPUTS
            | DftpCommand.STOP_ALL
            | DftpCommand.EXECUTE_SEQUENCE
            | DftpCommand.STOP_SEQUENCE
            ):

                if response_data:
                    result += "\t\t Unexpected response data\n"


        return result
