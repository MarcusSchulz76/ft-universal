import usb.core
import usb.util

from .transport import Transport
from fischertechnik.interface.devices import DeviceType, VENDOR_ID


class KnoblochUsbTransport(Transport):

    def __init__(self, device_type: DeviceType):
        self.device_type = device_type
        self.device = None

    def open(self):
        self.device = usb.core.find(
            idVendor=VENDOR_ID,
            idProduct=self.device_type.product_id
        )

        if self.device is None:
            raise ConnectionError(
                f"{self.device_type.name} not found"
            )

        self.device.set_configuration()
        usb.util.claim_interface(self.device, 0)

    def close(self):
        if self.device is not None:
            usb.util.dispose_resources(self.device)
            self.device = None

    def write(self, data: bytes):
        return self.device.write(
            self.device_type.endpoint_out,
            data,
            timeout=1000
        )

    def read(self, size: int) -> bytes:
        return bytes(self.device.read(
            self.device_type.endpoint_in,
            size,
            timeout=1000
        ))

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()