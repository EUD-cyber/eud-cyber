"""Standard-library TLS 1.3 client with an application-local certificate import."""
import argparse
from pathlib import Path
import shutil
import socket
import ssl
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['tls', 'mtls', 'import'])
    parser.add_argument('--host', default='192.168.2.25', help='Lab server data-network IP')
    parser.add_argument('--name', default='mtls.lab.test', help='Expected TLS certificate name')
    parser.add_argument('--no-cert', action='store_true', help='Ignore imported client identity')
    args = parser.parse_args()
    supplied, imported = ROOT / 'certs', ROOT / 'client-identity'
    try:
        if args.action == 'import':
            check = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            check.load_cert_chain(supplied / 'client.pem', supplied / 'client-key.pem')
            imported.mkdir(mode=0o700, exist_ok=True)
            for name in ['client.pem', 'client-key.pem']:
                destination = imported / name
                shutil.copyfile(supplied / name, destination)
                destination.chmod(0o600)
            print('Imported into client-identity for this application; OS trust is unchanged.')
            return 0
        context = ssl.create_default_context(cafile=str(supplied / 'ca.pem'))
        context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3
        keylog = ROOT / 'session.keys'
        keylog.touch(mode=0o600, exist_ok=True)
        context.keylog_filename = str(keylog)
        has_identity = not args.no_cert and (imported / 'client.pem').exists()
        if has_identity:
            context.load_cert_chain(imported / 'client.pem', imported / 'client-key.pem')
        print('Client certificate:', 'loaded' if has_identity else 'not loaded')
        port = 8444 if args.action == 'tls' else 8443
        with socket.create_connection((args.host, port), timeout=5) as raw:
            with context.wrap_socket(raw, server_hostname=args.name) as secure:
                print('Server certificate accepted;', secure.version())
                request = f'GET /?case={args.action} HTTP/1.1\r\nHost: {args.name}:{port}\r\nConnection: close\r\n\r\n'
                secure.sendall(request.encode('ascii'))
                response = bytearray()
                while True:
                    chunk = secure.recv(65536)
                    if not chunk:
                        break
                    response.extend(chunk)
                print(response.decode('utf-8', errors='replace'))
                if not response.startswith(b'HTTP/1.1 200'):
                    return 1
        return 0
    except (OSError, ssl.SSLError, ValueError) as error:
        print('REJECTED:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
