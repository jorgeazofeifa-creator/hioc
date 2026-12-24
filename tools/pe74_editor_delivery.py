#!/usr/bin/env python3
"""Guarded disabled Asset editor-only delivery; no Core restart or Asset writes."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import types
import urllib.request

HA_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_TOOLKIT=Path('/data/.hioc-pe73-completion-'+HA_MANIFEST[:16])
SESSION=Path('/data/.hioc-pe74-operator-session-v2')
FIX=Path('/data/.hioc-pe74-ha-yaml-fix-v1')
TX=Path('/data/.hioc-pe74-editor-fix-v1')
CONFIG='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
DASHBOARD='a9504b3ef9e5c71f97ca1dd29558967a7649e67f0db2e3a629a0b617c68a5568'
FIX_RECEIPT='13e6592a8e4f9ee688f0518982c3e8e0e7069d1bb24c0b6c48b412143ff3e35b'
FIXED_PY='34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7'
OLD='ed1228d1d4b221c015c0e1fb09bd0e5d39212437dc2f8049cf5eac3b90ed337f'
NEW='c0d086ace62dda04715845f75fd15b94ffcaf5ec91f719b25b8a895b4982b661'
SOURCE='homeassistant/www/hioc-asset-editor.js'
AUTH='PE74_DISABLED_EDITOR_FIX_APPROVED'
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

def verify_receipt(raw,expected):
    need(sha(raw)==expected,'SESSION_RECEIPT_DRIFT')
    v=json.loads(raw)
    need(v.get('result')=='HA_SESSION_RESTORED_DISABLED'
        and v.get('configuration_restored') is True
        and v.get('configuration_sha256')==CONFIG
        and v.get('operator_disabled_confirmed') is True
        and v.get('recurring_activation') is False
        and v.get('observation_enabled') is False
        and v.get('notifications_enabled') is False
        and v.get('fix_receipt_sha256')==FIX_RECEIPT
        and v.get('restoration_error') is None
        and v.get('restoration_observation',{}).get('ready') is True,
        'SESSION_CLOSURE_NOT_CONFIRMED')
    return v

def candidate(blob):
    need(re.fullmatch('[0-9a-f]{40}',blob) is not None,'BLOB_ID')
    url='https://api.github.com/repos/jorgeazofeifa-creator/hioc/git/blobs/'+blob
    req=urllib.request.Request(url,headers={'User-Agent':'HIOC-PE74-Editor','Accept':'application/vnd.github+json'})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req,timeout=30) as response:
        need(response.geturl()==url,'BLOB_ROUTE')
        encoded=response.read(2000001)
    need(len(encoded)<=2000000,'BLOB_SIZE')
    value=json.loads(encoded)
    need(value.get('sha')==blob and value.get('encoding')=='base64','BLOB_IDENTITY')
    raw=base64.b64decode(value['content'].replace(chr(10),''),validate=True)
    need(0<len(raw)<=MAX and sha(raw)==NEW,'CANDIDATE_DRIFT')
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob,'GIT_BLOB_DRIFT')
    return raw

def payloads(b,fs,expected):
    for name,path in b.d.FILES.items():
        digest=expected if name==SOURCE else FIXED_PY if name=='homeassistant/custom_components/hioc_operator/__init__.py' else b.d.MANIFEST[name][0]
        need(sha(fs.read(path,0o644))==digest,'INSTALLED_PAYLOAD_DRIFT')

def live_baseline(b,fs):
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        need('hioc_operator' not in api.call({'type':'get_config'})['components']
            and 'hioc_operator' not in api.call({'type':'get_services'}),'OPERATOR_NOT_DISABLED')
        need(sha(canon(api.call({'type':'lovelace/config','url_path':b.d.DASHBOARD})))==DASHBOARD,'DASHBOARD_DRIFT')
        rows=api.call({'type':'lovelace/resources/list'})
    need(isinstance(rows,list) and sum(isinstance(r,dict) and r.get('url')=='/local/hioc-asset-editor.js' for r in rows)==1,'EDITOR_RESOURCE_DRIFT')
    with fs._directory('') as parent:
        need(sha(read_at(parent,'configuration.yaml',0o644)[0])==CONFIG,'CONFIG_DRIFT')
    return sha(canon(rows))

def check_route(b,value,digest):
    need(value['frontend_origin']=='http://192.168.100.251:8123' and value['ha_address']=='192.168.100.251','LOCAL_ROUTE_DRIFT')
    observed=b.RouteProbe(value['frontend_origin'],value['ha_address'])('/local/hioc-asset-editor.js',digest)
    need(observed==dict(url='/local/hioc-asset-editor.js',sha256=digest,status=200,identity_encoding=True),'EDITOR_ROUTE_NOT_VERIFIED')

def main():
    global STAGE,MUTATED
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    need(len(sys.argv)==3 and re.fullmatch('[0-9a-f]{64}',sys.argv[1]) is not None,'RECEIPT_AND_BLOB_REQUIRED')
    expected,blob=sys.argv[1:]
    STAGE='RETAINED_SESSION_CLOSURE'
    session=open_dir(SESSION,0o700)
    try:
        verify_receipt(read_at(session,'receipt.json',0o600)[0],expected)
        intent=json.loads(read_at(session,'intent.json',0o600)[0])
        need(sha(read_at(session,'configuration.before',0o600)[0])==CONFIG,'ORIGINAL_CONFIGURATION_DRIFT')
    finally:os.close(session)
    fixed=open_dir(FIX,0o700)
    try:need(sha(read_at(fixed,'receipt.json',0o600)[0])==FIX_RECEIPT,'YAML_FIX_DRIFT')
    finally:os.close(fixed)
    need(not os.path.lexists(TX),'EDITOR_TRANSACTION_ALREADY_EXISTS')
    STAGE='DISABLED_BASELINE'
    c,q,b=toolkit();files,value,_,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root==intent['root'] and Path(files.parent).name==intent['private_name'],'PRIVATE_CONTEXT_DRIFT')
    with fs._directory('') as root:
        need(anchor(os.fstat(root))==intent['root_anchor'],'ROOT_DRIFT')
    payloads(b,fs,OLD)
    resources=live_baseline(b,fs)
    check_route(b,value,OLD)
    new=candidate(blob)
    print('Scope: replace only the disabled HIOC Asset editor JavaScript, retain verified backup, confirm HTTP route. No HA restart, dashboard change, Asset write or activation.',flush=True)
    with open('/dev/tty','r') as tty:
        print('Type '+AUTH+' to authorize:',flush=True)
        if tty.readline().strip()!=AUTH:return dict(result='EDITOR_DELIVERY_NOT_AUTHORIZED',production_mutated=False,restart_attempted=False)
    STAGE='DISABLED_EDITOR_DELIVERY'
    fs._live();need(live_baseline(b,fs)==resources,'RESOURCE_DRIFT');payloads(b,fs,OLD)
    data=open_dir(TX.parent)
    try:
        os.mkdir(TX.name,0o700,dir_fd=data);os.fsync(data);MUTATED=True
        tx=open_dir(TX,0o700)
    finally:os.close(data)
    try:
        with fs._directory('') as root,fs._directory('www') as target:
            raw,identity=read_at(target,'hioc-asset-editor.js',0o644)
            need(sha(raw)==OLD and sha(read_at(root,'configuration.yaml',0o644)[0])==CONFIG,'BEFORE_DRIFT')
            new_at(tx,'editor.before',raw)
            new_at(tx,'intent.json',canon(dict(authorization=AUTH,session_receipt_sha256=expected,old_sha256=OLD,new_sha256=NEW,source_blob=blob,configuration_sha256=CONFIG,target_anchor=anchor(os.fstat(target)),original_identity=list(identity),resources_sha256=resources)))
            temp='.pe74-editor-v1.tmp'
            new_at(target,temp,new,0o644)
            need(read_at(target,'hioc-asset-editor.js',0o644)==(raw,identity) and sha(read_at(root,'configuration.yaml',0o644)[0])==CONFIG,'PRE_REPLACE_DRIFT')
            os.replace(temp,'hioc-asset-editor.js',src_dir_fd=target,dst_dir_fd=target);os.fsync(target)
            need(read_at(target,'hioc-asset-editor.js',0o644)[0]==new,'REPLACEMENT_READBACK')
        _,fresh_value,_,fresh=c.private(q,b,'pi5')
        need(fresh._root==fs._root and fresh._proof['core_container']['id']==fs._proof['core_container']['id'],'CORE_CONTEXT_DRIFT')
        payloads(b,fresh,NEW)
        need(live_baseline(b,fresh)==resources,'RESOURCE_DRIFT')
        check_route(b,fresh_value,NEW);fresh._live()
        report=dict(result='ASSET_EDITOR_FIX_DELIVERED_DISABLED',old_sha256=OLD,new_sha256=NEW,backup_sha256=sha(read_at(tx,'editor.before',0o600)[0]),configuration_sha256=CONFIG,session_receipt_sha256=expected,route_verified=True,production_mutated=True,restart_attempted=False,recurring_activation=False,automatic_retry=False)
        new_at(tx,'receipt.json',canon(report))
        return report|{'receipt_sha256':sha(canon(report))}
    finally:os.close(tx)

if __name__=='__main__':
    try:out=main()
    except Exception as e:out=dict(result='STOP_EDITOR_DELIVERY_REVIEW_REQUIRED',stage=STAGE,error=code(e),production_mutated=MUTATED,restart_attempted=False,automatic_retry=False)
    public(out)
