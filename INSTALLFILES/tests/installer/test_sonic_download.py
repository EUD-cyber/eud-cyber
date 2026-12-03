"""Exercise dropped HTTP transfers and safe range recovery with a real server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

SONIC = Path(__file__).resolve().parents[2] / 'SONIC'
sys.path.insert(0, str(SONIC))
spec = importlib.util.spec_from_file_location('sonic_download_install', SONIC / 'install.py')
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


class DownloadTests(unittest.TestCase):
    def exercise(self, mode):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass

            def do_GET(self):
                requests.append(dict(self.headers))
                if mode in ('forbidden', 'unavailable'):
                    self.send_response(403 if mode == 'forbidden' else 503)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                first = len(requests) == 1
                resumed = not first and mode not in ('ignored', 'no-etag')
                self.send_response(206 if resumed else 200)
                if mode != 'no-etag': self.send_header('ETag', '"pinned-image"')
                if resumed:
                    self.send_header('Content-Range', 'bytes 2-5/6' if mode == 'bad-range' else 'bytes 3-5/6')
                self.send_header('Content-Length', '3' if resumed else '6')
                self.end_headers()
                self.wfile.write(b'def' if resumed else b'abc' if first else b'abcdef')
                self.wfile.flush()
                self.close_connection = True

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp, patch.object(install.time, 'sleep'):
                target = Path(tmp) / 'image.part'
                target.write_bytes(b'old-unverified-attempt')
                url = f'http://127.0.0.1:{server.server_port}/image'
                if mode == 'bad-range':
                    with self.assertRaisesRegex(ValueError, 'invalid resume range'):
                        install.download_image(lambda: url, target)
                    self.assertEqual(target.read_bytes(), b'abc')
                elif mode in ('forbidden', 'unavailable'):
                    with self.assertRaises(install.urllib.error.HTTPError):
                        install.download_image(lambda: url, target, attempts=3)
                    self.assertEqual(len(requests), 1 if mode == 'forbidden' else 3)
                else:
                    install.download_image(lambda: url, target)
                    self.assertEqual(target.read_bytes(), b'abcdef')
                    self.assertEqual(len(requests), 2)
                    if mode == 'no-etag': self.assertNotIn('Range', requests[1])
                    else:
                        self.assertEqual(requests[1]['Range'], 'bytes=3-')
                        self.assertEqual(requests[1]['If-Range'], '"pinned-image"')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_dropped_transfer_resumes_matching_object(self): self.exercise('resume')
    def test_server_ignoring_range_replaces_partial_file(self): self.exercise('ignored')
    def test_missing_validator_restarts_instead_of_appending(self): self.exercise('no-etag')
    def test_invalid_range_never_appends(self): self.exercise('bad-range')
    def test_forbidden_is_not_retried(self): self.exercise('forbidden')
    def test_transient_http_failure_has_bounded_retries(self): self.exercise('unavailable')


if __name__ == '__main__': unittest.main()
