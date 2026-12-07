"""Run only on a disposable Linux Docker runner; start and remove test stacks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import ssl

BASE=Path(__file__).resolve().parents[2]/'DOCKERFILES'
sys.path.insert(0,str(BASE/'OT-PROCESS'))
import client

ENV=dict(os.environ,OT_BIND_IP='127.0.0.1',IT_BIND_IP='127.0.0.1',
         WATER_PORT='15020',COOLING_PORT='15021',MQTT_PORT='11883',MQTT_HOST='broker')


def run(*args,**kwargs):
    return subprocess.check_output(args,env=ENV,text=True,**kwargs).strip()


def compose(folder,*args):return run('docker','compose','-f',str(BASE/folder/'compose.yaml'),*args)


def eventually(check):
    last=None
    for _ in range(90):
        try:return check()
        except Exception as error:last=error;time.sleep(2)
    raise RuntimeError('Container readiness failed') from last


def http(url):
    with urllib.request.urlopen(url,timeout=3,context=ssl._create_unverified_context()) as response:
        assert response.status==200
        return response.read(1024)


def main():
    folders=['OT-WATER-TANK','OT-COOLING','OT-HMI','OT-MQTT','OT-FUXA','OT-NODERED','OT-OPENPLC']
    for folder in folders:
        data=json.loads(compose(folder,'config','--format','json'))
        for service in data['services'].values():
            assert service['restart']=='no'
            assert not service.get('privileged',False)
            assert service.get('network_mode')!='host'
            assert 'docker.sock' not in json.dumps(service)
            if not service.get('build'):assert '@sha256:' in service['image']
    try:
        run('docker','network','create','cyberlab-ot-smoke')
        compose('OT-MQTT','up','-d')
        broker=compose('OT-MQTT','ps','-q','mqtt')
        run('docker','network','connect','--alias','broker','cyberlab-ot-smoke',broker)
        # Published MQTT port is for lab clients; the private test network uses 1883.
        ENV['MQTT_PORT']='1883'
        for folder,port in [('OT-WATER-TANK',15020),('OT-COOLING',15021)]:
            compose(folder,'up','-d','--build')
            service=next(iter(json.loads(compose(folder,'config','--format','json'))['services']))
            container=compose(folder,'ps','-q',service)
            run('docker','network','connect','--alias','process','cyberlab-ot-smoke',container)
            value=eventually(lambda:client.exchange('127.0.0.1',port))
            assert value['model']==(1 if folder=='OT-WATER-TANK' else 2)
            client.exchange('127.0.0.1',port,(2,350))
            assert client.exchange('127.0.0.1',port)['target']==350
            data=run('docker','exec',broker,'mosquitto_sub','-h','127.0.0.1','-t','cyberlab/ot/#','-C','1','-W','45')
            assert json.loads(data)['model'] in ('water-tank','cooling')
            assert json.loads(run('docker','inspect',container))[0]['HostConfig']['RestartPolicy']['Name']=='no'
            if folder=='OT-WATER-TANK':
                # The observer reads the actual process through a separate container.
                ENV.update(OT_HOST='process',WATER_PORT='1502',COOLING_PORT='1503')
                compose('OT-HMI','up','-d','--build')
                observer=compose('OT-HMI','ps','-q','hmi')
                run('docker','network','connect','cyberlab-ot-smoke',observer)
                def state(expected):
                    with urllib.request.urlopen('http://127.0.0.1:1882/api/state',timeout=3) as response:
                        snapshot=json.load(response)['water-tank']
                    assert snapshot['status']==expected,snapshot
                    return snapshot
                eventually(lambda:state('running'))
                client.exchange('127.0.0.1',port,(4,0));eventually(lambda:state('stopped'))
                compose(folder,'stop');eventually(lambda:state('offline'))
                compose(folder,'start');eventually(lambda:state('running'))
                assert 'process_status' in compose('OT-HMI','logs')
                compose('OT-HMI','down')
                ENV.update(WATER_PORT='15020',COOLING_PORT='15021')
            compose(folder,'down')
        for folder,url in [('OT-FUXA','http://127.0.0.1:1881'),('OT-NODERED','http://127.0.0.1:1880'),
                           ('OT-OPENPLC','https://127.0.0.1:8443/api/version')]:
            compose(folder,'up','-d')
            eventually(lambda:http(url))
            print(folder+' HTTP readiness passed',flush=True)
            compose(folder,'down','--volumes')
    finally:
        for folder in folders:
            try:print(compose(folder,'logs','--tail','30'))
            except subprocess.CalledProcessError:pass
            try:compose(folder,'down','--volumes','--remove-orphans')
            except subprocess.CalledProcessError:pass
        try:run('docker','network','rm','cyberlab-ot-smoke')
        except subprocess.CalledProcessError:pass


if __name__=='__main__':main()
