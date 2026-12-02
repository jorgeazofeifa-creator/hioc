"""PI5-only durable profile of the immutable approved dependency installer.

No import-time I/O. No CA, client key, Core, migration, recovery or activation.
A changed Python executable/patch selects a different path; launch never installs it.
"""
from __future__ import annotations
import hashlib,json,os
from pathlib import Path
import re,sys,types,urllib.request

ENGINE_SOURCE={'size':16959,'sha256':'0e5d41b05729907ad1e629c8d77bf57a25890f600f7e2fcf29071c106fa0b3d7','url':'https://raw.githubusercontent.com/jorgeazofeifa-creator/hioc/513d511fe255e11a875145543f62fa5dca2169a1/tools/pe73_provision_environment.py'}
DATA=Path('/data')

class Blocked(ValueError):pass

def require(ok,code):
    if not ok:raise Blocked(code)

def environment_root():
    version='.'.join(map(str,sys.version_info[:3]))
    digest=hashlib.sha256(Path('/usr/bin/python3').resolve().read_bytes()).hexdigest()
    return DATA/('.hioc-pe73-provision-environment-py'+version+'-'+digest)

def persistent_parent(engine):
    """Existing no-follow owner/ACL checks, plus the observed dedicated data mount."""
    engine.owned_directory(Path('/'))
    before=engine.owned_directory(DATA)
    with open('/proc/self/mountinfo','r',encoding='utf8') as stream:raw=stream.read(1048577)
    require(len(raw)<=1048576,'PI5_MOUNT_INFORMATION_LIMIT')
    found=[]
    for line in raw.splitlines():
        left,right=line.split(' - ',1);a=left.split();b=right.split()
        if len(a)>=6:
            point=a[4]
            require(not (point!='/data' and (engine.ROOT.as_posix()==point or engine.ROOT.as_posix().startswith(point.rstrip('/')+'/')) and point.startswith('/data/')),'PI5_NESTED_ENVIRONMENT_MOUNT_REFUSED')
            if point=='/data':found.append((a,b))
    require(len(found)==1,'PI5_PERSISTENT_DATA_MOUNT_REQUIRED')
    a,b=found[0]
    require(len(b)>=3 and b[0]=='ext4' and 'rw' in a[5].split(','),'PI5_PERSISTENT_DATA_MOUNT_REQUIRED')
    after=engine.owned_directory(DATA)
    require((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino),'PI5_DATA_IDENTITY_DRIFT')

def profile(engine):
    original_target=engine.target
    def target():
        original_target()
        persistent_parent(engine)
    engine.ROOT=environment_root()
    engine.target=target
    return engine

def load_engine(raw=None):
    item=ENGINE_SOURCE
    if raw is None:
        request=urllib.request.Request(item['url'],headers={'User-Agent':'HIOC-PE73-Durable-PI5-Environment'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=30) as response:
            require(response.geturl()==item['url'],'ENGINE_REDIRECT_REFUSED')
            raw=response.read(item['size']+1)
    require(type(raw)is bytes and len(raw)==item['size'] and hashlib.sha256(raw).hexdigest()==item['sha256'],'ACCEPTED_ENGINE_IDENTITY_MISMATCH')
    engine=types.ModuleType('pe73_pi5_durable_dependency_engine')
    engine.__file__=item['url']
    exec(compile(raw,item['url'],'exec'),engine.__dict__)
    return engine

def prepare():
    engine=profile(load_engine())
    selected=engine.ROOT
    receipt=engine.prepare()
    require(environment_root()==selected,'PI5_INTERPRETER_CHANGED_DURING_INSTALL')
    require(receipt['RESULT']=='PASS_PI5_ISOLATED_PROVISIONING_ENVIRONMENT' and receipt['native_smoke']=='PASS','PI5_NATIVE_SMOKE_REQUIRED')
    return {**receipt,'RESULT':'PASS_PI5_DURABLE_PROVISIONING_ENVIRONMENT',
        'storage':'ADDON_PRIVATE_DATA','python_version':list(sys.version_info[:3]),
        'python_source_sha256':hashlib.sha256(Path('/usr/bin/python3').resolve().read_bytes()).hexdigest(),
        'interpreter_change_policy':'STOP_NO_AUTOMATIC_INSTALL_OR_RESEAL',
        'prior_PI3_operations_repeated':False,'automatic_retry':False}

def main():
    try:return prepare()
    except BaseException as error:
        return {'RESULT':'BLOCKED_PI5_DURABLE_PROVISIONING_ENVIRONMENT',
            'failure_code':str(error) if type(error).__name__=='Blocked' and re.fullmatch('[A-Z][A-Z0-9_]{0,100}',str(error)) else 'ISOLATED_RUNTIME_OR_IO_NOT_ESTABLISHED',
            'retained_state':'PRESERVED_NO_AUTOMATIC_DELETE_OR_RETRY',
            'Core_modified':False,'production_credentials_created':False,
            'automatic_retry':False,'PE73':'IN_PROGRESS','PE74':'NOT_AUTHORIZED','STOP_REQUIRED':True}

if __name__=='__main__':
    receipt=main();print(json.dumps(receipt,sort_keys=True,separators=(',',':')))
    raise SystemExit(0 if receipt['RESULT'].startswith('PASS_') else 1)
