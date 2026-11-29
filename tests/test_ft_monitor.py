import unittest
from unittest.mock import patch
from ft_monitor import MonitorConnection


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.connection = MonitorConnection()
        self.connection.connect('browser', '', True)

    def tearDown(self):
        self.connection.disconnect()

    def test_motor_and_stop(self):
        c = self.connection
        c.set_motor('browser', 2, 1, 50)
        c.set_motor('browser', 1, 2, 25)
        self.assertEqual(c.protocol.motors, [(2, 25), (1, 50), (0, 0), (0, 0)])
        c.set_motor('browser', 2, 0, 0)
        self.assertEqual(c.protocol.motors[0], (2, 25))
        c.stop_all('browser')
        self.assertEqual(c.protocol.motors, [(0, 0)] * 4)

    def test_jog_stops_only_selected_motor(self):
        c = self.connection
        c.set_motor("browser", 2, 1, 50)
        with patch("ft_monitor.time.sleep") as sleep:
            sleep.side_effect = lambda duration: self.assertEqual(c.protocol.motors[0], (2, 75))
            c.jog_motor("browser", 1, 2, 75, 0.1)
            sleep.assert_called_once_with(0.1)
        self.assertEqual(c.protocol.motors, [(0, 0), (1, 50), (0, 0), (0, 0)])

    def test_jog_stop_failure_closes_connection(self):
        c = self.connection
        p = c.protocol
        original = p.set_motor
        def fail_stop(number, direction, speed):
            if direction == 0:
                raise TimeoutError("Stop failed")
            original(number, direction, speed)
        p.set_motor = fail_stop
        with patch("ft_monitor.time.sleep"), self.assertRaises(RuntimeError):
            c.jog_motor("browser", 1, 1, 100)
        self.assertIsNone(c.owner)
        self.assertEqual(p.motors, [(0, 0)] * 4)

    def test_sensor_values(self):
        c = self.connection
        c.simulate_inputs('browser', 0x81, 216, 2201)
        s = c.poll('browser')
        self.assertEqual((s.inputs, s.ex, s.ey), (0x81, 216, 2201))

    def test_exclusive_owner(self):
        c = self.connection
        with self.assertRaises(RuntimeError):
            c.connect('other', '', True)
        with self.assertRaises(RuntimeError):
            c.set_motor('other', 1, 1, 100)
        c.disconnect('other')
        self.assertEqual(c.owner, 'browser')

    def test_failure_stops_and_closes(self):
        c = self.connection
        p = c.protocol
        c.set_motor('browser', 1, 1, 100)
        def fail():
            raise TimeoutError('Test failure')
        p.read_analog_x = fail
        with self.assertRaises(RuntimeError):
            c.poll('browser')
        self.assertEqual(p.motors, [(0, 0)] * 4)
        self.assertIsNone(c.owner)
        with self.assertRaises(RuntimeError):
            c.set_motor('browser', 1, 1, 100)

    def test_disconnect_stops(self):
        c = self.connection
        p = c.protocol
        c.set_motor('browser', 1, 1, 100)
        c.disconnect('browser')
        self.assertEqual(p.motors, [(0, 0)] * 4)
        self.assertIsNone(c.owner)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.connection.set_motor('browser', 1, 1, 12)
        with self.assertRaises(ValueError):
            self.connection.set_motor('browser', 5, 1, 100)


if __name__ == '__main__':
    unittest.main()
