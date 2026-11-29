import time

from scripts.dftp_demo import DftpDemo
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol


class PwmDemo(DftpDemo):

    def run(self, protocol: DftpProtocol) -> None:
        protocol.set_motor(2, 1, 25)

        # No heartbeat - watchdog must stop the motor
        time.sleep(10)

if __name__ == "__main__":
    PwmDemo().execute()