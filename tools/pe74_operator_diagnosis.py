#!/usr/bin/env python3
"""Read-only diagnosis of the single completed PE74 attempt; no restart or retry."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

HA_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_TOOLKIT=Path('/data/.hioc-pe73-completion-'+HA_MANIFEST[:16])
HA_TX=Path('/data/.hioc-pe74-operator-session-v1')
HA_BEFORE='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
HA_INCLUDE='operator-session-v1-ha.json'
AUTH='PE74_OPERATOR_ONLY_TWO_CREATIONS_APPROVED'
SINCE='2026-12-24T04:53:20Z'
UNTIL='2026-12-24T05:00:40Z'
MAX=2*1024*1024
STAGE='ENTRY'

class Stop(ValueError):pass
def need(x,code):
    if not x:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def error_name(e):return str(e) if isinstance(e,Stop) else type(e).__name__
def fp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def no_acl(fd):
    import errno
    for name in ('system.posix_acl_access','system.posix_acl_default'):
        try:os.getxattr(fd,name)
        except OSError as e:need(e.errno==errno.ENODATA,'ACL_UNKNOWN')
        else:raise Stop('ACL_PRESENT')
def read_at(parent,name,mode,owner=(0,0),limit=MAX):
    need('/' not in name and name not in ('','.','..'),'LEAF_SCOPE')
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    try:
        s=os.fstat(fd);before=fp(s)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and (s.st_uid,s.st_gid)==owner and stat.S_IMODE(s.st_mode)==mode and 0<s.st_size<=limit,'FILE_SECURITY')
        no_acl(fd);raw=bytearray()
        while len(raw)<=limit:
            chunk=os.read(fd,min(65536,limit+1-len(raw)))
            if not chunk:break
            raw.extend(chunk)
        need(len(raw)==s.st_size and fp(os.fstat(fd))==before==fp(os.stat(name,dir_fd=parent,follow_symlinks=False)),'FILE_DRIFT')
        return bytes(raw)
    finally:os.close(fd)

# Fixed public-code helper in the real Core container; no HA service calls,
# no HA instance construction, no secret export, no network requests.
# Keep the helper source literal and closed; all variable inputs are public
# digests, exact private namespace basename and native root/role metadata.
CORE_HELPER=r'''
import hashlib, importlib.util, inspect, json, os, pathlib, re, stat, sys
def need(ok):
    if not ok:raise ValueError("CORE_PROBE_CONSTRAINT")
def sha(raw):return hashlib.sha256(raw).hexdigest()
name,expected_config,expected_code,uid,gid,dev,ino=sys.argv[1:]
need(re.fullmatch(r'hioc_pe73_[0-9a-f]{16}',name) is not None)
need(all(re.fullmatch(r'[0-9a-f]{64}',x) for x in (expected_config,expected_code)))
need((os.getuid(),os.geteuid(),os.getgid(),os.getegid())==(int(uid),int(uid),int(gid),int(gid)))
root=pathlib.Path('/config')
s=root.lstat();need(stat.S_ISDIR(s.st_mode) and (s.st_dev,s.st_ino)==(int(dev),int(ino)))
def read(path,expected,mode):
    need(all(not p.is_symlink() for p in (path,*path.parents)))
    s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==int(uid) and s.st_gid==int(gid) and stat.S_IMODE(s.st_mode)==mode and 0<s.st_size<=1048576)
    with path.open('rb') as f:raw=f.read(1048577)
    need(sha(raw)==expected);return raw
result={}
def stage(key,fn):
    try:
        fn();result[key]={'result':'PASS'}
    except Exception as e:
        out={'result':'FAIL','exception':type(e).__name__}
        if isinstance(e,ImportError):
            name=getattr(e,'name',None)
            if isinstance(name,str) and re.fullmatch(r'(?:homeassistant(?:\.[A-Za-z0-9_]+)*|voluptuous|cryptography)',name):out['module']=name
        result[key]=out
settings_path=root/name/'operator-session-v1-ha.json'
source_path=root/'custom_components'/'hioc_operator'/'__init__.py'
settings=json.loads(read(settings_path,expected_config,0o600))
source=read(source_path,expected_code,0o644)
need(set(settings)=={'operator','notifications','observations'} and settings['operator']['enabled'] is True and settings['notifications']==settings['observations']=={'enabled':False})
def yaml_loader():
    from homeassistant.util.yaml import load_yaml
    loaded=load_yaml(str(settings_path))
    need(loaded==settings)
stage('real_ha_yaml_loader',yaml_loader)
def import_api():
    import voluptuous
    from homeassistant.components.websocket_api.connection import current_connection
    from homeassistant.core import SupportsResponse, ServiceRegistry
    from homeassistant.exceptions import HomeAssistantError
    need(hasattr(current_connection,'get') and hasattr(SupportsResponse,'ONLY'))
    need('supports_response' in inspect.signature(ServiceRegistry.async_register).parameters)
stage('exact_ha_service_imports',import_api)
namespace={'__name__':'pe74_core_diagnostic','__file__':str(source_path)}
def public_module():
    exec(compile(source,str(source_path),'exec'),namespace)
    need(set(namespace['SERVICE_ROUTES'])=={'get_policy','create_asset_policy','update_asset_policy','get_operation_result','get_availability_status'})
stage('installed_operator_module',public_module)
schema={}
def inspect_yaml_contract():
    from homeassistant import config as ha_config
    fn=ha_config.async_process_component_config
    raw=inspect.getsource(fn)
    schema.update({'core_config_processor_sha256':sha(raw.encode()),
        'operator_has_config_schema':'CONFIG_SCHEMA' in namespace,
        'operator_has_platform_schema':'PLATFORM_SCHEMA' in namespace,
        'processor_references_config_schema':'CONFIG_SCHEMA' in raw,
        'processor_references_async_validate_config':'async_validate_config' in raw})
stage('real_ha_yaml_contract',inspect_yaml_contract)
if result['installed_operator_module']['result']=='PASS':
    for key in ('server_ca','client_certificate','client_key','assertion_key_file'):
        stage('private_'+key,lambda k=key:namespace['secret_path'](settings['operator'][k]))
    def construct_client():
        namespace['Client'](settings['operator'])
    stage('real_core_client_constructor',construct_client)
print(json.dumps({'result':'CORE_READ_ONLY_STAGES','stages':result,'yaml_contract':schema,'service_registration_attempted':False,'network_attempted':False,'production_mutated':False},sort_keys=True,separators=(',',':')))
'''

# No arbitrary log lines, config, request, secret or actor values are published.
# The selected HIOC records are classified into stable error fingerprints only.
FLAGS={
 'custom_component_discovered':r'custom integration hioc_operator|custom integration.*hioc_operator',
 'setup_started':r'setting up hioc_operator|setting up domain hioc_operator',
 'setup_completed':r'setup of domain hioc_operator took|setup of hioc_operator took|successfully set up hioc_operator',
 'yaml_not_supported':r'(?:does not|doesn.t|not) support(?:ed)? (?:configuration via |configuration using )?YAML|YAML configuration (?:is )?not supported|unsupported YAML configuration',
 'setup_failed':r'error (?:during |while )?set(?:ting )?up|setup failed|failed to set up|error during setup|unable to set up|setup of .* failed',
 'integration_not_found':r'integration .* not found|integration not found|no module named .*hioc_operator',
 'invalid_config':r'invalid config|invalid configuration|config(?:uration)? error|error loading yaml|yaml error|required key|extra keys not allowed',
 'trust_failed':r'HIOC trust configuration unavailable',
 'current_connection':r'current_connection',
 'supports_response':r'SupportsResponse|supports_response',
 'service_registration':r'async_register|service registration',
 'import_exception':r'ImportError|ModuleNotFoundError|cannot import name',
 'permission_exception':r'PermissionError|permission denied',
 'missing_file_exception':r'FileNotFoundError|no such file or directory',
 'type_exception':r'TypeError',
 'attribute_exception':r'AttributeError',
 'ssl_exception':r'SSLError|CERTIFICATE_VERIFY_FAILED|PEM lib',
 'bridge_exception':r'BridgeError',
 'homeassistant_exception':r'HomeAssistantError',
 'value_exception':r'ValueError|voluptuous\.Invalid',
 'async_exception':r'RuntimeError|coroutine.*never awaited',
}
def classify(raw):
    lines=raw.decode('utf-8',errors='replace').splitlines()
    hits=[i for i,x in enumerate(lines) if re.search(r'hioc_operator|HIOC trust configuration unavailable',x,re.I)]
    # Traceback continuation lines can contain the exception without the domain.
    # Stop at the next timestamped record; do not classify unrelated HA errors.
    selected=set()
    timestamp=re.compile(r'^\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}')
    for i in hits:
        selected.add(i)
        for j in range(i+1,min(len(lines),i+24)):
            if timestamp.search(lines[j]):break
            selected.add(j)
    vals=[lines[i] for i in sorted(selected)]
    return {'domain_mentions':len(hits),'matched_categories':{k:sum(bool(re.search(p,x,re.I)) for x in vals) for k,p in FLAGS.items() if any(re.search(p,x,re.I) for x in vals)}}

def docker_logs(core):
    need(re.fullmatch('[0-9a-f]{64}',core),'CORE_CONTAINER_ID')
    r=subprocess.run(['/usr/local/bin/docker','--config','/proc/pe73-no-client-config','--host','unix:///var/run/docker.sock',
        'container','logs','--since',SINCE,'--until',UNTIL,'--tail','2000',core],stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,
        env={'PATH':'/usr/local/bin:/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
    need(r.returncode==0 and len(r.stdout)+len(r.stderr)<=MAX,'BOUNDED_DOCKER_LOG_UNAVAILABLE')
    return classify(r.stdout+b'\n'+r.stderr)

def local_log(parent,name):
    # Existing optional log file in the proven HA root; only tail, no raw output.
    try:fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    except FileNotFoundError:return {'result':'ABSENT'}
    try:
        s=os.fstat(fd)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==0 and not s.st_mode&0o022,'LOG_FILE_SECURITY')
        os.lseek(fd,max(0,s.st_size-MAX),os.SEEK_SET);raw=bytearray()
        while len(raw)<MAX:
            b=os.read(fd,min(65536,MAX-len(raw)))
            if not b:break
            raw.extend(b)
        # Bound to the recorded UTC attempt in Docker logs; local logs use local
        # time and may include adjacent boots. Report only the domain category.
        return classify(bytes(raw))
    finally:os.close(fd)

def main():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    STAGE='RETAINED_INTENT_AND_RECEIPT'
    fd=os.open(str(HA_TX),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);need(s.st_uid==s.st_gid==0 and stat.S_IMODE(s.st_mode)==0o700,'TX_MODE');no_acl(fd)
        receipt_raw=read_at(fd,'receipt.json',0o600);receipt=json.loads(receipt_raw)
        intent_raw=read_at(fd,'intent.json',0o600);intent=json.loads(intent_raw)
        before=read_at(fd,'configuration.before',0o600)
        need(receipt['result']=='HA_SESSION_RESTORED_DISABLED' and receipt['error']=='HA_SERVICE_STATE_NOT_CONFIRMED' and
             receipt['configuration_restored'] is True and receipt['activation_confirmed'] is False and
             receipt['configuration_sha256']==sha(before)==HA_BEFORE and intent['authorization']==AUTH and intent['before_sha256']==HA_BEFORE,'ATTEMPT_RECEIPT_DRIFT')
    finally:os.close(fd)
    STAGE='ACCEPTED_CORE_BINDING'
    runner=HA_TOOLKIT/'tools/pe73_completion.py'
    need(not any(x.is_symlink() for x in (runner,*runner.parents)),'TOOLKIT_PATH')
    raw=runner.read_bytes();need(sha(raw)==HA_RUNNER,'RUNNER_DRIFT')
    c=types.ModuleType('pe74_diagnosis_toolkit');c.__file__=str(runner);sys.modules[c.__name__]=c
    exec(compile(raw,str(runner),'exec'),c.__dict__)
    c.toolkit(HA_MANIFEST);q,b=c.environment('pi5');files,plan,ctx,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root==intent['root'] and Path(files.parent).name==intent['private_name'],'PRIVATE_CONTEXT_DRIFT')
    with fs._directory('') as parent:
        s=os.fstat(parent)
        need([s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]==intent['root_anchor'] and read_at(parent,'configuration.yaml',0o644)==before,'RESTORED_CONFIG_DRIFT')
        log_results={}
        for name in ('home-assistant.log','home-assistant.log.1'):
            try:log_results[name]=local_log(parent,name)
            except Exception as e:log_results[name]={'result':'UNAVAILABLE','error':error_name(e)}
    retained=files.read(files.parent+'/'+HA_INCLUDE);expected=intent['operator_config_sha256']
    need(sha(retained)==expected,'RETAINED_OPERATOR_CONFIG_DRIFT')
    settings=json.loads(retained)
    need(set(settings)=={'operator','notifications','observations'} and settings['operator']['enabled'] is True and settings['notifications']==settings['observations']=={'enabled':False},'OPERATOR_CONFIG_SCOPE')
    source_name='homeassistant/custom_components/hioc_operator/__init__.py'
    expected_code=b.d.MANIFEST[source_name][0]
    need(sha(fs.read(b.d.FILES[source_name],0o644))==expected_code,'OPERATOR_PAYLOAD_DRIFT')
    # Fresh actual disabled state after restoration, same qualification transport.
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        services=api.call({'type':'get_services'});components=api.call({'type':'get_config'})['components']
    need('hioc_operator' not in services and 'hioc_operator' not in components,'OPERATOR_NOT_DISABLED')
    core=fs._proof['core_container']['id']
    STAGE='CORE_LOGS_AND_EXACT_LOAD_PREFLIGHT'
    try:log_results['bounded_docker']=docker_logs(core)
    except Exception as e:log_results['bounded_docker']={'result':'UNAVAILABLE','error':error_name(e)}
    anchor=fs._proof['core_filesystem']['anchors']['']
    env_result={}
    try:
        raw=fs._probe.docker('container','exec','--user','0:0','--workdir','/',core,'python3','-I','-B','-c',CORE_HELPER,
                intent['private_name'],expected,expected_code,'0','0',str(anchor['device']),str(anchor['inode']))
        env_result=json.loads(raw)
        need(env_result.get('result')=='CORE_READ_ONLY_STAGES' and env_result.get('production_mutated') is False,'CORE_RESULT_SCOPE')
    except Exception as e:env_result={'result':'CORE_PROBE_UNAVAILABLE','error':error_name(e)}
    fs._live()
    return dict(result='PE74_RETAINED_ACTIVATION_DIAGNOSIS',prior_receipt_sha256=sha(receipt_raw),
        intent_sha256=sha(intent_raw),restored_configuration_sha256=HA_BEFORE,operator_config_sha256=expected,
        logs=log_results,core=env_result,operator_loaded=False,operator_services_present=False,
        production_mutated=False,restart_attempted=False,automatic_retry=False)

if __name__=='__main__':
    try:out=main()
    except Exception as e:out=dict(result='STOP_DIAGNOSIS_REVIEW_REQUIRED',stage=STAGE,error=error_name(e),production_mutated=False,restart_attempted=False)
    print(canon(out).decode(),flush=True)
