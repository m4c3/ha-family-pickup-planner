"""Performance diagnostics must not hide errors."""
import unittest
from test_settings import load

d = load("diagnostics")


class DiagnosticTests(unittest.TestCase):
    def test_measure(self):
        with self.assertLogs(d.__name__, level="DEBUG") as logs:
            with d.measure("example", targets=2):
                pass
        self.assertIn("outcome=ok", logs.output[0])
        self.assertIn("targets", logs.output[0])

    def test_failure(self):
        with self.assertLogs(d.__name__, level="DEBUG") as logs:
            with self.assertRaises(RuntimeError):
                with d.measure("example"):
                    raise RuntimeError("private message")
        self.assertIn("outcome=failed", logs.output[0])
        self.assertNotIn("private message", logs.output[0])

    def test_slow_warning(self):
        with self.assertLogs(d.__name__, level="WARNING") as logs:
            with d.measure("example", slow=0):
                pass
        self.assertIn("duration=", logs.output[0])
