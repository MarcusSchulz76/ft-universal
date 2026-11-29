import threading
import logging
from ..motor.motor import Motor, MotorDirection
from ..protocol.dorfmade.dftp_protocol import DftpProtocol
from ..sensor.analog_channel import AnalogChannel

logger = logging.getLogger(__name__)


class DftpUniversalInterface:

    def __init__(self, protocol: DftpProtocol):
        self._protocol = protocol
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._error: Exception | None = None
        self._motors = {
            number: Motor(self, number)
            for number in range(1, 5)
        }

    def set_motor(
            self,
            number: int,
            direction: MotorDirection,
            speed: int = 100
    ) -> None:
         with self._lock:
            self._check_running()
            direction = MotorDirection(direction)
            self._protocol.set_motor(number, direction, speed)

    def motor(self, number: int) -> Motor:
        if number not in self._motors:
            raise ValueError("Invalid motor number")
        return self._motors[number]

    def execute_sequence(
            self,
            sequence: bytes,
            repeat: int = 1,
            interval_us: int = 2500
    ) -> None:
        with self._lock:
            self._check_running()
            self._protocol.execute_sequence(
                sequence, repeat, interval_us
            )
    def stop_sequence(self) -> None:
        with self._lock:
            self._check_running()
            self._protocol.stop_sequence()

    def sequence_status(self):
        with self._lock:
            self._check_running()
            return self._protocol.sequence_status()

    def stop_all(self) -> None:
        with self._lock:
            self._protocol.stop_all()

    def read_digital(self, number: int) -> bool:
        if not 1 <= number <= 8:
            raise ValueError("Invalid digital input")
        with self._lock:
            self._check_running()
            inputs = self._protocol.read_inputs()
        return bool(inputs & (1 << (number - 1)))

    def read_analog(self, channel: AnalogChannel) -> int:
        channel = AnalogChannel(channel)

        with self._lock:
            self._check_running()

            match channel:
                case AnalogChannel.EX:
                    return self._protocol.read_analog_x()
                case AnalogChannel.EY:
                    return self._protocol.read_analog_y()
                case _:
                    raise ValueError(f"Unsupported analog channel: {channel.name}")

    """
    helper methods
    """

    def _heartbeat_loop(self) -> None:
        try:
            while not self._stop_event.is_set():
                self._protocol.ping()
                self._stop_event.wait(0.5)

        except Exception as exc:
            self._error = exc
            self._stop_event.set()

    def start(self) -> None:
        if self._thread is not None:
            raise RuntimeError("Interface already started")

        self._error = None
        self._stop_event.clear()

        self._protocol.ping()
        self.stop_all()

        self._thread = threading.Thread(
            target=self._heartbeat_loop,
            name="dftp-heartbeat",
            daemon=False
        )

        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        if self._thread is not None:
            self._thread.join()
            self._thread = None

        self.stop_all()
        logger.info("Interface stopped")

        def _check_running(self) -> None:
            error = self._error

            if error is not None:
                raise RuntimeError("Communication failed") from error

            if (
                    self._thread is None
                    or not self._thread.is_alive()
                    or self._stop_event.is_set()
            ):
                raise RuntimeError("Interface not running")

    def _check_running(self) -> None:
        error = self._error

        if error is not None:
            raise RuntimeError("Communication failed") from error

        if (
                self._thread is None
                or not self._thread.is_alive()
                or self._stop_event.is_set()
        ):
            raise RuntimeError("Interface not running")
