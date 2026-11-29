import time

from scripts.dftp_demo import DftpDemo
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol


class PwmDemo(DftpDemo):

    def run(self, protocol: DftpProtocol) -> None:
        protocol.set_motor(2, 1, 25)

        for _ in range(10):
            time.sleep(0.5)
            protocol.ping()
            print (f"EX: {protocol.read_analog_x()}")
            print (f"EY: {protocol.read_analog_y()}")


if __name__ == "__main__":
    PwmDemo().execute()