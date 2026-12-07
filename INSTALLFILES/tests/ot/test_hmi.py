"""Observer lifecycle, real Modbus state changes and read-only HTTP surface."""
import contextlib
import io
import json
from pathlib import Path
import sys
import threading
import unittest
import urllib.request
import urllib.error
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'DOCKERFILES/OT-PROCESS'))
import server
import client
import hmi


class MonitorTests(unittest.TestCase):
    def test_real_process_stop_offline_recovery_and_independent_logs(self):
        now=[1000];out=io.StringIO()
        with contextlib.redirect_stdout(out),server.Server(('127.0.0.1',0),server.Handler) as process:
            process.process=server.Process();thread=threading.Thread(target=process.serve_forever,daemon=True);thread.start()
            host,port=process.server_address;monitor=hmi.Monitor('water-tank',host,port,now=lambda:now[0])
            try:
                monitor.sample();self.assertEqual(monitor.snapshot()['status'],'running')
                client.exchange(host,port,(2,720));now[0]+=1;process.process.step();monitor.sample()
                self.assertEqual(monitor.snapshot()['data']['target'],720)
                client.exchange(host,port,(4,0));now[0]+=1;process.process.step();monitor.sample()
                self.assertEqual(monitor.snapshot()['status'],'stopped')
                now[0]+=6;monitor.sample();self.assertEqual(monitor.snapshot()['status'],'stale')
                def unavailable(*a):raise OSError('blocked')
                monitor.read=unavailable;now[0]+=1;monitor.sample()
                self.assertEqual(monitor.snapshot()['status'],'offline')
                self.assertEqual(monitor.snapshot()['data']['target'],720)
                monitor.read=client.exchange;client.exchange(host,port,(4,1));process.process.step();now[0]+=1;monitor.sample()
                self.assertEqual(monitor.snapshot()['status'],'running')
            finally:process.shutdown();thread.join()
        logs=[json.loads(line) for line in out.getvalue().splitlines()]
        self.assertTrue(any(row['event']=='modbus_write' and row['previous']==[600] and row['values']==[720] and row['source']=='127.0.0.1' for row in logs))
        self.assertTrue(any(row['event']=='process_change' for row in logs))
        self.assertTrue(any(row['event']=='observer_heartbeat' for row in logs))
        self.assertTrue(all('timestamp' in row for row in logs))

    def test_wrong_model_is_not_reported_as_valid_data(self):
        monitor=hmi.Monitor('cooling','fixed-target',1502,read=lambda *a:{'model':1},now=lambda:1000)
        with contextlib.redirect_stdout(io.StringIO()):monitor.sample()
        self.assertEqual(monitor.snapshot()['status'],'offline');self.assertIsNone(monitor.snapshot()['data'])

    def test_stalled_observer_samples_do_not_remain_running(self):
        now=[1000];monitor=hmi.Monitor('water-tank','fixed',502,now=lambda:now[0])
        monitor.status='running';monitor.last_read=1000;now[0]+=9
        self.assertEqual(monitor.snapshot()['status'],'stale')

    def test_http_does_not_accept_control_requests_or_target_urls(self):
        from http.server import ThreadingHTTPServer
        monitor=hmi.Monitor('water-tank','fixed-target',502)
        with ThreadingHTTPServer(('127.0.0.1',0),hmi.Handler) as http:
            http.monitors={'water-tank':monitor};thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:'+str(http.server_address[1])
            try:
                with urllib.request.urlopen(base+'/api/state?target=http://example.invalid') as response:
                    result=json.load(response);self.assertEqual(result['water-tank']['target']['host'],'fixed-target')
                with urllib.request.urlopen(base) as response:self.assertIn("script-src 'self'",response.headers['Content-Security-Policy'])
                for path,method in [('/api/state','POST'),('/../server.py','GET')]:
                    with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(urllib.request.Request(base+path,data=b'{}' if method=='POST' else None,method=method))
            finally:http.shutdown();thread.join()


if __name__=='__main__':unittest.main(verbosity=2)
