"""Transfer totals, stalled-read heartbeat and failure reporting without network."""
import contextlib
import io
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'SONIC'))
from progress import Progress, copy_stream


class ProgressTests(unittest.TestCase):
    def test_known_total_has_percentage_speed_and_eta_unknown_total_has_no_fake_percentage(self):
        p = Progress('Download', 10 * 1024**2)
        p.started = p.updated = 100
        p.done = 2 * 1024**2
        line = p.line(102)
        self.assertIn('20.0%', line)
        self.assertIn('2.0 MiB / 10.0 MiB', line)
        self.assertIn('1.0 MiB/s', line)
        self.assertIn('ETA 00:00:08', line)
        p.total = None
        self.assertNotIn('%', p.line(102))
        self.assertNotIn('ETA', p.line(102))
        self.assertIn('no new data for 12s', p.line(112))

    def test_copy_reports_actual_bytes_and_short_transfer_fails(self):
        output = io.StringIO()
        target = io.BytesIO()
        with contextlib.redirect_stdout(output):
            copy_stream(io.BytesIO(b'a' * 1024**2), target, 'Download', 1024**2)
        self.assertEqual(len(target.getvalue()), 1024**2)
        self.assertIn('100.0%', output.getvalue())
        self.assertIn('finished', output.getvalue())
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaisesRegex(OSError, 'Incomplete transfer'):
            copy_stream(io.BytesIO(b'a'), io.BytesIO(), 'Download', 10)
        self.assertIn('failed', output.getvalue())
        self.assertNotIn('100.0%', output.getvalue())

    def test_heartbeat_reports_while_caller_is_blocked_then_stops(self):
        tick = threading.Event()
        p = Progress('Download', 100, interval=0.01)
        original = p.report
        def report(status=''):
            original(status)
            if not status and threading.current_thread() is p.worker:
                tick.set()
        # __enter__ reports before creating worker; assign a sentinel first.
        p.worker = None
        with contextlib.redirect_stdout(io.StringIO()), patch.object(p, 'report', side_effect=report):
            with p:
                self.assertTrue(tick.wait(2), 'No heartbeat during stalled transfer')
        self.assertFalse(p.worker.is_alive())

    def test_activity_never_invents_percentage(self):
        p = Progress('Disk import', activity=True)
        p.started = 100
        self.assertIn('waiting for task', p.line(130))
        self.assertNotIn('%', p.line(130))
        self.assertIn('elapsed 00:00:30', p.line(130))
        self.assertIn('task completed', p.line(130, 'finished'))


if __name__ == '__main__': unittest.main()
