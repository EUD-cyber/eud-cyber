"""Bounded capture file storage. No shell, Docker or switch access."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import os
import re
import shutil
import sqlite3
import struct
import uuid
import hashlib
import stat

ROOT=Path('/data/capture-files')
MAX_FILE=100*1024**2
MAX_TOTAL=1024**3
MAX_FILES=100
MIN_FREE=256*1024**2


class FileError(Exception):
    def __init__(self,message,status=400):self.message=message;self.status=status


def validate(path):
    """Validate PCAP records or PCAPNG block framing, without packet dissection."""
    size=path.stat().st_size
    with path.open('rb') as stream:
        magic=stream.read(4)
        endian={b'\xd4\xc3\xb2\xa1':'<',b'\xa1\xb2\xc3\xd4':'>',b'\x4d\x3c\xb2\xa1':'<',b'\xa1\xb2\x3c\x4d':'>'}.get(magic)
        if endian:
            header=stream.read(20)
            if len(header)!=20:raise FileError('PCAP-headeren er afkortet.')
            major,minor,_,_,snaplen,_=struct.unpack(endian+'HHiIII',header)
            if (major,minor)!=(2,4) or not 1<=snaplen<=16*1024**2:raise FileError('PCAP-headeren understøttes ikke.')
            while stream.tell()<size:
                record=stream.read(16)
                if len(record)!=16:raise FileError('PCAP indeholder en afkortet pakkeheader.')
                _,_,captured,original=struct.unpack(endian+'IIII',record)
                if captured>snaplen or original<captured or stream.tell()+captured>size:
                    raise FileError('PCAP indeholder en ugyldig eller afkortet pakke.')
                stream.seek(captured,1)
            return 'pcap'
        if magic!=b'\x0a\x0d\x0d\x0a':raise FileError('Filen er ikke en PCAP- eller PCAPNG-fil.')
        stream.seek(0);endian=None
        while stream.tell()<size:
            start=stream.tell();head=stream.read(12)
            if len(head)!=12:raise FileError('PCAPNG indeholder en afkortet blok.')
            section=head[:4]==b'\x0a\x0d\x0d\x0a'
            if section:
                endian={b'\x4d\x3c\x2b\x1a':'<',b'\x1a\x2b\x3c\x4d':'>'}.get(head[8:12])
                if not endian:raise FileError('PCAPNG har en ugyldig byteorden.')
            if not endian:raise FileError('PCAPNG mangler en section-header.')
            block,length=struct.unpack(endian+'II',head[:8])
            if length<12 or length%4 or start+length>size or (section and length<28):
                raise FileError('PCAPNG har en ugyldig bloklængde.')
            if section:
                stream.seek(start+12)
                if struct.unpack(endian+'HH',stream.read(4))[0]!=1:raise FileError('PCAPNG-versionen understøttes ikke.')
            if block==1 and length<20:raise FileError('PCAPNG har en afkortet interfaceblok.')
            if block==6:
                if length<32:raise FileError('PCAPNG har en afkortet pakkeblok.')
                stream.seek(start+20);captured,original=struct.unpack(endian+'II',stream.read(8))
                if original<captured or 32+((captured+3)//4)*4>length:raise FileError('PCAPNG har ugyldige pakkelængder.')
            stream.seek(start+length-4)
            if struct.unpack(endian+'I',stream.read(4))[0]!=length:raise FileError('PCAPNG-blokkens længdefelter er forskellige.')
            stream.seek(start+length)
        return 'pcapng'


@contextmanager
def catalog(write=False):
    ROOT.mkdir(mode=0o755,parents=True,exist_ok=True)
    (ROOT/'content').mkdir(mode=0o755,exist_ok=True)
    (ROOT/'saved').mkdir(mode=0o755,exist_ok=True)
    db=sqlite3.connect(ROOT/'catalog.sqlite3',timeout=1)
    db.row_factory=sqlite3.Row
    try:
        db.execute('CREATE TABLE IF NOT EXISTS files (id TEXT PRIMARY KEY,name TEXT NOT NULL,stored TEXT NOT NULL,size INTEGER NOT NULL,uploaded_at TEXT NOT NULL,format TEXT NOT NULL)')
        if write:db.execute('BEGIN IMMEDIATE')
        yield db
        db.commit()
    except sqlite3.OperationalError:
        db.rollback();raise FileError('Fillageret er optaget. Prøv igen.',409) from None
    except Exception:
        db.rollback();raise
    finally:db.close()


def path_for(row):
    if not re.fullmatch(r'[0-9a-f]{32}\.pcap(?:ng)?',row['stored']):raise FileError('Ugyldig capture-post.',409)
    path=ROOT/'content'/row['stored']
    if path.is_symlink():raise FileError('Ugyldig capture-fil.',409)
    return path


def item(row):
    return dict(id=row['id'],name=row['name'],size=row['size'],uploadedAt=row['uploaded_at'],
                format=row['format'],path='/captures/'+row['stored'],available=path_for(row).is_file(),source='upload')


def saved_files():
    result=[]
    for path in (ROOT/'saved').iterdir():
        try:info=path.lstat()
        except FileNotFoundError:continue
        if not stat.S_ISREG(info.st_mode) or not valid_name(path.name):continue
        result.append(dict(id='w'+hashlib.sha256(os.fsencode(path.name)).hexdigest(),name=path.name,size=info.st_size,
            uploadedAt=datetime.fromtimestamp(info.st_mtime,timezone.utc).isoformat(),format=path.suffix.lower()[1:],
            path='/captures/saved/'+path.name,available=True,source='wireshark'))
    return result


def usage():
    paths=[p for folder in ('content','saved') for p in (ROOT/folder).iterdir()]
    sizes=[]
    for path in paths:
        try:info=path.lstat()
        except FileNotFoundError:continue
        if stat.S_ISREG(info.st_mode):sizes.append(info.st_size)
    return sum(sizes),len(sizes)


def listing():
    with catalog() as db:
        files=[item(r) for r in db.execute('SELECT * FROM files ORDER BY uploaded_at DESC,id')]
        files+=saved_files();files.sort(key=lambda f:f['uploadedAt'],reverse=True)
        used,_=usage()
        return dict(files=files,usedBytes=used,maxTotalBytes=MAX_TOTAL,maxFileBytes=MAX_FILE,maxFiles=MAX_FILES)


def valid_name(name):
    return (bool(name) and len(name)<=180 and not any(ord(c)<32 or ord(c)==127 for c in name) and '/' not in name
            and '\\' not in name and Path(name).suffix.lower() in ('.pcap','.pcapng'))


def upload(name,stream,length):
    if not valid_name(name):
        raise FileError('Vælg en fil med et gyldigt navn og endelsen .pcap eller .pcapng.')
    if length is not None and length>MAX_FILE:raise FileError('Filen må højst være 100 MiB.',413)
    temp=None;target=None;committed=False
    try:
        with catalog(write=True) as db:
            folder=ROOT/'content'
            # Only the writer holding the SQLite lock can own an in-progress file.
            for old in folder.glob('.*.part'):
                if re.fullmatch(r'\.[0-9a-f]{32}\.part',old.name):old.unlink()
            used,count=usage()
            if count>=MAX_FILES:raise FileError('Uploadgrænsen på 100 capture-filer er nået.',409)
            identifier=uuid.uuid4().hex;temp=folder/('.'+identifier+'.part');size=0
            with temp.open('xb') as output:
                os.chmod(temp,0o600)
                while chunk:=stream.read(256*1024):
                    size+=len(chunk)
                    if size>MAX_FILE:raise FileError('Filen må højst være 100 MiB.',413)
                    if used+size>MAX_TOTAL:raise FileError('Fillageret er fuldt. Slet en capture først.',409)
                    if shutil.disk_usage(ROOT).free<len(chunk)+MIN_FREE:raise FileError('Der er ikke nok ledig diskplads til upload.',507)
                    output.write(chunk)
            kind=validate(temp)
            if usage()[0]>MAX_TOTAL:raise FileError('Fillageret er fuldt. Slet en capture først.',409)
            if Path(name).suffix.lower()!='.'+kind:raise FileError('Filendelsen passer ikke til capture-formatet.')
            stored=identifier+'.'+kind;target=folder/stored
            os.chmod(temp,0o644);os.replace(temp,target)
            db.execute('INSERT INTO files VALUES (?,?,?,?,?,?)',(identifier,name,stored,size,datetime.now(timezone.utc).isoformat(),kind))
            result=item(db.execute('SELECT * FROM files WHERE id=?',(identifier,)).fetchone())
        committed=True
        return result
    finally:
        if temp is not None:temp.unlink(missing_ok=True)
        if not committed and target is not None:target.unlink(missing_ok=True)


def lookup(db,identifier):
    if not re.fullmatch(r'[0-9a-f]{32}',identifier):raise FileError('Capture-filen findes ikke.',404)
    row=db.execute('SELECT * FROM files WHERE id=?',(identifier,)).fetchone()
    if row is None:raise FileError('Capture-filen findes ikke.',404)
    return row


def download(identifier):
    with catalog() as db:
        if identifier.startswith('w'):
            row=saved_lookup(identifier);path=ROOT/'saved'/row['name']
        else:
            row=lookup(db,identifier);path=path_for(row)
        if not path.is_file():raise FileError('Capture-filen mangler på disken.',410)
        # Pin the opened inode and refuse symlinks, including a replacement
        # between listing and opening the writable Wireshark save directory.
        fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd);raise FileError('Ugyldig capture-fil.',409)
        return os.fdopen(fd,'rb'),row['name']


def saved_lookup(identifier):
    if not re.fullmatch(r'w[0-9a-f]{64}',identifier):raise FileError('Capture-filen findes ikke.',404)
    row=next((r for r in saved_files() if r['id']==identifier),None)
    if row is None:raise FileError('Capture-filen findes ikke.',404)
    return row


def delete(identifier):
    with catalog(write=True) as db:
        if identifier.startswith('w'):
            row=saved_lookup(identifier);(ROOT/'saved'/row['name']).unlink()
            return
        row=lookup(db,identifier);path_for(row).unlink(missing_ok=True)
        db.execute('DELETE FROM files WHERE id=?',(identifier,))
