"""Exercise the portal boundary without SSH, Docker or a lab database."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from flask import Flask

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'GUACVM/topology-api'))
import capture_api as capture


class CaptureAPI(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manifest=Path(self.temp.name)/'capture.json'
        self.patch=patch.object(capture,'MANIFEST',self.manifest)
        self.patch.start();self.addCleanup(self.patch.stop)
        app=Flask(__name__);app.register_blueprint(capture.api)
        app.testing=True;self.client=app.test_client()

    def test_absent_or_invalid_installation_disables_every_operation(self):
        for value in (None,'not json','{"enabled":false}'):
            if value is not None:self.manifest.write_text(value)
            with patch.object(capture.nat_client,'UnixConnection') as helper:
                self.assertFalse(self.client.get('/api/capture').json['enabled'])
                self.assertEqual(self.client.get('/api/capture/ports').status_code,404)
                self.assertEqual(self.client.post('/api/capture/start',json={}).status_code,404)
                helper.assert_not_called()

    def test_only_same_origin_json_can_change_capture(self):
        self.manifest.write_text('{"enabled":true}')
        with patch.object(capture.nat_client,'UnixConnection') as helper:
            self.assertEqual(self.client.post('/api/capture/stop',json={},headers={'Origin':'https://foreign.invalid'}).status_code,403)
            self.assertEqual(self.client.post('/api/capture/stop',data='{}').status_code,415)
            helper.assert_not_called()

    def test_helper_response_and_errors_are_preserved_without_leaking_keys(self):
        self.manifest.write_text('{"enabled":true}')
        with patch.object(capture.nat_client,'UnixConnection') as helper:
            connection=helper.return_value
            response=connection.getresponse.return_value
            response.status=409;response.read.return_value=b'{"error":"NIC mapping changed"}'
            result=self.client.post('/api/capture/start',json={'port':'Ethernet4','direction':'both'},headers={'Origin':'http://localhost'})
            self.assertEqual(result.status_code,409)
            args=connection.request.call_args.args
            self.assertEqual(args[:2],('POST','/capture/start'))
            self.assertEqual(json.loads(args[2]),{'port':'Ethernet4','direction':'both'})
            connection.close.assert_called_once()
            connection.request.side_effect=OSError('private internal detail')
            result=self.client.get('/api/capture/status')
            self.assertEqual(result.status_code,503)
            self.assertNotIn('private',result.json['error'])


if __name__=='__main__':unittest.main()
