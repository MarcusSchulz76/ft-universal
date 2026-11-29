from enum import Enum

VENDOR_ID = 0x146A


class DeviceType(Enum):

    ROBO_INTERFACE = (0x0001, 64, 17, 21)
    ROBO_CONNECT_BOX = (0x0004, 16, 16, 16)

    def __init__(
            self,
            product_id: int,
            packet_size: int,
            write_size: int,
            read_size: int
    ):
        self.product_id = product_id
        self.packet_size = packet_size
        self.write_size = write_size
        self.read_size = read_size

    @property
    def endpoint_in(self) -> int:
        return 0x81

    @property
    def endpoint_out(self) -> int:
        return 0x01