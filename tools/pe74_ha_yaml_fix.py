#!/usr/bin/env python3
"""Differential native HA YAML setup proof; separate conditional disabled delivery."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import types

HA_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_TOOLKIT=Path('/data/.hioc-pe73-completion-'+HA_MANIFEST[:16])
PRIOR_TX=Path('/data/.hioc-pe74-operator-session-v1')
TX=Path('/data/.hioc-pe74-ha-yaml-fix-v1')
RECEIPT='2d4eaf6ca8d73e01a4088911496416f31bcd14fba6fab34684f4cccc2b6ea7e0'
INTENT='63e79921813edb609f04a44e2520a3590cea44c46e2b567467c3fe9d5fe02718'
CONFIG='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
INCLUDE='e6f06e550b029dcf6770858435a53b006902166a6e10ca350546d294a45b70e4'
OLD='ebf4d61bdc2bdd1d5757d420c0fd520c08101ff665976d8128c105eb8ad2547d'
NEW='34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7'
PROCESSOR='25bf491ebcaf39d8f22d86ff58430684d51ea9197c669b5d46ee3fb33aa69c93'
AUTH='PE74_DISABLED_HA_YAML_FIX_APPROVED'
SOURCE='homeassistant/custom_components/hioc_operator/__init__.py'
SERVICES={'get_policy','create_asset_policy','update_asset_policy','get_operation_result','get_availability_status'}
MAX=1048576
STAGE='ENTRY'
MUTATED=False

class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(v):print(canon(v).decode(),flush=True)
def code(e):return str(e) if isinstance(e,Stop) else type(e).__name__
def anchor(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def ident(s):return (*anchor(s),s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def acl(fd):
    import errno
    for key in ('system.posix_acl_access','system.posix_acl_default'):
        try:os.getxattr(fd,key)
        except OSError as e:need(e.errno==errno.ENODATA,'ACL_STATUS_UNKNOWN')
        else:raise Stop('ACL_PRESENT')
def read_at(parent,name,mode):
    need('/' not in name and name not in ('','.','..'),'LEAF_SCOPE')
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    try:
        s=os.fstat(fd);identity=ident(s);acl(fd)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==s.st_gid==0 and stat.S_IMODE(s.st_mode)==mode and 0<s.st_size<=MAX,'FILE_SECURITY')
        raw=b''
        while len(raw)<=MAX:
            b=os.read(fd,min(65536,MAX+1-len(raw)))
            if not b:break
            raw+=b
        need(len(raw)==s.st_size and identity==ident(os.fstat(fd))==ident(os.stat(name,dir_fd=parent,follow_symlinks=False)),'FILE_DRIFT')
        return raw,identity
    finally:os.close(fd)
def new_at(parent,name,raw,mode=0o600):
    need('/' not in name and name not in ('','.','..') and 0<len(raw)<=MAX,'NEW_FILE_SCOPE')
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode,dir_fd=parent)
    try:
        os.fchmod(fd,mode);acl(fd)
        with os.fdopen(fd,'wb',closefd=False) as f:f.write(raw);f.flush();os.fsync(f.fileno())
    finally:os.close(fd)
    os.fsync(parent)
    need(read_at(parent,name,mode)[0]==raw,'NEW_FILE_READBACK')
def open_dir(path,mode=None):
    need(path.is_absolute() and not any(x.is_symlink() for x in (path,*path.parents)),'DIRECTORY_PATH')
    fd=os.open(str(path),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);acl(fd);need(s.st_uid==s.st_gid==0 and not s.st_mode&0o022 and (mode is None or stat.S_IMODE(s.st_mode)==mode),'DIRECTORY_SECURITY')
    except BaseException:os.close(fd);raise
    return fd

# Exact one-site patch; must match the separately versioned candidate byte for byte.
MARKER=b"async def async_setup(hass, config):\n    settings = config.get(DOMAIN)"
REPLACEMENT=b'''def normalize_ha_yaml(value):
    """Remove HA YAML annotation subclasses only at the local config boundary.

    Leave all request/assertion/response validators strict. HA's YAML loader
    can return dict/list/str subclasses even after its config processing;
    the nested role settings must be plain JSON-compatible values.
    """
    if isinstance(value, dict):
        require(all(isinstance(key, str) for key in value))
        return {str(key): normalize_ha_yaml(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize_ha_yaml(item) for item in value]
    if isinstance(value, str):
        return str(value)
    require(value is None or type(value) in (bool, int, float))
    return value


async def async_setup(hass, config):
    settings = normalize_ha_yaml(config.get(DOMAIN))'''
def candidate(old):
    need(sha(old)==OLD and old.count(MARKER)==1,'ORIGINAL_PAYLOAD_DRIFT')
    raw=old.replace(MARKER,REPLACEMENT)
    need(sha(raw)==NEW,'CANDIDATE_PAYLOAD_DRIFT')
    return raw

# Executed in a *separate* native Core Python process with no live HA object.
# Actual installed YAML loader and component config processing are used.
# The only service registrar is a closed in-memory recorder; no calls dispatched.
CORE_HELPER=r'''
import asyncio,base64,hashlib,inspect,json,os,pathlib,re,stat,sys,types
def need(ok):
    if not ok:raise ValueError('NATIVE_PROOF_CONSTRAINT')
def sha(raw):return hashlib.sha256(raw).hexdigest()
namespace,config_hash,old_hash,new_hash,processor_hash,device,inode,encoded=sys.argv[1:]
need(re.fullmatch(r'hioc_pe73_[0-9a-f]{16}',namespace) is not None)
need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0)
root=pathlib.Path('/config')
s=root.lstat();need(stat.S_ISDIR(s.st_mode) and (s.st_dev,s.st_ino)==(int(device),int(inode)))
def read(path,expected,mode):
    need(all(not p.is_symlink() for p in (path,*path.parents)))
    s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==s.st_gid==0 and stat.S_IMODE(s.st_mode)==mode and 0<s.st_size<=1048576)
    raw=path.read_bytes();need(sha(raw)==expected);return raw
source=root/'custom_components'/'hioc_operator'/'__init__.py'
settings_path=root/namespace/'operator-session-v1-ha.json'
old=read(source,old_hash,0o644)
replacement=base64.b64decode(encoded,validate=True);need(sha(replacement)==new_hash)
plain=json.loads(read(settings_path,config_hash,0o600))
need(set(plain)=={'operator','notifications','observations'} and plain['operator']['enabled'] is True and plain['notifications']==plain['observations']=={'enabled':False})
from homeassistant.util.yaml import load_yaml
from homeassistant import config as ha_config
from homeassistant.core import SupportsResponse
need(sha(inspect.getsource(ha_config.async_process_component_config).encode())==processor_hash)
# Refuse external connection, file write or subprocess creation during proof.
attempts={'network':False,'blocked_side_effect':False}
def audit(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):
        attempts['network']=True
    if event in ('socket.connect','socket.getaddrinfo','subprocess.Popen','os.system','os.posix_spawn','os.remove','os.rename','os.mkdir','os.rmdir','os.chmod','os.chown','os.link','os.symlink'):
        attempts['blocked_side_effect']=True
        raise PermissionError('ISOLATED_PROOF_NO_SIDE_EFFECT')
    if event=='open' and len(args)==3 and isinstance(args[2],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
        attempts['blocked_side_effect']=True
        raise PermissionError('ISOLATED_PROOF_NO_WRITE')
sys.addaudithook(audit)
expected={'get_policy','create_asset_policy','update_asset_policy','get_operation_result','get_availability_status'}
class Registrar:
    def __init__(self):self.names=set()
    def async_register(self,domain,name,handler,*,schema,supports_response):
        need(domain=='hioc_operator' and name in expected and name not in self.names and callable(handler) and callable(schema) and supports_response is SupportsResponse.ONLY)
        self.names.add(name)
class IsolatedHass:
    def __init__(self):self.services=Registrar();self.client_constructions=0
    async def async_add_executor_job(self,fn,*args):
        # Only the genuine TLS client constructor is allowed; no service handler.
        need(fn.__name__=='Client' and len(args)==1)
        self.client_constructions+=1
        return fn(*args)
class Integration:
    domain='hioc_operator'
    pkg_path='custom_components.hioc_operator'
    documentation='https://github.com/jorgeazofeifa-creator/hioc'
    def __init__(self,mod):
        self.mod=mod
        # Verify the native directory really has no custom config validator.
        # The fixture must never claim absence for an uninspected platform.
        need(not any(p.name=='config' or p.name.startswith('config.') for p in source.parent.iterdir()))
    async def async_get_component(self):return self.mod
    def get_component(self):return self.mod
    def platforms_exists(self,platforms):
        need(tuple(platforms)==('config',))
        return False
    async def async_get_platform(self,platform):
        need(platform=='config')
        raise ModuleNotFoundError('NO_CONFIG_PLATFORM',name=self.pkg_path+'.config')
    def get_platform(self,platform):
        need(platform=='config')
        raise ModuleNotFoundError('NO_CONFIG_PLATFORM',name=self.pkg_path+'.config')
async def one(raw,name,enabled=True):
    outcome={}
    phase='MODULE_LOAD'
    try:
        mod=types.ModuleType(name);mod.__file__=str(source)
        exec(compile(raw,str(source),'exec'),mod.__dict__)
        phase='YAML_LOADER'
        data=load_yaml(str(settings_path))
        need(data==plain)
        if not enabled:data['operator']['enabled']=False
        outcome['loader_mapping_subclass']=isinstance(data,dict) and type(data) is not dict
        hass=IsolatedHass()
        integration=Integration(mod)
        phase='HA_CONFIG_PROCESSOR'
        processed=await ha_config.async_process_component_and_handle_errors(hass,{'hioc_operator':data},integration,raise_on_failure=True)
        need(isinstance(processed,dict) and 'hioc_operator' in processed)
        v=processed['hioc_operator']
        outcome['processed_mapping_subclass']=isinstance(v,dict) and type(v) is not dict
        outcome['processed_operator_mapping_subclass']=isinstance(v['operator'],dict) and type(v['operator']) is not dict
        outcome['configured_enabled']=v['operator']['enabled']
        phase='ISOLATED_SETUP'
        outcome['returned_true']=(await mod.async_setup(hass,processed)) is True
        outcome['registered_services']=sorted(hass.services.names)
        outcome['client_constructions']=hass.client_constructions
        outcome['result']='COMPLETED'
    except Exception as e:
        outcome['result']='FAILED';outcome['exception']=type(e).__name__;outcome['failure_stage']=phase
        # Attribute names are emitted only for known local fixture/API objects;
        # never print the exception text or arbitrary attribute values.
        if isinstance(e,AttributeError):
            name=getattr(e,'name',None);obj=getattr(e,'obj',None)
            if type(obj) in (Integration,IsolatedHass,Registrar,types.ModuleType) and isinstance(name,str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}',name):
                outcome['missing_fixture_or_api_attribute']=name
                outcome['attribute_owner_type']=type(obj).__name__
    return outcome
async def run():
    return {'original':await one(old,'pe74_original'),'candidate':await one(replacement,'pe74_candidate'),
            'candidate_disabled':await one(replacement,'pe74_candidate_disabled',False)}
result=asyncio.run(run())
print(json.dumps({'result':'ISOLATED_NATIVE_SETUP_COMPARISON','cases':result,'production_mutated':False,'network_attempted':attempts['network'],'blocked_side_effect_attempted':attempts['blocked_side_effect'],'live_services_registered':False},sort_keys=True,separators=(',',':')))
'''

def qualifies(result):
    if result.get('result')!='ISOLATED_NATIVE_SETUP_COMPARISON' or any(result.get(k) is not False for k in ('production_mutated','network_attempted','blocked_side_effect_attempted','live_services_registered')):return False
    cases=result.get('cases',{});a=cases.get('original',{});b=cases.get('candidate',{});c=cases.get('candidate_disabled',{})
    return (all(x.get('result')=='COMPLETED' and x.get('returned_true') is True for x in (a,b,c))
            and a.get('configured_enabled') is b.get('configured_enabled') is True and c.get('configured_enabled') is False
            and a.get('processed_mapping_subclass') is True and a.get('registered_services')==[] and a.get('client_constructions')==0
            and set(b.get('registered_services',[]))==SERVICES and b.get('client_constructions')==1
            and c.get('registered_services')==[] and c.get('client_constructions')==0)

def toolkit():
    path=HA_TOOLKIT/'tools/pe73_completion.py'
    need(not any(x.is_symlink() for x in (path,*path.parents)),'TOOLKIT_PATH')
    raw=path.read_bytes();need(sha(raw)==HA_RUNNER,'TOOLKIT_DRIFT')
    c=types.ModuleType('pe74_yaml_fix_toolkit');c.__file__=str(path);sys.modules[c.__name__]=c
    exec(compile(raw,str(path),'exec'),c.__dict__);c.toolkit(HA_MANIFEST)
    q,b=c.environment('pi5')
    return c,q,b
def disabled(b,fs):
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        components=api.call({'type':'get_config'})['components'];services=api.call({'type':'get_services'})
    need('hioc_operator' not in components and 'hioc_operator' not in services,'OPERATOR_NOT_DISABLED')
def exact_payloads(b,fs,changed):
    for name,path in b.d.FILES.items():
        expected=(NEW if changed else OLD) if name==SOURCE else b.d.MANIFEST[name][0]
        need(sha(fs.read(path,0o644))==expected,'INSTALLED_PAYLOAD_DRIFT')
def main():
    global STAGE,MUTATED
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    STAGE='RETAINED_PRIOR_ATTEMPT'
    prior=open_dir(PRIOR_TX,0o700)
    try:
        receipt=read_at(prior,'receipt.json',0o600)[0];intent=read_at(prior,'intent.json',0o600)[0]
        need(sha(receipt)==RECEIPT and sha(intent)==INTENT,'PRIOR_RECEIPT_OR_INTENT_DRIFT')
        before=read_at(prior,'configuration.before',0o600)[0];need(sha(before)==CONFIG,'CONFIG_BASELINE_DRIFT')
        intent=json.loads(intent)
    finally:os.close(prior)
    need(not os.path.lexists(TX),'FIX_TRANSACTION_ALREADY_EXISTS')
    STAGE='DISABLED_BASELINE'
    c,q,b=toolkit();files,_,_,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root==intent['root'] and Path(files.parent).name==intent['private_name'],'PRIVATE_CONTEXT_DRIFT')
    with fs._directory('') as parent:
        need(anchor(os.fstat(parent))==intent['root_anchor'] and read_at(parent,'configuration.yaml',0o644)[0]==before,'CONFIG_RESTORATION_DRIFT')
    exact_payloads(b,fs,False);disabled(b,fs)
    retained=files.read(files.parent+'/operator-session-v1-ha.json')
    need(sha(retained)==INCLUDE,'OPERATOR_INCLUDE_DRIFT')
    old=fs.read(b.d.FILES[SOURCE],0o644);new=candidate(old)
    root=fs._proof['core_filesystem']['anchors'][''];core=fs._proof['core_container']['id']
    STAGE='NATIVE_DIFFERENTIAL_PROOF'
    raw=fs._probe.docker('container','exec','--user','0:0','--workdir','/',core,'python3','-I','-B','-c',CORE_HELPER,
        intent['private_name'],INCLUDE,OLD,NEW,PROCESSOR,str(root['device']),str(root['inode']),base64.b64encode(new).decode())
    result=json.loads(raw)
    need(result.get('result')=='ISOLATED_NATIVE_SETUP_COMPARISON','NATIVE_RESULT_INVALID')
    public(result)
    if not qualifies(result):return dict(result='STOP_NO_FIX_DELIVERY_NATIVE_CAUSE_NOT_PROVEN',production_mutated=False,restart_attempted=False,automatic_retry=False)
    if len(sys.argv)==2 and sys.argv[1]=='prove':return dict(result='NATIVE_YAML_SETUP_DEFECT_REPRODUCED',production_mutated=False,restart_attempted=False,automatic_retry=False)
    need(len(sys.argv)==2 and sys.argv[1]=='prove-and-deliver','MODE_REQUIRED')
    print('Native proof passed. Scope: replace ONLY the disabled HIOC integration Python file; verified original backup; no Core restart, no service activation or other changes.',flush=True)
    with open('/dev/tty','r') as tty:
        print('Type '+AUTH+' to authorize the single disabled replacement:',flush=True)
        if tty.readline().strip()!=AUTH:return dict(result='NATIVE_YAML_SETUP_DEFECT_REPRODUCED_DELIVERY_NOT_AUTHORIZED',production_mutated=False,restart_attempted=False)
    STAGE='DURABLE_DISABLED_DELIVERY'
    fs._live();disabled(b,fs)
    dat=open_dir(TX.parent)
    try:
        os.mkdir(TX.name,0o700,dir_fd=dat);os.fsync(dat);MUTATED=True
        tx=open_dir(TX,0o700)
    finally:os.close(dat)
    try:
        with fs._directory('') as rootfd,fs._directory('custom_components/hioc_operator') as target:
            need(read_at(rootfd,'configuration.yaml',0o644)[0]==before,'CONFIG_DRIFT')
            oldraw,identity=read_at(target,'__init__.py',0o644);need(oldraw==old,'OPERATOR_DRIFT')
            new_at(tx,'operator.before',old)
            new_at(tx,'intent.json',canon(dict(authorization=AUTH,old_sha256=OLD,new_sha256=NEW,configuration_sha256=CONFIG,
                prior_receipt_sha256=RECEIPT,native_proof=result,target_anchor=anchor(os.fstat(target)),original_identity=list(identity))))
            temp='.pe74-yaml-normalize-v1.tmp'
            new_at(target,temp,new,0o644)
            need(read_at(target,'__init__.py',0o644)==(oldraw,identity) and read_at(rootfd,'configuration.yaml',0o644)[0]==before,'PRE_REPLACE_DRIFT')
            os.replace(temp,'__init__.py',src_dir_fd=target,dst_dir_fd=target);os.fsync(target)
            need(read_at(target,'__init__.py',0o644)[0]==new,'REPLACEMENT_READBACK')
        # Obtain a fresh actual Core directory binding after atomic replacement.
        files,_,_,fresh=c.private(q,b,'pi5')
        need(fresh._root==intent['root'] and fresh._proof['core_container']['id']==core,'CORE_CONTEXT_CHANGED')
        exact_payloads(b,fresh,True);disabled(b,fresh)
        with fresh._directory('') as parent:
            need(read_at(parent,'configuration.yaml',0o644)[0]==before,'CONFIG_CHANGED')
        fresh._live()
        report=dict(result='NATIVE_YAML_DEFECT_REPRODUCED_FIX_DELIVERED_DISABLED',old_sha256=OLD,new_sha256=NEW,
            configuration_sha256=CONFIG,native_proof_sha256=sha(canon(result)),backup_sha256=sha(read_at(tx,'operator.before',0o600)[0]),
            production_mutated=True,restart_attempted=False,live_services_registered=False,recurring_activation=False,automatic_retry=False)
        new_at(tx,'receipt.json',canon(report))
        return report|{'receipt_sha256':sha(canon(report))}
    finally:os.close(tx)

if __name__=='__main__':
    try:out=main()
    except Exception as e:out=dict(result='STOP_FIX_REVIEW_REQUIRED',stage=STAGE,error=code(e),production_mutated=MUTATED,restart_attempted=False,automatic_retry=False)
    public(out)
