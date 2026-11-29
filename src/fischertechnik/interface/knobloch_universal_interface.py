
import logging
import threading

from ..motor.motor import Motor, MotorDirection
from ..protocol.knobloch import KnoblochProtocol
from ..sensor.analog_input import AnalogInput
from ..sensor.digital_input import DigitalInput

logger = logging.getLogger(__name__)


class KnoblochUniversalInterface:

    def __init__(self, protocol: KnoblochProtocol):
        self._protocol = protocol

        self._outputs = 0
        self._response: bytes | None = None

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._error: Exception | None = None

        self._motors = {
            number: Motor(self, number)
            for number in range(1, 5)
        }

        self._analog_inputs = {
            number: AnalogInput(self, number)
            for number in range(1, 3)
        }

        self._digital_inputs = {
            number: DigitalInput(self, number)
            for number in range(1, 9)
        }
        self._ready_event = threading.Event()

    def start(self) -> None:
        if self._thread is not None:
            raise RuntimeError("Interface already started")

        self._outputs = 0
        self._response = None
        self._error = None
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._communication_loop,
            name="ft-communication",
            daemon=False
        )

        self._ready_event.clear()
        self._thread.start()
        if not self._ready_event.wait(timeout=3.0):
            self.stop()
            raise TimeoutError("Interface initialization failed")

    def stop(self) -> None:
        self._stop_event.set()

        if self._thread is not None:
            self._thread.join()
            self._thread = None

        logger.info("Interface stopped")

    def _communication_loop(self) -> None:
        logger.info("Communication thread started")

        try:
            while not self._stop_event.is_set():

                with self._lock:
                    outputs = self._outputs

                response = self._protocol.exchange(outputs)

                with self._lock:
                    self._response = response

                self._ready_event.set()

                with self._lock:
                    self._response = response

                self._stop_event.wait(0.01)

        except Exception as exc:
            with self._lock:
                self._error = exc

            logger.exception("Communication failed")

        finally:
            with self._lock:
                self._outputs = 0

            try:
                self._protocol.exchange(0)
            except Exception:
                logger.exception("Unable to stop motors")

            logger.info("Communication thread finished")

    def _check_running(self) -> None:
        if self._error is not None:
            raise RuntimeError(
                "Communication failed"
            ) from self._error

        if (
                self._thread is None
                or not self._thread.is_alive()
                or self._stop_event.is_set()
        ):
            raise RuntimeError("Interface not running")

    def _get_response(self) -> bytes:
        with self._lock:
            self._check_running()

            if self._response is None:
                raise RuntimeError("No response received yet")

            return self._response

    def motor(self, number: int) -> Motor:
        if number not in self._motors:
            raise ValueError("Invalid motor number")

        return self._motors[number]

    def analog(self, number: int) -> AnalogInput:
        if number not in self._analog_inputs:
            raise ValueError("Invalid analog input number")

        return self._analog_inputs[number]

    def digital(self, number: int) -> DigitalInput:
        if number not in self._digital_inputs:
            raise ValueError("Invalid digital input number")

        return self._digital_inputs[number]

    def set_motor(
            self,
            number: int,
            direction: MotorDirection) -> None:

        if not 1 <= number <= 4:
            raise ValueError("Invalid motor number")

        direction = MotorDirection(direction)

        shift = (number - 1) * 2
        mask = 0b11 << shift

        with self._lock:
            self._check_running()
            self._outputs &= ~mask
            self._outputs |= int(direction) << shift

    def stop_all(self) -> None:
        with self._lock:
            self._outputs = 0

    def read_digital(self, number: int) -> bool:
        if not 1 <= number <= 8:
            raise ValueError("Invalid digital input number")

        response = self._get_response()

        return bool(response[1] & (1 << (number - 1)))

    def read_analog(self, number: int) -> int:
        if not 1 <= number <= 2:
            raise ValueError("Invalid analog input number")

        response = self._get_response()

        if number == 1:
            return response[2] | ((response[6] & 0x03) << 8)

        return response[3] | ((response[6] & 0x0C) << 6)

    def set_outputs(self, outputs: int) -> None:
        with self._lock:
            self._outputs = outputs