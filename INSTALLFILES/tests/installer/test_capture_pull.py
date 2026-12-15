"""Registry rate limits must not abort a fresh GuacVM on the first failure."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('capture_pull_runtime', ROOT/'GUACVM/capture/runtime.py')
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


def result(code, error=''):
    return subprocess.CompletedProcess([], code, stdout='', stderr=error)


class ImagePullTests(unittest.TestCase):
    def test_reported_registry_rate_limit_recovers_with_same_pinned_compose(self):
        failures = [result(1, 'error from registry: retry-after: 440.418µs, allowed: 44000/minute'),
                    result(1, 'TLS handshake timeout'), result(0)]
        with patch.object(runtime.subprocess, 'run', side_effect=failures) as run, \
                patch.object(runtime.time, 'sleep') as sleep:
            runtime.pull_image()
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [5, 10])
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(commands, [commands[0]] * 3)
        self.assertEqual(commands[0], ['docker', 'compose', '-f', str(runtime.ROOT/'compose.json'), 'pull'])

    def test_authentication_and_missing_digest_fail_without_retry(self):
        for error in ('unauthorized: authentication required', 'manifest unknown'):
            with self.subTest(error=error), \
                    patch.object(runtime.subprocess, 'run', return_value=result(1, error)) as run, \
                    patch.object(runtime.time, 'sleep') as sleep:
                with self.assertRaises(subprocess.CalledProcessError):
                    runtime.pull_image()
                self.assertEqual(run.call_count, 1)
                sleep.assert_not_called()

    def test_rate_limit_retries_are_bounded(self):
        with patch.object(runtime.subprocess, 'run', return_value=result(1, 'toomanyrequests')) as run, \
                patch.object(runtime.time, 'sleep') as sleep:
            with self.assertRaises(subprocess.CalledProcessError):
                runtime.pull_image()
        self.assertEqual(run.call_count, 5)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [5, 10, 20, 40])

    def test_deadline_is_shared_by_all_attempts(self):
        with patch.object(runtime.time, 'monotonic', side_effect=[100, 100, 1898]), \
                patch.object(runtime.subprocess, 'run', return_value=result(1, 'retry-after')) as run, \
                patch.object(runtime.time, 'sleep') as sleep:
            with self.assertRaises(TimeoutError):
                runtime.pull_image()
        self.assertEqual(run.call_args.kwargs['timeout'], 1800)
        sleep.assert_not_called()


if __name__ == '__main__':
    unittest.main()
