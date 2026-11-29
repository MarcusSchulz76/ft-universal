from time import sleep

from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface

class ToolMachine:
    def __init__(self, interface: DftpUniversalInterface):
        self._interface = interface
        self._rotation=interface.motor(1)
        self._lift=interface.motor(2)
        self._lift_top=5 #E5
        self._lift_down=4 #E4
        self._next_position=3 # E3



    def init(self):
        self.lift_up()
        self.next_material()
    def lift_up(self):
        if not self.lift_idle():
            self._lift.backward()
            try:
                while not self.lift_idle():
                    sleep(0.01)

            finally:
                self._lift.stop()
    def lift_down(self):
        if not self.lift_working():
            self._lift.forward()
            try:
                while not self.lift_working():
                    sleep(0.01)

            finally:
                self._lift.stop()


    def lift_idle(self) -> bool:
        return self._interface.read_digital(self._lift_top)

    def lift_working(self) -> bool:
        return self._interface.read_digital(self._lift_down)

    def material_in_position(self) -> bool:
        return self._interface.read_digital(self._next_position)

    def next_material(self) -> None:
        self._rotation.forward()

        try:
            # Aktuelle Position verlassen
            while self.material_in_position():
                sleep(0.01)

            # Nächste Position erreichen
            while not self.material_in_position():
                sleep(0.01)

        finally:
            self._rotation.stop()

    def run(self) -> None:
            self.init()
            while True:
                self.lift_down()
                sleep(1)
                self.lift_up()
                sleep(1)
                self.next_material()
                sleep(1)
