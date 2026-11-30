import time

from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.models.tower_of_hanoi.hanoi_state import HanoiState
from fischertechnik.models.tower_of_hanoi.toh_settings import Settings
from fischertechnik.motor.motor import MotorDirection
from fischertechnik.sensor.analog_channel import AnalogChannel


class TowerOfHanoi:
    def __init__(self, interface: DftpUniversalInterface):
        self.NUMBER_OF_DISC = 3
        self._state = HanoiState.CALIBRATING
        self._start_pressed_at = None
        self._start_armed = False
        self._confirm_pressed = False
        self._confirm_start = None
        self._positions_reset = False
        self._interface = interface
        self._position = 1
        self._raise_started_at = None
        self._move_started_at = None
        self._lower_started_at = None
        self._magnet_started_at = None
        self._release_phase = 0
        self._setting = Settings()
        self._source = None
        self._target = None

    SAFE_Z_THRESHOLD = 1400  # Beispielwert, noch ermitteln
    MOTOR_X = 1
    MOTOR_Z = 2
    MOTOR_MAGNET = 3
    MOTOR_TIMEOUT = 10.0  # Sekunden, zunächst als Testwert

    SENSOR_X = AnalogChannel.EY
    SENSOR_Z = AnalogChannel.EX

    BUTTON_CONTACT = 1
    BUTTON_TOP_LIMIT = 2

    BUTTON_LEFT = 3
    BUTTON_RIGHT = 4
    BUTTON_UP = 6
    BUTTON_DOWN = 5
    BUTTON_CONFIRM = 7

    X_TOLERANCE = 15
    X_TIMEOUT = 10.0
    X_SPEED = 75

    # Reverse-polarity release pulse (tune on the actual hardware).
    DEMAGNETIZE_SETTLE_SECONDS = 0.10
    DEMAGNETIZE_PULSE_SECONDS = 0.10
    DEMAGNETIZE_RELEASE_SECONDS = 0.30
    DEMAGNETIZE_SPEED = 25

    def control_horizontal(self):
        """
        left increases, right decreases EY
        """
        left = self._interface.read_digital(self.BUTTON_LEFT)
        right = self._interface.read_digital(self.BUTTON_RIGHT)
        z = self._interface.read_analog(self.SENSOR_Z)

        direction = MotorDirection.STOP

        if z >= self.SAFE_Z_THRESHOLD:
            if left and not right:
                direction = MotorDirection.BACKWARD
            elif right and not left:
                direction = MotorDirection.FORWARD
        self._interface.set_motor(self.MOTOR_X, direction, 75)

    def control_vertical(self):
        up = self._interface.read_digital(self.BUTTON_UP)
        down = self._interface.read_digital(self.BUTTON_DOWN)

        top = self._interface.read_digital(self.BUTTON_TOP_LIMIT)
        contact = self._interface.read_digital(self.BUTTON_CONTACT)

        if up and not down and not top:
            direction = MotorDirection.BACKWARD
        elif down and not up and not contact:
            direction = MotorDirection.FORWARD
        else:
            direction = MotorDirection.STOP
        self._interface.set_motor(
            self.MOTOR_Z, direction, 75)

    def move_to_position(self, position: int) -> bool:
        target = getattr(self._setting, f"position{position}")

        if target is None:
            self._interface.stop_all()
            self._state = HanoiState.ERROR
            print(f"ERROR: Position {position} not calibrated")
            return False

        current = self._interface.read_analog(self.SENSOR_X)
        z = self._interface.read_analog(self.SENSOR_Z)

        # Safety: only move horizontally when Z is high enough
        if z < self.SAFE_Z_THRESHOLD:
            self._interface.stop_all()
            self._state = HanoiState.ERROR
            print("ERROR: Z-axis below safe height")
            return False

        if self._move_started_at is None:
            self._move_started_at = time.monotonic()
            print(f"Moving to position {position}: {current} -> {target}")

        # Target reached
        if abs(current - target) <= self.X_TOLERANCE:
            self._interface.set_motor(
                self.MOTOR_X, MotorDirection.STOP, 0
            )
            self._move_started_at = None
            print(f"Position {position} reached: X={current}")
            return True

        # Timeout
        if time.monotonic() - self._move_started_at >= self.X_TIMEOUT:
            self._interface.stop_all()
            self._move_started_at = None
            self._state = HanoiState.ERROR
            print(f"ERROR: X-axis timeout at position {position}")
            return False

        # EY decreases when moving right
        direction = (
            MotorDirection.BACKWARD
            if current > target
            else MotorDirection.FORWARD
        )

        self._interface.set_motor(
            self.MOTOR_X, direction, self.X_SPEED
        )

        return False

    def lower_arm(self, next_state: HanoiState) -> None:
        contact = self._interface.read_digital(self.BUTTON_CONTACT)

        if contact:
            self._interface.set_motor(
                self.MOTOR_Z, MotorDirection.STOP, 0
            )
            self._lower_started_at = None
            self._state = next_state
            return

        if self._lower_started_at is None:
            self._lower_started_at = time.monotonic()

        if time.monotonic() - self._lower_started_at >= self.MOTOR_TIMEOUT:
            self._interface.stop_all()
            self._state = HanoiState.ERROR
            print("ERROR: Z-axis lowering timeout")
            return

        self._interface.set_motor(
            self.MOTOR_Z, MotorDirection.FORWARD, 50
        )

    def save_position(self) -> None:
        confirm = self._interface.read_digital(self.BUTTON_CONFIRM)

        if confirm and not self._confirm_pressed:
            self._confirm_start = time.monotonic()
            self._positions_reset = False

        if confirm and not self._positions_reset:
            if time.monotonic() - self._confirm_start >= 2.0:
                self._setting.position1 = None
                self._setting.position2 = None
                self._setting.position3 = None
                self._raise_started_at = None

                self._position = 1
                self._positions_reset = True
                self._state = HanoiState.CALIBRATING

                self._start_pressed_at = None
                self._start_armed = False

                self._interface.stop_all()
                print("Teach-in reset")
                self.blink(4, 50000)

        if not confirm and self._confirm_pressed:
            if (
                    not self._positions_reset
                    and self._state == HanoiState.CALIBRATING
                    and self._position <= 3
            ):
                cur_pos = self._interface.read_analog(self.SENSOR_X)

                match self._position:
                    case 1:
                        self._setting.position1 = cur_pos
                    case 2:
                        self._setting.position2 = cur_pos
                    case 3:
                        self._setting.position3 = cur_pos

                print(f"Position {self._position}: {cur_pos}")
                self.blink(self._position)
                self._position += 1

                if self._position == 4:
                    self._state = HanoiState.WAITING_FOR_START
                    print("Teach-in complete")

        self._confirm_pressed = confirm

    def blink(self, repeats: int, intervall: int = 250_000) -> None:
        self._interface.stop_all()

        self._interface.execute_sequence(
            bytes([0x10, 0x00]),
            repeats,
            intervall
        )

        while True:
            status = self._interface.sequence_status()

            if not status.running:
                break

            time.sleep(0.05)

        self._interface.stop_all()

    def update_start(self) -> bool:
        if self._state != HanoiState.WAITING_FOR_START:
            return False

        left = self._interface.read_digital(self.BUTTON_LEFT)
        right = self._interface.read_digital(self.BUTTON_RIGHT)

        now = time.monotonic()

        if left and right:
            if self._start_pressed_at is None:
                self._start_pressed_at = now

            if now - self._start_pressed_at >= 1.0:
                self._start_armed = True

        elif not left and not right:
            if self._start_armed:
                self._start_armed = False
                self._start_pressed_at = None
                self._state = HanoiState.READY
                self.solve(self.NUMBER_OF_DISC,1,3) # Test run; replace with next Hanoi move later.
                return True

            self._start_pressed_at = None

        else:
            self._start_pressed_at = None
            self._start_armed = False

        return False

    def raise_arm(self, next_state: HanoiState) -> None:
        top = self._interface.read_digital(self.BUTTON_TOP_LIMIT)

        # Upper limit reached
        if top:
            self._interface.set_motor(
                self.MOTOR_Z, MotorDirection.STOP, 0
            )
            self._raise_started_at = None

            print(f"Arm raised, moving to {next_state}")
            self._state = next_state
            return

        # Start raising
        if self._raise_started_at is None:
            self._raise_started_at = time.monotonic()
            print("Raising arm")

        # Timeout protection
        if time.monotonic() - self._raise_started_at >= self.MOTOR_TIMEOUT:
            self._interface.stop_all()
            self._raise_started_at = None
            self._state = HanoiState.ERROR
            print("ERROR: Z-axis timeout")
            return

        # Move Z axis upward
        self._interface.set_motor(
            self.MOTOR_Z, MotorDirection.BACKWARD, 75
        )

    def move_disc(self, source: int, target: int) -> None:
        if source not in (1, 2, 3) or target not in (1, 2, 3):
            raise ValueError("Invalid position")

        if source == target:
            raise ValueError("Source and target must differ")

        if self._state != HanoiState.READY:
            raise RuntimeError("Robot is busy")

        self._source = source
        self._target = target
        self._state = HanoiState.RAISING_ARM


    def solve(self, count: int, source: int, target: int) -> None:
        if self._state != HanoiState.READY:
            raise RuntimeError("Robot is busy")

        auxiliary = 6 - source - target

        self._moves = []

        def hanoi(n: int, src: int, dst: int, aux: int):
            if n == 0:
                return

            hanoi(n - 1, src, aux, dst)
            self._moves.append((src, dst))
            hanoi(n - 1, aux, dst, src)

        hanoi(count, source, target, auxiliary)

        print(f"Hanoi: {count} discs, {len(self._moves)} moves")
    def run(self):
        previous_state = None

        try:
            while True:
                self.save_position()
                if self._state != previous_state:
                    print(f"Hanoi state: {self._state.name}")
                    previous_state = self._state

                match self._state:
                    case HanoiState.CALIBRATING:
                        self.control_horizontal()
                        self.control_vertical()

                    case HanoiState.WAITING_FOR_START:
                        self._interface.set_motor(
                            self.MOTOR_X, MotorDirection.STOP, 0
                        )
                        self._interface.set_motor(
                            self.MOTOR_Z, MotorDirection.STOP, 0
                        )
                        self.update_start()

                    case HanoiState.RAISING_ARM:
                        self.raise_arm(HanoiState.MOVING_TO_SOURCE)

                    case HanoiState.LOWERING_FOR_PICKUP:
                        self.lower_arm(HanoiState.MAGNET_ON)

                    case HanoiState.MAGNET_ON:
                        self._interface.set_motor(
                            self.MOTOR_MAGNET, MotorDirection.FORWARD, 75
                        )
                        self._magnet_started_at = time.monotonic()
                        self._state = HanoiState.WAITING_FOR_MAGNET

                    case HanoiState.WAITING_FOR_MAGNET:
                        if time.monotonic() - self._magnet_started_at >= 0.3:
                            self._state = HanoiState.RAISING_WITH_DISC

                    case HanoiState.RAISING_WITH_DISC:
                        self.raise_arm(HanoiState.MOVING_TO_TARGET)

                    case HanoiState.LOWERING_FOR_DROP:
                        self.lower_arm(HanoiState.MAGNET_OFF)

                    case HanoiState.MAGNET_OFF:
                        # Stop the holding field before applying a reverse pulse.
                        self._interface.set_motor(
                            self.MOTOR_MAGNET, MotorDirection.STOP, 0
                        )
                        self._release_phase = 0
                        self._magnet_started_at = time.monotonic()
                        self._state = HanoiState.WAITING_FOR_RELEASE

                    case HanoiState.WAITING_FOR_RELEASE:
                        elapsed = time.monotonic() - self._magnet_started_at

                        if self._release_phase == 0:
                            # Brief off-time between the two polarities.
                            if elapsed >= self.DEMAGNETIZE_SETTLE_SECONDS:
                                self._interface.set_motor(
                                    self.MOTOR_MAGNET,
                                    MotorDirection.BACKWARD,
                                    self.DEMAGNETIZE_SPEED,
                                )
                                self._release_phase = 1
                                self._magnet_started_at = time.monotonic()

                        elif self._release_phase == 1:
                            # End the reverse pulse; never raise with M3 powered.
                            if elapsed >= self.DEMAGNETIZE_PULSE_SECONDS:
                                self._interface.set_motor(
                                    self.MOTOR_MAGNET, MotorDirection.STOP, 0
                                )
                                self._release_phase = 2
                                self._magnet_started_at = time.monotonic()

                        elif self._release_phase == 2:
                            if elapsed >= self.DEMAGNETIZE_RELEASE_SECONDS:
                                self._state = HanoiState.RAISING_AFTER_DROP

                    case HanoiState.RAISING_AFTER_DROP:
                        self.raise_arm(HanoiState.READY)

                    case HanoiState.MOVING_TO_SOURCE:
                        if self.move_to_position(self._source):
                            self._state = HanoiState.LOWERING_FOR_PICKUP

                    case HanoiState.MOVING_TO_TARGET:
                        if self.move_to_position(self._target):
                            self._state = HanoiState.LOWERING_FOR_DROP

                    case HanoiState.READY:
                        if self._moves:
                            source, target = self._moves.pop(0)
                            print(f"Next move: {source} -> {target}")
                            self.move_disc(source, target)
                    case HanoiState.ERROR:
                        self._interface.stop_all()

                time.sleep(0.05)

        finally:
            self._interface.stop_all()
