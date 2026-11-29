from fischertechnik.protocol.dorfmade.dftp_packet import DftpPacket
from fischertechnik.protocol.dorfmade.dftp_packet_formatter import DftpPacketFormatter
import logging

logger = logging.getLogger(__name__)
def test_request():
    packet = bytearray.fromhex("AA 55 30 01 0E 64 00 00 00 B8 0B 00 00 04 00 05 06 0A 09 C9 86")
    logger.info(DftpPacketFormatter.format(DftpPacket.decode(packet)))

def test_response():
    packet = bytes.fromhex("AA 55 B0 01 01 00 10 71")
    logger.info(DftpPacketFormatter.format(DftpPacket.decode(packet)))
