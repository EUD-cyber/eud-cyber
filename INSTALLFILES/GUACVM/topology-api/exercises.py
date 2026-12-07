"""Read-only Git exercise library with shared persistent, bounded offline cache."""
import contextlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import urllib.request
from flask import Blueprint, jsonify, request

REPO='EUD-cyber/eud-cyber'
API='https://api.github.com/repos/'+REPO
RAW='https://raw.githubusercontent.com/'+REPO+'/'
SOURCE='https://github.com/'+REPO+'/blob/'
TTL=300
RETRY=60
LIMIT=512*1024
MAX_CACHE=8*1024*1024
MAX_PAGES=100
api=Blueprint('exercises',__name__)


def fetch(url,limit=LIMIT):
    req=urllib.request.Request(url,headers={'User-Agent':'CyberLab-Exercises','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(req,timeout=8) as response:data=response.read(limit+1)
    if len(data)>limit:raise ValueError('Git response exceeds size limit')
    return data


def safe_path(path):
    return (isinstance(path,str) and re.fullmatch(r'EXERCISES/[A-Za-z0-9_./-]+',path)
            and all(part not in ('.','..','') for part in path.split('/')))


def commit(value):
    if not isinstance(value,str) or not re.fullmatch('[a-f0-9]{40}',value):raise ValueError('Invalid Git revision')
    return value


class Library:
    def __init__(self,path=Path('/data/exercises-cache.json'),get=fetch,now=time.time):
        self.path=Path(path);self.get=get;self.now=now;self.thread_lock=threading.RLock()

    @contextlib.contextmanager
    def locked(self):
        with self.thread_lock:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            if os.name=='nt':yield;return
            import fcntl
            with self.path.with_suffix('.lock').open('a') as stream:
                fcntl.flock(stream,fcntl.LOCK_EX);yield

    def read(self):
        try:
            if self.path.stat().st_size>MAX_CACHE:return {}
            value=json.loads(self.path.read_text(encoding='utf-8'))
            if value.get('version')!=1:return {}
            return value
        except (OSError,ValueError,AttributeError):return {}

    def save(self,state):
        # Bound lazy page storage; the catalogue/index remain available offline.
        docs=state.setdefault('docs',{})
        while len(json.dumps(state).encode())>MAX_CACHE and len(docs)>1:
            victim=next((key for key in docs if key!='EXERCISES/README.md'),None)
            if victim is None:break
            del docs[victim]
        fd,name=tempfile.mkstemp(prefix='.exercises-',dir=self.path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:json.dump(state,stream)
            os.replace(name,self.path)
        finally:
            if os.path.exists(name):os.unlink(name)

    def json(self,url):return json.loads(self.get(url))

    def discover(self,previous=None):
        revision=commit(self.json(API+'/git/ref/heads/main')['object']['sha'])
        if (previous and previous.get('revision')==revision and previous.get('pages')
                and all('curriculum' in page for page in previous['pages'])):
            return revision,previous['pages']
        root=self.json(API+'/git/trees/'+revision)
        folder=next(row for row in root['tree'] if row['path']=='EXERCISES' and row['type']=='tree')
        tree=self.json(API+'/git/trees/'+commit(folder['sha'])+'?recursive=1')
        if tree.get('truncated'):raise ValueError('Exercise tree was truncated')
        pages=[]
        for row in tree['tree']:
            path='EXERCISES/'+row['path']
            if (row['type']=='blob' and row.get('mode') in ('100644','100755')
                    and path.endswith('/README.md') and safe_path(path)):
                if row.get('size',0)>LIMIT:raise ValueError('Exercise page exceeds limit')
                folder=path[len('EXERCISES/'):-len('/README.md')]
                pages.append(dict(path=path,title='Overview' if path=='EXERCISES/README.md' else folder.replace('/',' / ').replace('-',' '),
                                  category='Overview' if path=='EXERCISES/README.md' else 'Exercises',summary='',difficulty='',objectives=[],curriculum=[]))
        if not 1<=len(pages)<=MAX_PAGES or not any(p['path']=='EXERCISES/README.md' for p in pages):
            raise ValueError('Expected exercise index and at most 100 pages')
        if any(row['path']=='metadata.json' and row['type']=='blob' and row.get('mode')=='100644' for row in tree['tree']):
            meta=self.json(RAW+revision+'/EXERCISES/metadata.json')
            if meta.get('version')!=1 or not isinstance(meta.get('pages'),dict):raise ValueError('Invalid exercise metadata')
            for page in pages:
                item=meta['pages'].get(page['path'],{})
                for key in ('title','category','summary','difficulty'):
                    if key in item:
                        if not isinstance(item[key],str) or len(item[key])>500:raise ValueError('Invalid exercise metadata text')
                        page[key]=item[key]
                goals=item.get('objectives',[])
                if not isinstance(goals,list) or len(goals)>30 or any(not isinstance(g,str) or len(g)>200 for g in goals):
                    raise ValueError('Invalid exercise objectives')
                page['objectives']=goals
                curriculum=item.get('curriculum',[])
                if (not isinstance(curriculum,list) or len(curriculum)>30
                        or any(not isinstance(tag,dict)
                               or not isinstance(tag.get('stage'),str)
                               or not re.fullmatch(r'H[1-9][0-9]?',tag['stage'])
                               or not isinstance(tag.get('subject'),str)
                               or not tag['subject'].strip() or len(tag['subject'])>100
                               for tag in curriculum)):
                    raise ValueError('Invalid exercise curriculum tags')
                page['curriculum']=[dict(stage=tag['stage'],subject=tag['subject']) for tag in curriculum]
        return revision,sorted(pages,key=lambda p:(p['path']!='EXERCISES/README.md',p['category'],p['title'],p['path']))

    def state(self,force=False):
        state=self.read();now=self.now()
        interval=120 if force else RETRY if state.get('error') else TTL
        if 'attempt' in state and now-state['attempt']<interval:return state
        state['attempt']=now
        try:
            revision,pages=self.discover(state)
            docs=state.get('docs',{})
            # Fetch the index before publishing a new revision. Page files are lazy.
            if docs.get('EXERCISES/README.md',{}).get('revision')!=revision:
                text=self.get(RAW+revision+'/EXERCISES/README.md').decode('utf-8')
                docs['EXERCISES/README.md']=dict(revision=revision,markdown=text,fetchedAt=now)
            allowed={p['path'] for p in pages}
            state.update(version=1,revision=revision,pages=pages,checkedAt=now,error=False,
                         docs={k:v for k,v in docs.items() if k in allowed})
        except (OSError,ValueError,KeyError,StopIteration,TypeError):
            state.update(version=1,error=True)
        self.save(state)
        return state

    def catalogue(self,force=False):
        with self.locked():
            state=self.state(force)
            if 'pages' not in state:raise RuntimeError('Exercises cannot be downloaded yet. Try again when GitHub is reachable.')
            return dict(pages=state['pages'],revision=state['revision'],checkedAt=state['checkedAt'],
                        stale=bool(state.get('error')),refreshAfterSeconds=TTL,source=SOURCE+state['revision']+'/EXERCISES/README.md')

    def document(self,path):
        if not safe_path(path):raise KeyError('Unknown exercise page')
        with self.locked():
            state=self.state()
            if 'pages' not in state:raise RuntimeError('Exercises cannot be downloaded yet. Try again when GitHub is reachable.')
            if not any(p['path']==path for p in state.get('pages',[])):raise KeyError('Unknown exercise page')
            revision=state['revision'];cached=state.get('docs',{}).get(path)
            failed=False
            if not cached or cached['revision']!=revision:
                try:
                    text=self.get(RAW+revision+'/'+path).decode('utf-8')
                    cached=dict(revision=revision,markdown=text,fetchedAt=self.now())
                    state.setdefault('docs',{})[path]=cached;self.save(state)
                except (OSError,ValueError):
                    failed=True
                    if not cached:raise RuntimeError('This page is not cached and GitHub is unavailable. Try again later.')
            return dict(path=path,**cached,stale=bool(state.get('error') or failed or cached['revision']!=revision),
                        source=SOURCE+cached['revision']+'/'+path)


library=Library()


@api.get('/api/exercises')
def catalogue():
    try:return jsonify(library.catalogue(request.args.get('refresh')=='1'))
    except (RuntimeError,OSError) as error:return jsonify(error=str(error)),503


@api.get('/api/exercises/page')
def document():
    try:return jsonify(library.document(request.args.get('path','EXERCISES/README.md')))
    except KeyError:return jsonify(error='Unknown exercise page'),404
    except (RuntimeError,OSError) as error:return jsonify(error=str(error)),503
