import pytest

from fischertechnik.protocol.dorfmade.dftp_packet import DftpPacket
from fischertechnik.protocol.dorfmade.dftp_command import DftpCommand


def test_encode_ping_request():
    packet = DftpPacket(
        command=DftpCommand.PING,
        request_id=1,
        payload=b"FT"
    )

    expected = bytes.fromhex(
        "AA 55 02 01 02 46 54 40 F0"
    )

    assert packet.encode() == expected


def test_decode_ping_request():
    data = bytes.fromhex(
        "AA 55 02 01 02 46 54 40 F0"
    )

    assert DftpPacket.decode(data) == DftpPacket(
        DftpCommand.PING, 1, b"FT", False
    )


def test_encode_ping_response():
    packet = DftpPacket(
        command=DftpCommand.PING,
        request_id=1,
        payload=b"\x00FT",
        is_response=True
    )

    expected = bytes.fromhex(
        "AA 55 82 01 03 00 46 54 E6 DD"
    )

    assert packet.encode() == expected


def test_decode_ping_response():
    data = bytes.fromhex(
        "AA 55 82 01 03 00 46 54 E6 DD"
    )

    assert DftpPacket.decode(data) == DftpPacket(
        DftpCommand.PING, 1, b"\x00FT", True
    )


def test_encode_get_info():
    packet = DftpPacket(
        command=DftpCommand.GET_INFO,
        request_id=1
    )

    expected = bytes.fromhex(
        "AA 55 01 01 00 9D C8"
    )

    assert packet.encode() == expected


def test_decode_get_info_response():
    data = bytes.fromhex(
        "AA 55 81 01 0A 00 01 00 01 00 "
        "01 04 08 02 80 2E B4"
    )

    expected = DftpPacket(
        command=DftpCommand.GET_INFO,
        request_id=1,
        payload=bytes.fromhex(
            "00 01 00 01 00 01 04 08 02 80"
        ),
        is_response=True
    )

    assert DftpPacket.decode(data) == expected


def test_decode_invalid_crc():
    data = bytes.fromhex(
        "AA 55 02 01 02 46 54 40 F1"
    )

    with pytest.raises(ValueError):
        DftpPacket.decode(data)


def test_decode_invalid_magic():
    data = bytes.fromhex(
        "AB 55 02 01 02 46 54 40 F0"
    )

    with pytest.raises(ValueError):
        DftpPacket.decode(data)


def test_decode_invalid_length():
    data = bytes.fromhex(
        "AA 55 02 01 03 46 54 40 F0"
    )

    with pytest.raises(ValueError):
        DftpPacket.decode(data)


def test_decode_incomplete_packet():
    data = bytes.fromhex("AA 55 02")

    with pytest.raises(ValueError):
        DftpPacket.decode(data)


def test_encode_decode_roundtrip():
    packet = DftpPacket(
        command=DftpCommand.EXECUTE_SEQUENCE,
        request_id=42,
        payload=bytes.fromhex(
            "64 00 00 00 B8 0B 00 00 "
            "04 00 05 06 0A 09"
        )
    )

    assert DftpPacket.decode(packet.encode()) == packet