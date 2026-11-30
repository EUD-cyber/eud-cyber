"""Select a prepared appliance early; download it only when deploying that VM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

DEFAULT_CONFIG = '/etc/cyberlab/securityonion.json'
CACHE = Path(__file__).resolve().parents[1] / 'IMAGES' / 'SECURITYONION'


def url(value):
    if not isinstance(value, str) or any(ord(c) < 32 for c in value):
        raise ValueError('Ugyldig URL.')
    parsed = urlsplit(value)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise ValueError('Angiv en HTTP/HTTPS-URL uden login eller fragment.')
    return value


def metadata(config):
    if not isinstance(config, dict) or type(config.get('schema')) is not int or config['schema'] != 1:
        raise ValueError('Security Onion imagebeskrivelsen skal have schema=1.')
    for key in ('image_id', 'version'):
        if not isinstance(config.get(key), str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', config[key]):
            raise ValueError('Ugyldigt imagefelt: ' + key)
    if not isinstance(config.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', config['sha256']):
        raise ValueError('Imagebeskrivelsen skal indeholde en SHA256-checksum.')
    if not isinstance(config.get('backup'), str) or not config['backup'] or any(ord(c) < 32 for c in config['backup']):
        raise ValueError('Imagebeskrivelsen mangler backup-sti eller URL.')
    return dict(config)


def descriptor(location):
    if location.startswith(('http://', 'https://')):
        with urlopen(url(location), timeout=30) as response:
            url(response.geturl())
            data = response.read(65537)
            origin = response.geturl()
        if len(data) > 65536:
            raise ValueError('Imagebeskrivelsen er for stor.')
        config = metadata(json.loads(data))
        config['backup'] = url(urljoin(origin, config['backup']))
        if not urlsplit(config['backup']).path.endswith('.vma.zst'):
            raise ValueError('Fjernkilden skal pege på en klargjort .vma.zst-backup, ikke en ISO.')
        return config
    path = Path(location).expanduser()
    if not path.is_file():
        raise ValueError('Security Onion-image er ikke valgt/registreret. Vælg image-kilde i starten af install.sh. '
                         'Et klargjort image skal være tilgængeligt først; se SECURITYONION/README.md.')
    config = metadata(json.loads(path.read_text(encoding='utf-8')))
    if config['backup'].startswith(('http://', 'https://')):
        url(config['backup'])
        if not urlsplit(config['backup']).path.endswith('.vma.zst'):
            raise ValueError('Backup-URL skal ende på .vma.zst.')
    elif not Path(config['backup']).is_absolute() or not config['backup'].endswith('.vma.zst'):
        raise ValueError('Lokal backup skal have en absolut .vma.zst-sti.')
    return config


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def save(config, cache=CACHE, suffix='source'):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{config['sha256']}.{suffix}.json"
    fd, temporary = tempfile.mkstemp(dir=cache, prefix='.image-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(config, stream)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
    return str(path)


def resolve(environ, cache=CACHE, write=print):
    if environ.get('SECURITYONION_IMAGE_SOURCE') == 'Ikke valgt':
        raise ValueError('Intet Security Onion-image valgt. Vælg image-kilde i starten af install.sh. '
                         'Der er ikke oprettet nogen VM.')
    location = environ.get('SECURITYONION_CONFIG') or DEFAULT_CONFIG
    config = descriptor(location)
    if not config['backup'].startswith(('http://', 'https://')):
        if not Path(config['backup']).is_file():
            raise ValueError('Den valgte Security Onion-backup findes ikke: ' + config['backup'])
        return location
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / (config['sha256'] + '.vma.zst')
    if not target.is_file() or digest(target) != config['sha256']:
        write('Henter det valgte Security Onion-image og kontrollerer SHA256...')
        fd, temporary = tempfile.mkstemp(dir=cache, prefix='.download-')
        try:
            checksum = hashlib.sha256()
            deadline = time.monotonic() + 14400
            with os.fdopen(fd, 'wb') as stream, urlopen(url(config['backup']), timeout=30) as response:
                url(response.geturl())
                while True:
                    if time.monotonic() > deadline:
                        raise ValueError('Download af Security Onion-image overskred tidsgrænsen.')
                    block = response.read(8 * 1024 * 1024)
                    if not block: break
                    stream.write(block)
                    checksum.update(block)
                stream.flush()
                os.fsync(stream.fileno())
            if checksum.hexdigest() != config['sha256']:
                raise ValueError('Security Onion SHA256 stemmer ikke. Ingen VM oprettet.')
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary): os.unlink(temporary)
    config['backup'] = str(target.resolve())
    return save(config, cache, 'resolved')


def candidates(manifest, server):
    if not manifest: return []
    plan = json.loads(Path(manifest).read_text(encoding='utf-8'))
    if not isinstance(plan, dict) or not isinstance(plan.get('files'), list):
        raise ValueError('CyberRepo-manifest mangler en gyldig filliste.')
    found = []
    for item in plan.get('files', []):
        if not isinstance(item, dict):
            raise ValueError('Ugyldigt element i CyberRepo-manifest.')
        path = str(item.get('path', ''))
        if re.fullmatch(r'images/securityonion/[^\s]+\.json', path, re.I):
            found.append((path, url(urljoin(server.rstrip('/') + '/', item.get('url') or path))))
    return found


def choose(environ, manifest='', server='', cache=CACHE, read=input, write=print):
    existing = environ.get('SECURITYONION_CONFIG') or DEFAULT_CONFIG
    offered = candidates(manifest, server) if server else []
    write('\nSecurity Onion image-kilde (kun til Security Onion Single VM)')
    write('Et klargjort image kræves. En officiel ISO er ikke en færdig CyberLab-appliance.')
    write('0) Spring over — Security Onion kan ikke installeres i denne kørsel')
    write('1) Lokal imagebeskrivelse (JSON med backup-sti og SHA256)')
    write('2) HTTP/HTTPS-URL til en imagebeskrivelse')
    for index, (label, _) in enumerate(offered, 3): write(f'{index}) CyberRepo: {label}')
    default = '1' if Path(existing).is_file() else '0'
    while True:
        answer = read(f'Vælg Security Onion image-kilde [{default}]: ').strip() or default
        try:
            if answer.lower() in ('q', '0'):
                return dict(config='', source='Ikke valgt', detail='Klargjort image mangler eller er fravalgt')
            if answer == '1':
                location = read(f'Lokal imagebeskrivelse [{existing}]: ').strip() or existing
                config = descriptor(location)
                selected = str(Path(location).expanduser().resolve())
                label = 'Lokal'
            elif answer == '2':
                location = url(read('URL til Security Onion imagebeskrivelse: ').strip())
                config = descriptor(location)
                selected = save(config, cache)
                label = 'URL'
            elif answer.isdigit() and 3 <= int(answer) < len(offered) + 3:
                config = descriptor(offered[int(answer) - 3][1])
                selected = save(config, cache)
                label = 'CyberRepo'
            else:
                raise ValueError('Vælg et af de viste numre.')
            if not config['backup'].startswith(('http://', 'https://')) and not Path(config['backup']).is_file():
                raise ValueError('Den lokale backup findes ikke: ' + config['backup'])
            return dict(config=selected, source=label, detail=f"{config['version']} / {config['backup']}")
        except (ValueError, OSError) as exc:
            write(str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', default='')
    parser.add_argument('--server', default='')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = choose(os.environ, args.manifest, args.server)
    Path(args.output).write_text(json.dumps(result), encoding='utf-8')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as exc:
        print('Security Onion imagevalg stoppet: ' + str(exc), file=sys.stderr)
        sys.exit(1)
