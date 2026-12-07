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
import capture_files as storage
import io
import struct
from concurrent.futures import ThreadPoolExecutor


def pcap(endian='<',nano=False):
    magic={('<',False):b'\xd4\xc3\xb2\xa1',('>',False):b'\xa1\xb2\xc3\xd4',('<',True):b'\x4d\x3c\xb2\xa1',('>',True):b'\xa1\xb2\x3c\x4d'}[endian,nano]
    return magic+struct.pack(endian+'HHiIII',2,4,0,0,65535,1)+struct.pack(endian+'IIII',0,0,4,4)+b'test'


def pcapng(endian='<'):
    return struct.pack(endian+'IIIHHqI',0x0a0d0d0a,28,0x1a2b3c4d,1,0,-1,28)


class CaptureAPI(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manifest=Path(self.temp.name)/'capture.json'
        self.patch=patch.object(capture,'MANIFEST',self.manifest)
        self.patch.start();self.addCleanup(self.patch.stop)
        patcher=patch.object(storage,'ROOT',Path(self.temp.name)/'files')
        patcher.start();self.addCleanup(patcher.stop)
        app=Flask(__name__);app.register_blueprint(capture.api)
        app.testing=True;self.client=app.test_client()

    def test_absent_or_invalid_installation_disables_every_operation(self):
        for value in (None,'not json','{"enabled":false}'):
            if value is not None:self.manifest.write_text(value)
            with patch.object(capture.nat_client,'UnixConnection') as helper:
                self.assertFalse(self.client.get('/api/capture').json['enabled'])
                self.assertEqual(self.client.get('/api/capture/ports').status_code,404)
                self.assertEqual(self.client.post('/api/capture/start',json={}).status_code,404)
                self.assertEqual(self.client.post('/api/capture/restart-viewer',json={}).status_code,404)
                self.assertEqual(self.client.get('/api/capture/files').status_code,404)
                self.assertEqual(self.client.post('/api/capture/files?name=test.pcap',data=pcap(),content_type='application/octet-stream').status_code,404)
                helper.assert_not_called()
                self.assertFalse(storage.ROOT.exists())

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

    def test_viewer_restart_is_same_origin_post_to_fixed_helper(self):
        self.manifest.write_text('{"enabled":true}')
        with patch.object(capture.nat_client,'UnixConnection') as helper:
            self.assertEqual(self.client.get('/api/capture/restart-viewer').status_code,405)
            self.assertEqual(self.client.post('/api/capture/restart-viewer',json={},headers={'Origin':'https://foreign.invalid'}).status_code,403)
            helper.assert_not_called()
            response=helper.return_value.getresponse.return_value
            response.status=200;response.read.return_value=b'{"restarted":true,"interface":"mirror0"}'
            self.assertTrue(self.client.post('/api/capture/restart-viewer',json={}).json['restarted'])
            self.assertEqual(helper.return_value.request.call_args.args[:3],('POST','/capture/restart-viewer','{}'))

    def upload(self,body=None,name='ping.pcap',**kwargs):
        self.manifest.write_text('{"enabled":true}')
        return self.client.post('/api/capture/files',query_string={'name':name},data=pcap() if body is None else body,
                                content_type='application/octet-stream',**kwargs)

    def test_upload_list_download_delete_and_restart_persistence(self):
        result=self.upload();self.assertEqual(result.status_code,201,result.json)
        record=result.json;identifier=record['id']
        self.assertRegex(record['path'],r'^/captures/[a-f0-9]{32}\.pcap$')
        self.assertEqual(self.client.get('/api/capture/files').json['files'][0]['name'],'ping.pcap')
        # A fresh request/connection reads the on-disk catalog; no process cache.
        self.assertEqual(storage.listing()['files'][0]['id'],identifier)
        downloaded=self.client.get('/api/capture/files/'+identifier)
        self.assertEqual(downloaded.data,pcap());downloaded.close()
        self.assertIn('attachment',downloaded.headers['Content-Disposition'])
        response=self.client.delete('/api/capture/files/'+identifier,json={})
        self.assertEqual(response.status_code,200)
        self.assertEqual(storage.listing()['usedBytes'],0)
        self.assertEqual(self.client.get('/api/capture/files/'+identifier).status_code,404)

    def test_formats_and_invalid_uploads_leave_no_partial_files(self):
        for endian in ('<','>'):
            for nano in (False,True):self.assertEqual(self.upload(pcap(endian,nano)).status_code,201)
            self.assertEqual(self.upload(pcapng(endian),'ping.pcapng').status_code,201)
        for body,name in ((b'not pcap','ping.pcap'),(pcap()[:-1],'ping.pcap'),(pcapng()[:-1],'ping.pcapng'),
                          (pcapng(),'ping.pcap'),(pcap(),'../outside.pcap'),(pcap(),'bad.txt')):
            response=self.upload(body,name);self.assertEqual(response.status_code,400,(name,response.json))
        self.assertFalse(list((storage.ROOT/'content').glob('.*.part')))
        self.assertEqual(len(storage.listing()['files']),6)

    def test_limits_cross_origin_and_filename_safety(self):
        self.assertEqual(self.upload(headers={'Origin':'https://other.invalid'}).status_code,403)
        with patch.object(storage,'MAX_FILE',10):self.assertEqual(self.upload().status_code,413)
        with patch.object(storage,'MAX_TOTAL',10):self.assertEqual(self.upload().status_code,409)
        with patch.object(storage.shutil,'disk_usage',return_value=type('Disk',(),{'free':0})()):
            self.assertEqual(self.upload().status_code,507)
        self.assertEqual(storage.listing()['files'],[])
        result=self.upload(name='<img src=x onerror=alert(1)>.pcap')
        self.assertEqual(result.status_code,201)
        self.assertNotIn('<',result.json['path'])
        self.assertEqual(self.client.delete('/api/capture/files/'+result.json['id'],json={},headers={'Origin':'https://other.invalid'}).status_code,403)

    def test_concurrent_uploads_cannot_exceed_quota(self):
        storage.listing()  # Initialize schema before concurrent requests.
        def upload(n):
            try:storage.upload(str(n)+'.pcap',io.BytesIO(pcap()),len(pcap()));return 201
            except storage.FileError as error:return error.status
        with patch.object(storage,'MAX_TOTAL',len(pcap())),ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(upload,range(2)))
        self.assertEqual(sorted(codes),[201,409])
        self.assertEqual(storage.listing()['usedBytes'],len(pcap()))

    def test_wireshark_saved_capture_is_listed_downloaded_and_deleted(self):
        self.manifest.write_text('{"enabled":true}')
        storage.listing()
        target=storage.ROOT/'saved'/'lesson.pcapng';target.write_bytes(pcapng())
        files=self.client.get('/api/capture/files').json['files']
        self.assertEqual(len(files),1)
        row=files[0];self.assertEqual(row['source'],'wireshark')
        self.assertEqual(row['path'],'/captures/saved/lesson.pcapng')
        response=self.client.get('/api/capture/files/'+row['id'])
        self.assertEqual(response.data,pcapng());response.close()
        with patch.object(storage,'MAX_TOTAL',len(pcapng())):self.assertEqual(self.upload().status_code,409)
        self.assertEqual(self.client.delete('/api/capture/files/'+row['id'],json={}).status_code,200)
        self.assertFalse(target.exists())

    @unittest.skipUnless(sys.platform=='linux','Linux symlink and O_NOFOLLOW checks')
    def test_saved_directory_cannot_export_symlinks(self):
        storage.listing()
        outside=Path(self.temp.name)/'outside.pcap';outside.write_bytes(pcap())
        (storage.ROOT/'saved'/'link.pcap').symlink_to(outside)
        self.assertEqual(storage.listing()['files'],[])
        self.assertEqual(storage.listing()['usedBytes'],0)
        self.assertTrue(outside.exists())


if __name__=='__main__':unittest.main()
