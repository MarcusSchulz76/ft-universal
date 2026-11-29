"""Dorfmade FT Connect – local hardware monitor for DFTP 1.1."""
from __future__ import annotations

import argparse
import asyncio
import logging
import time
from dataclasses import dataclass
from threading import RLock

LOG = logging.getLogger(__name__)
JOG_DURATION_SECONDS = 0.1


@dataclass(frozen=True)
class Snapshot:
    inputs: int
    ex: int
    ey: int


class Simulator:
    """No serial access. Motor indicators show commands, not measured speed."""
    def __init__(self):
        self.motors = [(0, 0)] * 4
        self.inputs = 0
        self.ex = 1224
        self.ey = 940

    def stop_all(self):
        self.motors = [(0, 0)] * 4

    def set_motor(self, number, direction, speed):
        self.motors[number - 1] = (direction, speed)

    def read_inputs(self):
        return self.inputs

    def read_analog_x(self):
        return self.ex

    def read_analog_y(self):
        return self.ey


class MonitorConnection:
    """One owner and one serialized connection; no independent heartbeat.

    Successful sensor requests keep the firmware watchdog alive. A failed
    request closes the connection; never retry a movement command implicitly.
    """
    def __init__(self):
        self.lock = RLock()
        self.owner: str | None = None
        self.transport = None
        self.protocol = None
        self.info = None
        self.simulated = False

    def connect(self, owner: str, port: str, simulated: bool):
        with self.lock:
            if self.owner is not None:
                raise RuntimeError('Another connection is already open. Disconnect it first.')
            self.owner = owner
            self.simulated = simulated
            try:
                if simulated:
                    self.protocol = Simulator()
                    self.info = 'Simulation · DFTP 1.1 · Firmware 1.1'
                else:
                    from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport
                    from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
                    self.transport = DorfmadeSerialTransport(port)
                    self.transport.open()
                    self.protocol = DftpProtocol(self.transport)
                    self.protocol.stop_all()
                    info = self.protocol.get_info()
                    if info.protocol_major != 1 or info.protocol_minor < 1 or info.motor_count != 4:
                        raise RuntimeError('This monitor requires DFTP 1.1+ with four motor outputs.')
                    self.info = (f'DFTP {info.protocol_major}.{info.protocol_minor} · '
                                 f'Firmware {info.firmware_major}.{info.firmware_minor} · '
                                 f'{info.motor_count} motors · {info.digital_input_count} digital · '
                                 f'{info.analog_input_count} analog')
                return self.info
            except Exception:
                self._close_locked()
                raise

    def _require(self, owner):
        if self.owner != owner or self.protocol is None:
            raise RuntimeError('No active connection for this browser.')
        return self.protocol

    def _close_locked(self):
        errors = []
        try:
            if self.protocol is not None:
                self.protocol.stop_all()
        except Exception as exc:
            errors.append(f'STOP_ALL not confirmed: {exc}')
        finally:
            try:
                if self.transport is not None:
                    self.transport.close()
            except Exception as exc:
                errors.append(f'Close failed: {exc}')
            self.protocol = self.transport = self.info = self.owner = None
            self.simulated = False
        return '; '.join(errors)

    def disconnect(self, owner=None):
        with self.lock:
            if owner is not None and owner != self.owner:
                return ''
            return self._close_locked()

    def _call(self, owner, operation):
        with self.lock:
            protocol = self._require(owner)
            try:
                return operation(protocol)
            except Exception as exc:
                cleanup = self._close_locked()
                raise RuntimeError(f'{exc}. Connection closed.' + (f' {cleanup}' if cleanup else '')) from exc

    def poll(self, owner):
        return self._call(owner, lambda p: Snapshot(p.read_inputs(), p.read_analog_x(), p.read_analog_y()))

    def set_motor(self, owner, number, direction, speed):
        if number not in range(1, 5) or direction not in (0, 1, 2) or speed not in (0, 25, 50, 75, 100):
            raise ValueError('Invalid motor command')
        self._call(owner, lambda p: p.set_motor(number, direction, speed))

    def jog_motor(self, owner, number, direction, speed, duration=JOG_DURATION_SECONDS):
        """Brief timed movement, followed by stop of this motor only."""
        if number not in range(1, 5) or direction not in (1, 2) or speed not in (25, 50, 75, 100) or not 0.01 <= duration <= 0.5:
            raise ValueError("Invalid jog command")

        def pulse(p):
            p.set_motor(number, direction, speed)
            try:
                time.sleep(duration)
            finally:
                p.set_motor(number, 0, 0)

        self._call(owner, pulse)

    def stop_all(self, owner):
        self._call(owner, lambda p: p.stop_all())

    def simulate_inputs(self, owner, inputs, ex, ey):
        with self.lock:
            p = self._require(owner)
            if not self.simulated:
                raise RuntimeError('Simulation only')
            p.inputs, p.ex, p.ey = inputs, ex, ey


CONNECTION = MonitorConnection()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='', help='Serial device, e.g. /dev/cu.usbserial-1234')
    parser.add_argument('--web-port', type=int, default=8080)
    parser.add_argument('--simulate', action='store_true')
    args = parser.parse_args()
    from nicegui import app, run, ui

    app.colors(primary='#245c86', secondary='#556675', accent='#e77b36')
    ui.add_head_html('''<style>
    body { background: #f2f5f8; color: #162b3b; }
    .q-card { border: 1px solid #dbe3ea; box-shadow: 0 2px 8px #21384b0a; }
    </style>''', shared=True)

    @ui.page('/')
    def page():
        client = ui.context.client
        owner = client.id
        connected = False
        busy = False
        closing = False
        polling = False
        commands = [(0, 0)] * 4
        extrema = {'EX': [None, None], 'EY': [None, None]}
        motor_widgets = []
        controls = []
        sensor_widgets = {}
        digital_widgets = []
        sim_bits = []

        def show_state():
            status.set_text('CONNECTED · SIMULATION' if connected and simulation.value else 'CONNECTED' if connected else 'DISCONNECTED')
            status.classes(replace='text-positive font-bold' if connected else 'text-grey-7 font-bold')
            connect_button.set_enabled(not connected and not busy and not polling and not closing)
            disconnect_button.set_enabled(connected and not busy)
            port.set_enabled(not connected and not busy)
            simulation.set_enabled(not connected and not busy)
            for control in controls:
                control.set_enabled(connected and not busy and not closing)
            for i, (direction, speed) in enumerate(commands):
                motor_widgets[i].set_text('—' if not connected else 'STOP' if not direction or not speed else f'{"FORWARD" if direction == 1 else "BACKWARD"} · {speed}%')
            sim_panel.set_visibility(bool(simulation.value))
            if not connected:
                for led in digital_widgets:
                    led.set_text('—')
                    led.classes(replace='text-grey-6 text-lg font-mono')
                for value, bounds in sensor_widgets.values():
                    value.set_text('— µs')
                    bounds.set_text('Min — / Max —')
                age.set_text('No live samples')

        async def failure(exc):
            nonlocal connected
            connected = False
            commands[:] = [(0, 0)] * 4
            error.set_text(str(exc) + ' · Motor state unknown; isolate motor power if necessary.')
            await run.io_bound(CONNECTION.disconnect, owner)

        async def connect():
            nonlocal connected, busy
            if busy or polling or closing or connected:
                return
            if not simulation.value and not (port.value or '').strip():
                error.set_text('Enter a serial device path.')
                return
            busy = True
            show_state()
            try:
                text = await run.io_bound(CONNECTION.connect, owner, (port.value or '').strip(), bool(simulation.value))
                if closing:
                    await run.io_bound(CONNECTION.disconnect, owner)
                    return
                connected = True
                info.set_text(text)
                error.set_text('')
                reset_extrema()
            except Exception as exc:
                await failure(exc)
            finally:
                busy = False
                show_state()

        async def disconnect():
            nonlocal connected, busy
            if busy:
                return
            busy = True
            connected = False
            show_state()
            try:
                message = await run.io_bound(CONNECTION.disconnect, owner)
                error.set_text(message + ' · Isolate motor power if necessary.' if message else '')
                info.set_text('No device connected')
                commands[:] = [(0, 0)] * 4
            finally:
                busy = False
                show_state()

        async def client_left():
            nonlocal closing, connected
            closing = True
            connected = False
            commands[:] = [(0, 0)] * 4
            await run.io_bound(CONNECTION.disconnect, owner)

        def client_returned():
            nonlocal closing
            closing = False
            if not connected:
                info.set_text('No device connected')
            show_state()

        async def action(fn, *values):
            nonlocal busy
            if busy or not connected or closing:
                return False
            busy = True
            show_state()
            try:
                await run.io_bound(fn, owner, *values)
                return True
            except Exception as exc:
                await failure(exc)
                return False
            finally:
                busy = False
                show_state()

        async def motor_command(number, direction, speed):
            if await action(CONNECTION.set_motor, number, direction, speed):
                commands[number - 1] = (direction, speed)
                show_state()

        async def motor_jog(number, direction, speed, duration):
            if await action(CONNECTION.jog_motor, number, direction, speed, duration):
                commands[number - 1] = (0, 0)
                show_state()

        async def stop_all():
            if await action(CONNECTION.stop_all):
                commands[:] = [(0, 0)] * 4
                show_state()

        def reset_extrema():
            for name in extrema:
                extrema[name] = [None, None]
                if name in sensor_widgets:
                    sensor_widgets[name][1].set_text('Min — / Max —')

        async def poll():
            nonlocal polling
            if busy or polling or not connected or closing:
                return
            polling = True
            try:
                # Require an actual browser round trip before sending further
                # watchdog-refreshing serial requests. No background heartbeat.
                ack = await client.run_javascript('return 1', timeout=0.6)
                if ack != 1 or closing or not connected:
                    raise RuntimeError('Browser connection lost')
                if busy:
                    return
                if simulation.value:
                    bits = sum((1 << i) for i, switch in enumerate(sim_bits) if switch.value)
                    await run.io_bound(CONNECTION.simulate_inputs, owner, bits, int(sim_ex.value), int(sim_ey.value))
                sample = await run.io_bound(CONNECTION.poll, owner)
                if not connected or closing:
                    return
                for i, led in enumerate(digital_widgets):
                    high = bool(sample.inputs & (1 << i))
                    led.set_text('1' if high else '0')
                    led.classes(replace=f'text-{ "positive" if high else "grey-6" } text-lg font-mono font-bold')
                for name, reading in [('EX', sample.ex), ('EY', sample.ey)]:
                    lo, hi = extrema[name]
                    extrema[name] = [reading if lo is None else min(lo, reading), reading if hi is None else max(hi, reading)]
                    value, bounds = sensor_widgets[name]
                    value.set_text(f'{reading} µs')
                    bounds.set_text(f'Min {extrema[name][0]} / Max {extrema[name][1]} µs')
                age.set_text(f'Live · {time.strftime("%H:%M:%S")} · 4 Hz nominal')
            except Exception as exc:
                await failure(exc)
                show_state()
            finally:
                polling = False
                show_state()

        def motor_handler(number, direction, speed_control, jog=False):
            async def handler():
                if jog:
                    await motor_jog(number, direction, int(speed_control.value), int(jog_duration.value) / 1000)
                else:
                    await motor_command(number, direction, int(speed_control.value) if direction else 0)
            return handler

        with ui.column().classes('w-full max-w-5xl mx-auto p-4 gap-4'):
            with ui.row().classes('w-full items-center justify-between'):
                with ui.column().classes('gap-0'):
                    ui.label('DORFMADE / FT CONNECT').classes('text-2xl font-bold tracking-wide')
                    ui.label('Interface Monitor  /  1985 meets 2026').classes('text-grey-7')
                status = ui.label('DISCONNECTED')
            with ui.card().classes('w-full p-4'):
                ui.label('01  /  Connection').classes('text-lg font-bold')
                with ui.row().classes('w-full items-center flex-wrap'):
                    port = ui.input('Serial port', value=args.port, placeholder='/dev/cu.usbserial-…').classes('grow min-w-64')
                    simulation = ui.switch('Simulation', value=args.simulate, on_change=lambda _: show_state())
                    connect_button = ui.button('Connect', on_click=connect, icon='usb')
                    disconnect_button = ui.button('Disconnect', on_click=disconnect).props('outline')
                info = ui.label('No device connected').classes('text-grey-7')
                error = ui.label('').classes('text-negative whitespace-pre-wrap')
            with ui.card().classes('w-full p-4'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label('02  /  Motor control').classes('text-lg font-bold')
                    controls.append(ui.button('STOP ALL', icon='stop_circle', color='negative', on_click=stop_all))
                ui.label('Single arrow: timed jog. Double arrow: continuous run. Commands are not measured motor feedback.').classes('text-sm text-grey-7')
                jog_duration = ui.select([50, 100, 200, 500], value=100, label='Jog duration (ms)').classes('w-40')
                controls.append(jog_duration)
                for i in range(1, 5):
                    with ui.row().classes('w-full items-center gap-2 flex-wrap'):
                        ui.label(f'M{i}').classes('text-lg font-bold w-10')
                        speed = ui.select([25, 50, 75, 100], value=100, label='Duty %').classes('w-24')
                        controls.append(speed)
                        controls.append(ui.button(icon='keyboard_double_arrow_left', on_click=motor_handler(i, 2, speed)).props('outline').tooltip('Continuous backward'))
                        controls.append(ui.button(icon='arrow_back', on_click=motor_handler(i, 2, speed, jog=True)).props('outline').tooltip('Jog backward'))
                        controls.append(ui.button(icon='stop', on_click=motor_handler(i, 0, speed)).props('outline').tooltip('Stop'))
                        controls.append(ui.button(icon='arrow_forward', on_click=motor_handler(i, 1, speed, jog=True)).props('outline').tooltip('Jog forward'))
                        controls.append(ui.button(icon='keyboard_double_arrow_right', on_click=motor_handler(i, 1, speed)).props('outline').tooltip('Continuous forward'))
                        motor_widgets.append(ui.label('STOP').classes('font-mono text-sm min-w-32'))
            with ui.card().classes('w-full p-4'):
                ui.label('03  /  Digital inputs').classes('text-lg font-bold')
                with ui.row().classes('w-full justify-between flex-wrap'):
                    for i in range(1, 9):
                        with ui.column().classes('items-center gap-1 min-w-12'):
                            ui.label(f'E{i}').classes('text-grey-7')
                            digital_widgets.append(ui.label('—'))
            with ui.card().classes('w-full p-4'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label('04  /  Analog inputs').classes('text-lg font-bold')
                    controls.append(ui.button('Reset min/max', on_click=reset_extrema).props('outline'))
                with ui.row().classes('w-full gap-8 flex-wrap'):
                    for name in ('EX', 'EY'):
                        with ui.column().classes('grow gap-1'):
                            ui.label(name).classes('text-grey-7 font-bold')
                            value = ui.label('— µs').classes('text-3xl font-mono font-bold')
                            bounds = ui.label('Min — / Max —').classes('text-sm text-grey-7')
                            sensor_widgets[name] = (value, bounds)
                age = ui.label('No live samples').classes('text-sm text-grey-7')
            with ui.card().classes('w-full p-4') as sim_panel:
                ui.label('Simulation inputs · no hardware access').classes('font-bold')
                with ui.row().classes('flex-wrap'):
                    for i in range(1, 9):
                        sim_bits.append(ui.switch(f'E{i}'))
                sim_ex = ui.slider(min=0, max=2500, value=1224).props('label-always').classes('w-full')
                sim_ey = ui.slider(min=0, max=2500, value=940).props('label-always').classes('w-full')
                ui.label('Sliders: EX / EY (µs)').classes('text-grey-7')
            ui.label('Local diagnostic tool · Keep motor power accessible. STOP ALL is not a physical emergency stop.').classes('text-sm text-grey-7')
        client.on_disconnect(client_left)
        client.on_connect(client_returned)
        ui.timer(0.25, poll)
        show_state()

    app.on_shutdown(lambda: CONNECTION.disconnect())
    ui.run(host='127.0.0.1', port=args.web_port, title='Dorfmade FT Connect Monitor', reload=False, show=False)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()
