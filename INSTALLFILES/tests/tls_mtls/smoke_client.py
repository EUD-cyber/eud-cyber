import datetime
import ipaddress
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

root = Path(__file__).resolve().parents[3]
def identity(name, ca=None, server=False):
    key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)])
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(ca[1].subject if ca else subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(minutes=1))
            .not_valid_after(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=not bool(ca),path_length=0 if not ca else None),critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=not bool(ca),crl_sign=not bool(ca),encipher_only=False,decipher_only=False),critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False))
    if ca:
        cert=cert.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca[0].public_key()),critical=False)
        cert=cert.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH]),critical=False)
    if server:
        cert=cert.add_extension(x509.SubjectAlternativeName([x509.DNSName('mtls.lab.test'),x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False)
    return key,cert.sign(ca[0] if ca else key,hashes.SHA256())

with tempfile.TemporaryDirectory() as directory:
    work=Path(directory);certs=work/'certs';certs.mkdir()
    shutil.copyfile(root/'INSTALLFILES/TESTFILES/TLS-MTLS/client.py',work/'client.py')
    ca=identity('Test CA');server=identity('mtls.lab.test',ca,True);client=identity('lab-client',ca)
    def write(name,item):
        (certs/(name+'.pem')).write_bytes(item[1].public_bytes(serialization.Encoding.PEM))
        (certs/(name+'-key.pem')).write_bytes(item[0].private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    write('ca',ca);write('server',server);write('client',client)
    stop=threading.Event();listeners=[];threads=[];peers=[];failures=[]
    def serve(listener,mutual):
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version=context.maximum_version=ssl.TLSVersion.TLSv1_3
        context.load_cert_chain(certs/'server.pem',certs/'server-key.pem')
        if mutual:
            context.verify_mode=ssl.CERT_REQUIRED;context.load_verify_locations(certs/'ca.pem')
        listener.settimeout(.2)
        while not stop.is_set():
            try: raw,_=listener.accept()
            except socket.timeout: continue
            try:
                with context.wrap_socket(raw,server_side=True) as conn:
                    conn.settimeout(3);conn.recv(65536)
                    peers.append((mutual,(conn.getpeercert() or {}).get('subject')))
                    conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 17\r\nConnection: close\r\n\r\nCYBERLAB-TLS-MTLS\n')
            except (OSError,ssl.SSLError) as error:
                failures.append((mutual,getattr(error,'reason',None)))
                raw.close()
    try:
        for port,mutual in [(8444,False),(8443,True)]:
            listener=socket.socket();listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            listener.bind(('127.0.0.1',port));listener.listen()
            listeners.append(listener)
            thread=threading.Thread(target=serve,args=(listener,mutual),daemon=True);thread.start();threads.append(thread)
        def run(action,expected,*extra):
            result=subprocess.run([sys.executable,str(work/'client.py'),action,'--host','127.0.0.1',*extra],capture_output=True,text=True,timeout=8)
            assert result.returncode==expected,(action,result.stdout,result.stderr)
            if expected==0 and action!='import': assert 'HTTP/1.1 200' in result.stdout
            print('PASS',action,extra,'exit',result.returncode)
            return result.stdout+result.stderr
        run('tls',0)
        rejected=run('mtls',1)
        assert 'HTTP/1.1 200' not in rejected
        assert any(mutual and reason=='PEER_DID_NOT_RETURN_A_CERTIFICATE' for mutual,reason in failures)
        run('import',0);run('mtls',0);run('mtls',1,'--no-cert')
        run('tls',1,'--name','wrong.lab.test')
        old=(certs/'ca.pem').read_bytes();write('ca',identity('Wrong CA'));run('tls',1)
        (certs/'ca.pem').write_bytes(old)
        rogue=identity('rogue',identity('Rogue CA'));write('client',rogue)
        run('import',0);run('mtls',1)
        assert any(mutual and subject for mutual,subject in peers)
        assert 'CLIENT_HANDSHAKE_TRAFFIC_SECRET' in (work/'session.keys').read_text()
        print('PASS session-key export and real mutual certificate validation; Apache runtime not exercised.')
    finally:
        stop.set()
        for thread in threads: thread.join(timeout=1)
        for listener in listeners: listener.close()
