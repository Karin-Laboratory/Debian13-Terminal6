import unittest
import importlib.util
from pathlib import Path
import sys

_MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts/modem/cunit-modem-control.py"
_SPEC = importlib.util.spec_from_file_location("cunit_modem_control", _MODULE_PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MODULE
_SPEC.loader.exec_module(_MODULE)
ControlError = _MODULE.ControlError
Event = _MODULE.Event
ReadOnlyMonitor = _MODULE.ReadOnlyMonitor
State = _MODULE.State
synthetic_source = _MODULE.synthetic_source


class FakeClock:
    def __init__(self):
        self.value = 10.0

    def __call__(self):
        return self.value


class ControlMonitorTests(unittest.TestCase):
    def test_ready_after_handshake_events(self):
        monitor = ReadOnlyMonitor(synthetic_source(
            Event(State.DRIVER_PRESENT, 1),
            Event(State.STARTING, 2),
            Event(State.HS1, 3),
            Event(State.HS2, 4),
            Event(State.READY, 5),
        ))
        result = monitor.poll_until_ready(5, clock=FakeClock())
        self.assertEqual(result.state, State.READY)
        self.assertEqual(len(monitor.history), 5)

    def test_exception_is_reported(self):
        monitor = ReadOnlyMonitor(synthetic_source(Event(State.EXCEPTION, 1, "HS2 failed")))
        with self.assertRaisesRegex(ControlError, "HS2 failed"):
            monitor.poll_until_ready(5, clock=FakeClock())

    def test_missing_ready_times_out(self):
        monitor = ReadOnlyMonitor(synthetic_source(Event(State.HS1, 1), Event(State.HS2, 2)))
        with self.assertRaisesRegex(TimeoutError, "before MD READY"):
            monitor.poll_until_ready(5, clock=FakeClock())

    def test_nonpositive_timeout_rejected(self):
        monitor = ReadOnlyMonitor(synthetic_source())
        with self.assertRaises(ValueError):
            monitor.poll_until_ready(0, clock=FakeClock())

    def test_invalid_timestamp_rejected(self):
        monitor = ReadOnlyMonitor(synthetic_source(Event(State.HS1, -1)))
        with self.assertRaisesRegex(ValueError, "timestamp"):
            monitor.poll_until_ready(5, clock=FakeClock())


if __name__ == "__main__":
    unittest.main()
