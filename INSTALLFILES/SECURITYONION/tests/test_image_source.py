"""Image selection/download tests; no Proxmox commands or external downloads."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from SECURITYONION import image_source as source


class Response(io.BytesIO):
    def __init__(self, data, location='https://repo.test/images/securityonion/image.json'):
        super().__init__(data)
        self.location = location
    def geturl(self): return self.location


class ImageSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.payload = b'prepared-appliance-fixture'
        self.config = dict(schema=1, image_id='cyberlab-so-001', version='3.4.0',
                           backup='https://repo.test/image.vma.zst',
                           sha256=hashlib.sha256(self.payload).hexdigest())

    def write(self, config):
        path = self.root / 'source.json'
        path.write_text(json.dumps(config))
        return str(path)

    def test_skip_is_explicit_and_prevents_any_download(self):
        with patch.object(source, 'urlopen') as download:
            result = source.choose({}, read=Mock(return_value='0'), write=lambda _: None)
            self.assertEqual(result['source'], 'Ikke valgt')
            with self.assertRaisesRegex(ValueError, 'Intet Security Onion-image valgt'):
                source.resolve({'SECURITYONION_IMAGE_SOURCE': result['source']}, self.root)
            download.assert_not_called()

    def test_legacy_local_registration_is_the_default_when_present(self):
        backup = self.root / 'image.vma.zst'
        backup.write_bytes(self.payload)
        config = dict(self.config, backup=str(backup))
        path = self.write(config)
        read = Mock(side_effect=['', ''])
        result = source.choose({'SECURITYONION_CONFIG': path}, read=read, write=lambda _: None)
        self.assertTrue(Path(result['config']).samefile(path))
        self.assertEqual(result['source'], 'Lokal')
        self.assertIn('[1]', read.call_args_list[0].args[0])

    def test_url_selection_reads_descriptor_but_defers_large_download(self):
        config = dict(self.config, backup='image.vma.zst')
        with patch.object(source, 'urlopen', return_value=Response(json.dumps(config).encode())) as download:
            result = source.choose({}, cache=self.root, read=Mock(side_effect=['2', 'https://repo.test/images/securityonion/image.json']), write=lambda _: None)
            self.assertEqual(download.call_count, 1)
        selected = json.loads(Path(result['config']).read_text())
        self.assertEqual(selected['backup'], 'https://repo.test/images/securityonion/image.vma.zst')
        self.assertFalse(list(self.root.glob('*.vma.zst')))

    def test_cyberrepo_discovers_only_securityonion_descriptors(self):
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps(dict(files=[dict(path='images/ubuntu/a.json'),
            dict(path='images/securityonion/image.vma.zst'), dict(path='images/securityonion/image.json')])))
        self.assertEqual(source.candidates(str(manifest), 'http://repo.test'),
                         [('images/securityonion/image.json', 'http://repo.test/images/securityonion/image.json')])
        with patch.object(source, 'urlopen', return_value=Response(json.dumps(self.config).encode())):
            result = source.choose({}, str(manifest), 'http://repo.test', self.root,
                                   read=Mock(return_value='3'), write=lambda _: None)
        self.assertEqual(result['source'], 'CyberRepo')

    def test_download_verifies_checksum_and_reuses_cache_without_network(self):
        path = self.write(self.config)
        with patch.object(source, 'urlopen', return_value=Response(self.payload, self.config['backup'])) as download:
            resolved = source.resolve({'SECURITYONION_CONFIG': path}, self.root, write=lambda _: None)
            self.assertEqual(download.call_count, 1)
        config = json.loads(Path(resolved).read_text())
        self.assertEqual(Path(config['backup']).read_bytes(), self.payload)
        with patch.object(source, 'urlopen', side_effect=AssertionError('No network for cached image')):
            self.assertEqual(source.resolve({'SECURITYONION_CONFIG': path}, self.root), resolved)

    def test_bad_checksum_or_interrupted_download_has_no_ready_artifact(self):
        path = self.write(self.config)
        with patch.object(source, 'urlopen', return_value=Response(b'wrong', self.config['backup'])):
            with self.assertRaisesRegex(ValueError, 'SHA256'):
                source.resolve({'SECURITYONION_CONFIG': path}, self.root, write=lambda _: None)
        self.assertFalse(list(self.root.glob('*.vma.zst')))
        self.assertFalse(list(self.root.glob('.download-*')))
        with patch.object(source, 'urlopen', side_effect=OSError('connection lost')):
            with self.assertRaises(OSError):
                source.resolve({'SECURITYONION_CONFIG': path}, self.root, write=lambda _: None)
        self.assertFalse(list(self.root.glob('.download-*')))

    def test_missing_registration_is_actionable_and_does_not_create_json(self):
        missing = str(self.root / 'missing.json')
        with self.assertRaisesRegex(ValueError, 'image-kilde i starten'):
            source.resolve({'SECURITYONION_CONFIG': missing}, self.root)
        self.assertFalse(Path(missing).exists())

    def test_iso_credentials_and_control_characters_are_rejected(self):
        for value in ('file:///etc/passwd', 'https://user:password@repo.test/a', 'https://repo.test/a\nb'):
            with self.assertRaises(ValueError): source.url(value)
        with patch.object(source, 'urlopen', return_value=Response(json.dumps(dict(self.config, backup='image.iso')).encode())):
            with self.assertRaisesRegex(ValueError, 'ikke en ISO'):
                source.descriptor('https://repo.test/image.json')

    def test_invalid_menu_choice_retries_and_missing_source_stops_before_lab(self):
        messages = []
        source.choose({}, read=Mock(side_effect=['bad', '0']), write=messages.append)
        self.assertTrue(any('viste numre' in m for m in messages))
        import installer_menu as menu
        import single_vm_install as single
        profiles = {'Big': menu.hardware(ROOT, 'Big', {})}
        read = Mock(return_value='')
        with patch.dict(os.environ, SECURITYONION_IMAGE_SOURCE='Ikke valgt'), \
             patch.object(single.os, 'geteuid', return_value=0, create=True), \
             patch.object(single, 'check_lab_vm') as check, patch.object(single, 'execute_lab_vm') as execute:
            single.install_single_vm(dict(vm='SECURITYONION', profile='Big', role=None), profiles,
                                     read=read, write=messages.append)
        check.assert_not_called()
        execute.assert_not_called()
        self.assertEqual(read.call_count, 1)  # only the return-to-menu prompt
        self.assertTrue(any('Intet Security Onion-image valgt' in m for m in messages))


if __name__ == '__main__': unittest.main()
