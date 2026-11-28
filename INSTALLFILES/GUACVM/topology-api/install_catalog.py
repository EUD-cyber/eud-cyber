"""Validate per-VM connection profiles; no VM/IP/protocol catalog is hardcoded."""
import re
import ipaddress


def connections(plan):
    if not isinstance(plan,dict) or set(plan)-{'version','lab','components','mrnobodyRole','profiles'} or type(plan.get('version')) is not int or plan.get('version')!=1:
        raise ValueError('Invalid installation manifest')
    if type(plan.get('lab')) is not int or not 1<=plan['lab']<=16: raise ValueError('Invalid manifest lab')
    selected=plan.get('components')
    if not isinstance(selected,list) or any(not isinstance(t,str) or not re.fullmatch(r'[A-Z][A-Z0-9_]{0,24}',t) for t in selected):
        raise ValueError('Invalid selected VM list')
    if len(set(selected))!=len(selected): raise ValueError('Duplicate selected VM')
    role=plan.get('mrnobodyRole','standalone')
    if role not in ('standalone','agent'): raise ValueError('Invalid MrNobody role')
    profiles=plan.get('profiles')
    if not isinstance(profiles,list) or len(profiles)!=len(selected): raise ValueError('Missing VM connection profiles')
    seen=set();result=[]
    for profile in profiles:
        if not isinstance(profile,dict) or set(profile)-{'version','component','name','host','category','connections'}:
            raise ValueError('Invalid VM profile fields')
        tag=profile.get('component')
        if tag not in selected or tag in seen or type(profile.get('version')) is not int or profile.get('version')!=1: raise ValueError('Unexpected VM profile')
        seen.add(tag)
        for field,limit in [('name',100),('host',253),('category',64)]:
            value=profile.get(field,'')
            if not isinstance(value,str) or not 1<=len(value)<=limit or any(ord(c)<32 for c in value): raise ValueError('Invalid VM profile '+field)
        try: ipaddress.ip_address(profile['host'])
        except ValueError:
            if any(not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',part) for part in profile['host'].rstrip('.').split('.')):
                raise ValueError('Invalid VM profile host')
        entries=profile.get('connections')
        if not isinstance(entries,list) or len(entries)>32: raise ValueError('Invalid VM connections')
        keys=set()
        for entry in entries:
            if not isinstance(entry,dict) or set(entry)-{'key','protocol','port','username','password','domain','parameters'}:
                raise ValueError('Invalid VM connection fields')
            key=entry.get('key')
            if not isinstance(key,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,31}',key) or key in keys: raise ValueError('Invalid connection key')
            keys.add(key)
            if entry.get('protocol') not in ('ssh','rdp','vnc','http','https'): raise ValueError('Invalid profile protocol')
            if type(entry.get('port')) is not int or not 1<=entry['port']<=65535: raise ValueError('Invalid profile destination port')
            name=profile['name']
            if tag=='MRNOBODY' and role=='agent': name+=' Slave'
            if len(name+' '+key.upper())>128: raise ValueError('Profile connection label is too long')
            body=dict(name=name,label=name+' '+key.upper(),host=profile['host'],protocol=entry['protocol'],port=entry['port'],
                      visible=True,category=profile['category'],description='Selected by installer',icon=tag[:8],lab=plan['lab'])
            for field in ('username','password','domain'):
                if field in entry:
                    value=entry[field]
                    if not isinstance(value,str) or len(value)>4096 or '\0' in value: raise ValueError('Invalid profile credential')
                    if entry['protocol'] in ('http','https'): raise ValueError('Web credentials are entered on the destination')
                    body[field]=value
            parameters=entry.get('parameters',{})
            if not isinstance(parameters,dict) or set(parameters)-{'ignore-cert','security'} or any(not isinstance(v,str) for v in parameters.values()):
                raise ValueError('Invalid profile parameters')
            if ('ignore-cert' in parameters and parameters['ignore-cert'] not in ('true','false')) or ('security' in parameters and parameters['security'] not in ('any','rdp','tls','nla','nla-ext')):
                raise ValueError('Invalid RDP profile settings')
            result.append(dict(key='install-'+tag.lower()+'-'+key,component=tag,body=body,parameters=parameters))
    if seen!=set(selected): raise ValueError('Missing selected VM profile')
    return result
