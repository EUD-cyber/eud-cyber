"""Host logic tests; no root or firewall mutation. Linux standard library only."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[2]/'GUACVM/scripts/nat_manager.py'
spec=importlib.util.spec_from_file_location('nat_manager',PATH)
manager=importlib.util.module_from_spec(spec);spec.loader.exec_module(manager)


class NatHostTests(unittest.TestCase):
    def test_viewer_restart_route_forwards_only_to_capture_broker(self):
        import io
        from types import SimpleNamespace
        body=b'{}';output=io.BytesIO()
        handler=SimpleNamespace(path='/capture/restart-viewer',headers={'Content-Length':str(len(body))},
            rfile=io.BytesIO(body),wfile=output,send_response=lambda _:None,
            send_header=lambda *args:None,end_headers=lambda:None)
        with patch.object(manager,'capture_request',return_value={'restarted':True}) as request, \
             patch.object(manager,'apply') as apply:
            manager.Handler.do_POST(handler)
            request.assert_called_once_with('restart-viewer',{})
            apply.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()),{'restarted':True})

    def test_auto_port_avoids_listeners_live_rules_ranges_and_proposed_reservations(self):
        saved='-A DOCKER -p tcp --dport 3001:3002 -j DNAT --to-destination 1.2.3.4:80\n-A CYBERLAB_DNAT -p tcp --dport 3003 -j DNAT --to-destination 172.20.0.99:80'
        rules=[dict(key='reserved-in-db',externalPort=3004,host='172.20.0.99',port=80),dict(key='new-web',externalPort=None,host='172.20.0.99',port=8123)]
        with patch.object(manager,'run',side_effect=[saved,'LISTEN 0 10 0.0.0.0:3000 0.0.0.0:*']),patch.object(manager,'target_ip',return_value='172.20.0.99'):
            result=manager.validate(rules,allocate=True)
        row=next(r for r in result if r['key']=='new-web')
        self.assertEqual((row['externalPort'],row['port']),(3005,8123))
        self.assertIsNone(rules[1]['externalPort'])

    def test_auto_port_exhaustion_fails_without_side_effects(self):
        saved='-A FOREIGN -p tcp -j REDIRECT --to-ports 80'
        with patch.object(manager,'run',side_effect=[saved,'']):
            with self.assertRaisesRegex(manager.Invalid,'No free external'):
                manager.validate([dict(key='web',externalPort=None,host='172.20.0.99',port=80)],allocate=True)

    def test_unknown_legacy_rules_are_not_silently_taken_over(self):
        with patch.object(manager,'STATE') as state:
            state.exists.return_value=False
            manager.check_initial_ownership('-A CYBERLAB_DNAT -p tcp --dport 3001 -j DNAT --to-destination 172.20.0.20:443')
            with self.assertRaises(manager.Invalid):
                manager.check_initial_ownership('-A CYBERLAB_DNAT -p tcp --dport 3300 -j DNAT --to-destination 172.20.0.99:80')

    def test_conflicts_ranges_multiport_negation_and_foreign_catchall(self):
        for line in ['-A DOCKER -p tcp --dport 3100 -j DNAT --to-destination 1.2.3.4:80',
                     '-A FOREIGN -p tcp --dport 3090:3110 -j REDIRECT --to-ports 80',
                     '-A FOREIGN -p tcp -m multiport --dports 3000,3100,3200 -j DNAT --to-destination 1.2.3.4',
                     '-A FOREIGN -p tcp ! --dport 80 -j REDIRECT --to-ports 80',
                     '-A FOREIGN -p tcp -j DNAT --to-destination 1.2.3.4']:
            self.assertTrue(manager.foreign_port_conflict(line,3100),line)
        self.assertFalse(manager.foreign_port_conflict('-A CYBERLAB_DNAT -p tcp --dport 3100 -j DNAT --to-destination 1.2.3.4',3100))
        self.assertFalse(manager.foreign_port_conflict('-A FOREIGN -p udp --dport 3100 -j DNAT --to-destination 1.2.3.4',3100))

    def test_validation_duplicate_listener_reserved_and_injection(self):
        rule=dict(key='web',externalPort=3100,host='172.20.0.99',port=8080)
        with patch.object(manager,'run',return_value=''),patch.object(manager,'target_ip',return_value='172.20.0.99'):
            self.assertEqual(manager.validate([rule]),[rule])
            for change in [dict(externalPort=True),dict(externalPort=443),dict(externalPort=5432),
                           dict(port=0),dict(key='x;reboot'),dict(extra='x')]:
                with self.assertRaises(manager.Invalid): manager.validate([dict(rule,**change)])
            with self.assertRaises(manager.Invalid): manager.validate([rule,dict(rule,key='other')])
        with patch.object(manager,'run',side_effect=['','LISTEN 0 10 0.0.0.0:3100 0.0.0.0:*']):
            with self.assertRaises(manager.Invalid): manager.validate([rule])

    def test_target_must_route_via_lab_and_ambiguous_dns_rejected(self):
        with patch.object(manager,'run',return_value='[{"dev":"eth0"}]'):
            with self.assertRaises(manager.Invalid): manager.target_ip('192.0.2.1')
        for host in ['127.0.0.1','0.0.0.0','172.20.0.1','1.2.3.4;reboot','::1']:
            with self.assertRaises(manager.Invalid): manager.target_ip(host)
        with patch.object(manager.socket,'getaddrinfo',return_value=[(0,0,0,0,('172.20.0.99',0)),(0,0,0,0,('172.20.0.98',0))]):
            with self.assertRaises(manager.Invalid): manager.target_ip('example.test')

    def test_failed_apply_rolls_back_only_owned_chains_and_does_not_persist(self):
        saved='*nat\n-A CYBERLAB_DNAT -j RETURN\n-A DOCKER -j RETURN\nCOMMIT\n*filter\n-A FOREIGN -j ACCEPT\nCOMMIT\n'
        attempts=[]
        def run(args,text=None):
            if args==['iptables-save']: return saved
            attempts.append((args,text))
            if len(attempts)==2: raise RuntimeError('injected partial table commit')
            return ''
        with patch.object(manager,'validate',return_value=[]),patch.object(manager,'external_ip',return_value='10.0.0.1'),patch.object(manager,'run',side_effect=run),patch.object(manager,'save_state') as save:
            with self.assertRaises(RuntimeError): manager.apply([])
            self.assertEqual(len(attempts),3)
            rollback=attempts[-1][1]
            self.assertIn('CYBERLAB_DNAT',rollback)
            self.assertNotIn('DOCKER',rollback)
            self.assertNotIn('FOREIGN',rollback)
            save.assert_not_called()


if __name__=='__main__': unittest.main(verbosity=2)
