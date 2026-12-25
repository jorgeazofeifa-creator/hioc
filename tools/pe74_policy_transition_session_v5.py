#!/usr/bin/env python3
"""Consolidated finite PE74 policy-transition and test-event retirement session.
Preserve both stopped attempts and exact scope. Owner authorized fixes and
execution without additional typed approval; finite operator control remains.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import stat
import subprocess
import sys
import time
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
HOME=Path('/home/jazofv1/hioc')
READINESS_COMMIT='7927616b17d811d48148a88cfe037ced21a4d2d7'
READINESS_SHA='9988eb963e4b4fbfb3dd51579ea4d8892f70d0d1b721b8d5dc885862f6f22f5c'
REVIEW_COMMIT='ce07505f0b9af3b0aa2a83dd27a647d806c13134'
REVIEW_SHA='da5da1bd7eaf53d43b787ede2ab497f3b8eeeef7137b5b0b306e4facef74c547'
HA_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_TOOLKIT=Path('/data/.hioc-pe73-completion-'+HA_MANIFEST[:16])
HA_V3_TX=Path('/data/.hioc-pe74-operator-session-v3')
HA_TRANSITION_V1_TX=Path('/data/.hioc-pe74-policy-transitions-v1')
HA_TRANSITION_V2_TX=Path('/data/.hioc-pe74-policy-transitions-v2')
HA_TX=Path('/data/.hioc-pe74-policy-transitions-v4')
HA_V2_TX=Path('/data/.hioc-pe74-operator-session-v2')
HA_EDITOR_TX=Path('/data/.hioc-pe74-editor-fix-v1')
HA_PRIOR_TX=Path('/data/.hioc-pe74-operator-session-v1')
HA_FIX_TX=Path('/data/.hioc-pe74-ha-yaml-fix-v1')
PI3_PRIOR_RECEIPT='7c9fd4411a88d23934f2c83a59703aa8d9cc44a6e2d7cf77d6fd00cda27637f7'
PI3_V2_RECEIPT='263fbeab868faf92fad4b2f7eda68689f3446e9c15fadd81fc5bf3e9ea90ce0e'
HA_V2_RECEIPT='5046d894e265a7ce613a8564b55b54208bcacac01aad2ecc62135697bfa96fb0'
HA_EDITOR_RECEIPT='98f7f94cd30d708c899ac8679fa27959f7f6b09348829ac2e8cfe87db64e42a4'
HA_EDITOR_OLD='ed1228d1d4b221c015c0e1fb09bd0e5d39212437dc2f8049cf5eac3b90ed337f'
HA_EDITOR_NEW='c0d086ace62dda04715845f75fd15b94ffcaf5ec91f719b25b8a895b4982b661'
HA_EDITOR_FILE='homeassistant/www/hioc-asset-editor.js'
HA_EDITOR_BLOB='ef95f8f6d751e9f9833ddf2fc5c259ab17c0fdc1'
HA_PRIOR_RECEIPT='2d4eaf6ca8d73e01a4088911496416f31bcd14fba6fab34684f4cccc2b6ea7e0'
HA_FIX_RECEIPT='13e6592a8e4f9ee688f0518982c3e8e0e7069d1bb24c0b6c48b412143ff3e35b'
HA_FIX_PROOF='c550989a799c8641a82cc7671bb078b541195af25ef7344ff9dae35034f43526'
HA_OLD_SOURCE='ebf4d61bdc2bdd1d5757d420c0fd520c08101ff665976d8128c105eb8ad2547d'
HA_FIXED_SOURCE='34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7'
HA_OPERATOR_FILE='homeassistant/custom_components/hioc_operator/__init__.py'
HA_INCLUDE_SHA='e6f06e550b029dcf6770858435a53b006902166a6e10ca350546d294a45b70e4'
HA_BEFORE='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
INITIAL_STORE_SHA='a8605d0cd7d4ccb92174ec99aa40bde5f6f69a1439d55ae9f0f173bb231ba6b3'
HA_DASHBOARD='a9504b3ef9e5c71f97ca1dd29558967a7649e67f0db2e3a629a0b617c68a5568'
AUTH='PE74_BOUNDED_TEN_POLICY_TRANSITIONS_OPERATOR_EXECUTION'
OPS=frozenset(('get','create','result','availability_status'))
SERVICES={'get_policy','create_asset_policy','update_asset_policy','get_operation_result','get_availability_status'}
BACKEND_SECONDS=14400
HA_READY_SECONDS=1800
STEP_SECONDS=1800
UI_SECONDS=10800
FINISH_SECONDS=1800
PRIOR_PREFIX='policy-transitions-v1-'
PRIOR_STOP_SHA='0b2ce3388e0cec08afcc8e40c6eef68e1e3338fca3c4c1091a801f55b6f96a31'
SECOND_PREFIX='policy-transitions-v2-'
PARTIAL_PREFIX='policy-transitions-v4-'
PREFIX='policy-transitions-v5-'
PARTIAL_RECEIPT='939b10885cb69f45ceed7e53adab4bd464443d2f79e120fe1db335db7116426c'
PARTIAL_STORE='a219ecdbefc75014f16a245e69368ffa1e49c4a45b0e06de467654c077b98bb3'
PARTIAL_ENGINE='82ad83844e2a04761cf906c287654508725db8178eb6dd7bd957cad7ef541675'
PARTIAL_OBS='e2abbb1ae1abce9435d9739adb1dc34eb1d9aeeed1a4549844387c83f3b07edb'
SECOND_STOP_SHA='5d89dc9f35f1b99c4935a06995107f13fdb94530ccc47c0a9e990bcf7970a735'
SECOND_ENGINE='1a2f4b975c2faac5a07ec8f70bf7ccd40f430a4e695a97463f658ea20135f769'
SECOND_OBS='d487cc99b0beff335c5ee44fb2942187f8c3bb2e6d4691216cd976599fb84039'
RECOVERY_RELEASE='fd7980d30ec1c8795844e4ba417cc21cecbd5261'
RECOVERY_RUNNER_SHA='8aecfde9ec2870114579f747846aada3a8fd6a4ebfd240703aec1b46313df587'
REVIEW_RELEASE='9df016b6765c1f1d53e55056243afcda403dad9d'
REVIEW_RUNNER_SHA='82665baeef368dfe80e1ba36bb8c6d11582e38d9dcc61a004ca7da6d461d0ffe'
HA_INCLUDE='operator-session-v1-ha.json'  # exact retained, verified include
STARTUP_SECONDS=300
STARTUP_ATTEMPTS=20
MAX=1048576
STAGE='ENTRY'

class Stop(ValueError):pass
def need(x,code):
    if not x:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(x):print(canonical(x).decode(),flush=True)
def code(e):
    # All public failure details are fixed uppercase codes or exception class,
    # never raw configuration, token, entity IDs, logs or error messages.
    name=str(e)
    if isinstance(e,Stop) or (type(e).__name__=='Stop' and re.fullmatch(r'[A-Z][A-Z0-9_]{2,99}',name)):return name
    return type(e).__name__
def fp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def anchor(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid)
def no_acl(fd):
    import errno
    for key in ('system.posix_acl_access','system.posix_acl_default'):
        try:os.getxattr(fd,key)
        except OSError as e:need(e.errno==errno.ENODATA,'ACL_UNKNOWN')
        else:raise Stop('ACL_PRESENT')

def read_fd(fd,max_size=MAX):
    raw=bytearray()
    while len(raw)<=max_size:
        b=os.read(fd,min(65536,max_size+1-len(raw)))
        if not b:break
        raw.extend(b)
    need(0<len(raw)<=max_size,'READ_SIZE');return bytes(raw)

def read_at(parent,name,owner,mode,max_size=MAX):
    need('/' not in name and name not in ('','.','..'),'LEAF_NAME')
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    try:
        st=os.fstat(fd);before=fp(st)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_uid,st.st_gid)==owner and
             stat.S_IMODE(st.st_mode)==mode and 0<st.st_size<=max_size,'FILE_SECURITY')
        no_acl(fd);raw=read_fd(fd,max_size)
        need(len(raw)==st.st_size and before==fp(os.fstat(fd))==fp(os.stat(name,dir_fd=parent,follow_symlinks=False)),'FILE_DRIFT')
        no_acl(fd);return raw,before
    finally:os.close(fd)

def new_at(parent,name,raw,mode=0o600):
    need('/' not in name and name not in ('','.','..') and 0<len(raw)<=MAX,'NEW_FILE_SCOPE')
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode,dir_fd=parent)
    try:
        os.fchmod(fd,mode);no_acl(fd)
        with os.fdopen(fd,'wb',closefd=False) as f:f.write(raw);f.flush();os.fsync(fd)
        need(stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_nlink==1,'NEW_FILE_SECURITY')
    finally:os.close(fd)
    os.fsync(parent)

def load_module(name,raw,path,expected):
    need(sha(raw)==expected,'MODULE_IDENTITY_DRIFT')
    m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def git_module(name,commit,path,expected):
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',commit+':'+path],cwd=SOURCE,timeout=20)
    return load_module(name,raw,SOURCE/path,expected)

def narrowed(value):
    """Stock adapter, exact two-ID ACL, only read and explicit create routes."""
    required={'enabled','bind_address','port','ha_address','server_certificate','server_key','client_ca','issuer_trusts'}
    need(set(value)==required|{'observation_trusts','profile_file','local_observation_trust'} and
         value['enabled'] is True and value['bind_address']=='192.168.100.252' and
         value['ha_address']=='192.168.100.251' and value['port']==18443,'BOUNDED_BACKEND_SHAPE')
    out={k:copy.deepcopy(value[k]) for k in required}
    need(len(out['issuer_trusts'])==1,'OPERATOR_ISSUER_SCOPE')
    trust=out['issuer_trusts'][0];need(trust['enabled'] is True and len(trust['actors'])==1,'OPERATOR_ACTOR_SCOPE')
    for actor,grants in trust['actors'].items():
        need(set(grants)==OPS|{'update'} and all(type(x) is list and len(x)==2 and len(set(x))==2 for x in grants.values())
             and all(x==grants['get'] for x in grants.values()),'TWO_ASSET_GRANT_SCOPE')
        trust['actors'][actor]={k:v for k,v in grants.items() if k in OPS}
    return out

def wait_tty(seconds,prompt,proc=None):
    print(prompt,flush=True);end=time.monotonic()+seconds
    try:
        with open('/dev/tty','r') as tty:
            while time.monotonic()<end:
                if proc is not None and proc.poll() is not None:return 'CHILD_EXITED'
                wait=max(0,min(1,end-time.monotonic()))
                if select.select([tty],[],[],wait)[0]:
                    raw=tty.readline()
                    if raw=='':return 'TTY_EOF'
                    if raw.strip() in ('','DONE'):return 'DONE'
                    if raw.strip()=='STOP':return 'STOP'
                    print('Press Enter when finished, or Ctrl+C to close.',flush=True)
    except KeyboardInterrupt:return 'STOP'
    return 'TIME_LIMIT'

def ports(proc):
    raw=subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10)
    if not raw.strip():return False
    rows=raw.decode().splitlines();need(len(rows)==1 and '192.168.100.252:18443' in rows[0],'LISTENER_BINDING')
    ids=re.findall(r'pid=(\d+)',rows[0]);need(bool(ids),'LISTENER_OWNER_UNOBSERVED')
    need(all(os.getpgid(int(pid))==proc.pid for pid in ids),'LISTENER_OWNER_DRIFT');return True

def close_child(proc):
    if proc.poll() is None:
        proc.terminate()  # GNU timeout propagates to only its launched child.
        try:proc.wait(timeout=12)
        except subprocess.TimeoutExpired:
            # Exact newly created owned process group, never a legacy process.
            need(os.getpgid(proc.pid)==proc.pid,'OWNED_PROCESS_GROUP_DRIFT')
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)

def check_created(store,prior,new,backups,allowed,issuer_digest,actor_digest):
    from hioc.availability_contract import digest
    from hioc.assets import OPERATOR_FIELDS
    ids=set(new['assets']);n=len(ids)
    need(ids<=set(allowed) and new['schema_version']=='2.0' and new['store_epoch']==prior['store_epoch'] and
         new['store_revision']==prior['store_revision']+n and new['asset_count']==n,'ASSET_CREATION_SCOPE')
    for key,rec in new['assets'].items():
        need(rec['revision']==1 and rec['update_source']=='operator_ha' and
             all(rec[f] is None for f in OPERATOR_FIELDS) and rec['expected_availability'] is allowed[key] and
             rec['infrastructure_device'] is False and rec['infrastructure_type'] is None,'UNEXPECTED_CREATED_POLICY')
    # Each actual commit's native backup retains the full preceding store, so
    # the first immutable receipt can be proven even if its TTL later expires.
    need(len(backups)==n,'CREATION_BACKUP_COUNT')
    history={}
    for path in backups:
        v,raw=store.load_backup(path.name);rev=v['store_revision']
        need(rev not in history,'DUPLICATE_CREATION_BACKUP');history[rev]=(v,raw)
    seq=[history[prior['store_revision']+i][0] for i in range(n)]+[new]
    need(seq[0]==prior,'CREATION_PRIOR_MISMATCH')
    if n:need(sha(history[prior['store_revision']][1])==INITIAL_STORE_SHA,'CREATION_PRIOR_BYTES')
    receipts=[]
    for a,b in zip(seq,seq[1:]):
        added=set(b['assets'])-set(a['assets'])
        need(len(added)==1 and all(b['assets'][k]==v for k,v in a['assets'].items()),'CREATION_CHAIN')
        key=next(iter(added));found=[r for r in b['policy_requests'] if r['asset_id']==key and
                r['committed_store_revision']==b['store_revision']]
        need(len(found)==1,'CREATION_RECEIPT_MISSING')
        r=found[0]
        need(r['issuer_digest']==issuer_digest and r['actor_digest']==actor_digest and r['outcome']=='changed' and
             r['committed_revision']==1,'CREATION_RECEIPT_SCOPE')
        payload=dict(asset_id=key,store_epoch=a['store_epoch'],expected_store_revision=a['store_revision'],
            expected_revision=None,operation_id=r['operation_id'],fields=dict(expected_availability=allowed[key],
            infrastructure_device=False,infrastructure_type=None))
        need(r['request_sha256']==digest(payload),'CREATION_REQUEST_FIELDS_DRIFT')
        receipts.append({'asset_ref':digest(key),'receipt_sha256':digest(r),'revision':1,'store_revision':b['store_revision'],
                         'expected_availability':allowed[key]})
    return receipts

def verify_prior_pi3(receipt):
    need(receipt.get('result')=='BOUNDED_CREATION_INCOMPLETE' and receipt.get('listener_active') is False
         and receipt.get('asset_count')==0 and receipt.get('store_revision')==1
         and receipt.get('store_sha256')==INITIAL_STORE_SHA and receipt.get('creation_receipts')==[]
         and receipt.get('recurring_activation') is False
         and receipt.get('historical_p_gap_preserved') is True
         and receipt.get('protection_disposition')=='INDEPENDENT_REVIEW_REQUIRED','PRIOR_SESSION_NOT_EMPTY_STOPPED')

# Full fields exactly match the existing editor's explicit save body.
def fields(expected,infra=False,kind=None):
    return dict(expected_availability=expected,infrastructure_device=infra,infrastructure_type=kind)
TRANSITIONS=[
 ('target',fields(False),'T05 / retire test events','Wyze Regleta: Expected Availability OFF; Infrastructure OFF; type is hidden when OFF (leave it unassigned).'),
 ('peer',fields(False,True),'T08','Office Main Light 1: Infrastructure Device ON, type Unassigned / Unknown; Expected Availability stays OFF.'),
 ('peer',fields(False,True,'other_infrastructure'),'T10','Office Main Light 1: temporarily select Other Infrastructure; keep Infrastructure ON and Expected OFF.'),
 ('peer',fields(False,False,'other_infrastructure'),'T09','Office Main Light 1: Infrastructure OFF; retain the inactive Other Infrastructure type.'),
 ('peer',fields(False,True,'other_infrastructure'),'T11','Office Main Light 1: Infrastructure ON; confirm Other Infrastructure is restored.'),
 ('peer',fields(False,True),'RESTORE_TYPE','Office Main Light 1: select Unassigned / Unknown; Infrastructure ON, Expected OFF.'),
 ('peer',fields(False),'RESTORE_INFRA','Office Main Light 1: Infrastructure OFF, Expected OFF; type unassigned.'),
 ('target',fields(True),'T04','Wyze Regleta: Expected Availability ON, Infrastructure OFF.'),
 ('target',fields(False),'PREPARE_FRESH_ON','Wyze Regleta: Expected Availability OFF, Infrastructure OFF.'),
 ('target',fields(True),'T03','Wyze Regleta: Expected Availability ON, Infrastructure OFF.'),
]
# The original adapter authenticates and checks ACL before this extra mutation
# gate. Native revision, replay, durability and authorization checks stay intact.
ADAPTER_GUARD=r'''
import hashlib,json,sys,os
from pathlib import Path
path,expected,home,config,evidence=sys.argv[1:]
raw=Path(path).read_bytes()
assert len(raw)<=1048576 and hashlib.sha256(raw).hexdigest()==expected
sys.path.insert(0,str(Path(home)/'pi4/lib'))
from hioc.asset_policy import PolicyService
from hioc.availability_contract import require, strict_json
from hioc.availability_server import private_file
original=PolicyService.mutate_policy
def guarded(self,operation,payload,issuer,actor,reauthorize):
    require(operation=='update','FORBIDDEN')
    rev=payload['expected_store_revision']
    require(type(rev) is int and 10<=rev<=12,'FORBIDDEN')
    gate=Path(evidence)/('policy-transitions-v5-step-'+str(rev)+'.json')
    require(gate.is_file() and not gate.is_symlink(),'FORBIDDEN')
    value=strict_json(Path(private_file(str(gate))).read_bytes(),limit=8192,depth=3)
    require(value=={k:payload[k] for k in ('asset_id','store_epoch','expected_store_revision','expected_revision','fields')},'FORBIDDEN')
    return original(self,operation,payload,issuer,actor,reauthorize)
PolicyService.mutate_policy=guarded
sys.argv=[path,'--home',home,'--configuration',config,'--serve']
exec(compile(raw,path,'exec'),{'__name__':'__main__','__file__':path})
'''

def verified_transition(store,prior,current,gate,backup_paths,issuer_digest,actor_digest,prior_sha):
    from hioc.availability_contract import digest
    key=gate['asset_id'];old=prior['assets'][key];new=current['assets'][key]
    need(current['store_revision']==prior['store_revision']+1 and current['store_epoch']==prior['store_epoch']
        and current['asset_count']==prior['asset_count']==2 and set(current['assets'])==set(prior['assets'])
        and all(current['assets'][k]==v for k,v in prior['assets'].items() if k!=key),'TRANSITION_STORE_SCOPE')
    expected=dict(old,**gate['fields'])
    expected.update(revision=old['revision']+1,update_source='operator_ha',updated_at=new['updated_at'])
    need(new==expected,'TRANSITION_FIELDS_OR_PROVENANCE')
    found=[x for x in current['policy_requests'] if x['committed_store_revision']==current['store_revision']]
    need(len(found)==1,'TRANSITION_RECEIPT_COUNT');receipt=found[0]
    need(receipt['asset_id']==key and receipt['issuer_digest']==issuer_digest and receipt['actor_digest']==actor_digest
        and receipt['outcome']=='changed' and receipt['committed_revision']==new['revision']
        and receipt['request_sha256']==digest(gate|{'operation_id':receipt['operation_id']}),'TRANSITION_RECEIPT_DRIFT')
    need(len(backup_paths)==1,'TRANSITION_BACKUP_COUNT')
    previous,raw=store.load_backup(next(iter(backup_paths)).name)
    need(previous==prior and sha(raw)==prior_sha,'TRANSITION_BACKUP_DRIFT')
    return dict(asset_ref=digest(key),revision=new['revision'],store_revision=current['store_revision'],
        receipt_sha256=digest(receipt),backup_sha256=sha(raw),fields=gate['fields'])

def verify_idle_stop(receipt,store_sha,engine_sha,obs_sha,events,expected_count=10):
    need(receipt['result']=='STOP_TRANSITIONS_REVIEW_REQUIRED' and receipt['error']=='HA_SESSION_NOT_READY'
        and receipt['completed_steps']==receipt['source_rounds']==0 and receipt['steps']==[]
        and receipt['store_revision']==3 and receipt['store_sha256']==store_sha
        and receipt['engine_sha256']==engine_sha and receipt['observation_sha256']==obs_sha
        and receipt['test_outbox']==[dict(event_id=k,grant_present=False,state='PENDING_AUTHORIZATION') for k in sorted(events)]
        and all(receipt[k] is False for k in ('listener_active','notifications_dispatched','recurring_activation','automatic_retry','test_outbox_retired'))
        and receipt['historical_p_gap_preserved'] is True and receipt['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED'
        and (expected_count is None or len(receipt['differences'])==expected_count) and all(x['session_candidate'] is False and x['allowed'] is False for x in receipt['differences']),
        'PRIOR_IDLE_STOP_DRIFT')


def verify_ha_idle_restoration(prior,intent,before,recovery=None):
    need(prior['activation_confirmed'] is True and prior['activation_observation']['ready'] is True
        and all(prior[k] is False for k in ('recurring_activation','observation_enabled','notifications_enabled','automatic_retry')),
        'PRIOR_TRANSITION_HA_ACTIVATION_DRIFT')
    need(sha(before)==HA_BEFORE and intent['before_sha256']==HA_BEFORE and intent['authorization']==AUTH
        and intent['active_sha256']=='71a2c4e1a33593331b838a4b83a79be14acc1c594fe8b42eaee2a908b223775b'
        and intent['operator_config_sha256']==HA_INCLUDE_SHA
        and prior['tuya_baseline']==health_summary(intent['tuya_baseline'])
        and prior['activation_observation']['last']['operator_confirmed'] is True
        and prior['activation_observation']['last']['operator_service_count']==5,
        'PRIOR_TRANSITION_HA_INTENT_DRIFT')
    if recovery is None:
        need(prior['result']=='HA_SESSION_RESTORED_DISABLED'
            and prior['configuration_restored'] is True and prior['configuration_sha256']==HA_BEFORE
            and prior['operator_disabled_confirmed'] is True and prior['error'] is None and prior['restoration_error'] is None,
            'PRIOR_TRANSITION_HA_RESTORATION_UNCONFIRMED')
        observation=prior['restoration_observation']
    else:
        # Accept only the exact known interrupted restoration shape, with
        # independent recovery receipt from the original pinned v1 runner.
        need(prior['result']=='HA_RESTORATION_REVIEW_REQUIRED' and prior['reason']=='STOP'
            and prior['configuration_restored'] is False and prior['configuration_sha256'] is None
            and prior['operator_disabled_confirmed'] is False and prior['error'] is None
            and prior['restoration_error']=='KeyboardInterrupt' and prior['restoration_observation'] is None,
            'PRIOR_TRANSITION_INTERRUPTION_DRIFT')
        need(recovery['result']=='HA_EXPLICIT_RESTORATION_VERIFIED'
            and recovery['configuration_sha256']==HA_BEFORE and recovery['recurring_activation'] is False
            and type(recovery['restart_attempted']) is bool,'PRIOR_EXPLICIT_RECOVERY_UNCONFIRMED')
        observation=recovery['restoration_observation']
    last=observation['last']
    health=last['tuya_health']
    need(observation['ready'] is True and last['core_ready'] is True and last['operator_confirmed'] is True
        and last['operator_component'] is False and last['operator_service_count']==0
        and last['error'] is None and health['recovered'] is True and health['tuya_component_loaded'] is True
        and all(health[k]==0 for k in ('baseline_available_not_recovered','baseline_present_missing','baseline_registered_missing')),
        'PRIOR_TRANSITION_HA_HEALTH_UNCONFIRMED')


def verify_baseline_stop(receipt,store_sha,events):
    need(receipt['result']=='STOP_TRANSITIONS_REVIEW_REQUIRED' and receipt['error']=='OPERATOR_STEP_TIMEOUT_NO_RETRY'
        and receipt['completed_steps']==0 and receipt['source_rounds']==1 and receipt['steps']==[]
        and receipt['store_revision']==3 and receipt['store_sha256']==store_sha
        and receipt['engine_sha256']==SECOND_ENGINE and receipt['observation_sha256']==SECOND_OBS
        and receipt['test_outbox']==[dict(event_id=k,grant_present=False,state='PENDING_AUTHORIZATION') for k in sorted(events)]
        and all(receipt[k] is False for k in ('listener_active','notifications_dispatched','recurring_activation','automatic_retry','test_outbox_retired'))
        and receipt['historical_p_gap_preserved'] is True and receipt['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED'
        and len(receipt['differences'])==19 and sum(x['session_candidate'] for x in receipt['differences'])==7
        and all(x['allowed'] is False for x in receipt['differences']),'SECOND_BASELINE_STOP_DRIFT')

def verify_second_baseline(q,state,rows,ids,last,events):
    from hioc.availability_contract import digest,timestamp
    from hioc.availability_local_source import validate_batch
    validate_batch(rows)
    target,peer=ids
    key=digest(['pe7_expected_availability',target])
    need(set(state['cases'])=={key} and set(state['evaluations'])==set(ids) and state['legacy_active'] is None,'SECOND_BASELINE_SCOPE')
    case=state['cases'][key]
    need(case['incident_id']==q.INCIDENT and case['episode']==1 and case['lifecycle']=='resolved'
        and case['availability_state']=='AVAILABLE' and case['resolved_at']==last['evaluated_at']
        and case['policy_revision']==1 and case['suppression_reason'] is None
        and set(case['events'])=={x['event_id'] for x in events},'SECOND_BASELINE_CASE_DRIFT')
    ordered=[next(x for x in rows if x['asset_id']==k) for k in ids]
    need(all(x['evidence_kind']=='POSITIVE' and timestamp(x['observed_at'])>timestamp(last['observed_at']) for x in ordered),'SECOND_BASELINE_OBSERVATION_DRIFT')
    snaps=[state['evaluations'][k] for k in ids]
    need([x['evaluation']['availability_state'] for x in snaps]==['AVAILABLE','NOT_MONITORED']
        and all(x['policy_revision']==1 for x in snaps) and snaps[0]['machine']['negative_count']==0
        and snaps[0]['machine']['positive_count']==1 and case['machine']==snaps[0]['machine']
        and snaps[1]['observations']==[],'SECOND_BASELINE_EVALUATION_DRIFT')
    need(set(state['outbox'])=={x['event_id'] for x in events}
        and all(x['state']=='PENDING_AUTHORIZATION' and x['grant'] is None and x['asset_id']==target
            and x['event']['incident_id']==q.INCIDENT for x in state['outbox'].values()),'SECOND_BASELINE_OUTBOX_DRIFT')


def verify_partial_stop(receipt,events):
    need(receipt['result']=='STOP_TRANSITIONS_REVIEW_REQUIRED' and receipt['error']=='AssetLockTimeout'
        and receipt['prior_idle_stop_sha256']==PRIOR_STOP_SHA and receipt['second_idle_stop_sha256']==SECOND_STOP_SHA
        and receipt['completed_steps']==6 and receipt['source_rounds']==2 and len(receipt['steps'])==6
        and receipt['store_revision']==10 and receipt['store_sha256']==PARTIAL_STORE
        and receipt['engine_sha256']==PARTIAL_ENGINE and receipt['observation_sha256']==PARTIAL_OBS
        and receipt['test_outbox']==[dict(event_id=k,grant_present=False,state='CANCELLED') for k in sorted(events)]
        and all(receipt[k] is False for k in ('listener_active','notifications_dispatched','recurring_activation','automatic_retry'))
        and receipt['test_outbox_retired'] is True and receipt['historical_p_gap_preserved'] is True
        and receipt['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED'
        and len(receipt['differences'])==31 and sum(x['session_candidate'] for x in receipt['differences'])==19
        and all(x['allowed'] is False for x in receipt['differences']),'PARTIAL_STOP_DRIFT')

def verify_partial_chain(store,t,evidence,prior,backups,receipt,cohort,issuer_digest,actor_digest):
    from hioc.availability_contract import digest
    need(len(backups)==7,'PARTIAL_BACKUP_COUNT')
    chain={}
    for f in backups:
        value,raw=store.load_backup(f.name);rev=value['store_revision']
        need(rev not in chain,'PARTIAL_BACKUP_DUPLICATE')
        chain[rev]=(value,sha(raw),f)
    need(set(chain)==set(range(3,10)) and chain[3][1]==receipt['steps'][0]['backup_sha256'],'PARTIAL_BACKUP_REVISIONS')
    chain[10]=(prior,PARTIAL_STORE,None)
    verified=[]
    for n,(role,fields,label,_) in enumerate(TRANSITIONS[:7],1):
        prev,prevsha,backup=chain[n+2];current=chain[n+3][0];key=cohort[role]
        gate=dict(asset_id=key,store_epoch=prev['store_epoch'],expected_store_revision=prev['store_revision'],
            expected_revision=prev['assets'][key]['revision'],fields=fields)
        need(t.read(evidence,PARTIAL_PREFIX+'step-'+str(n+2)+'.json')==canonical(gate),'PARTIAL_STEP_GATE_DRIFT')
        entry=verified_transition(store,prev,current,gate,{backup},issuer_digest,actor_digest,prevsha)
        if n<=6:
            saved=receipt['steps'][n-1]
            need(t.read(evidence,PARTIAL_PREFIX+f'result-{n}.json')==canonical(saved)
                and all(saved[k]==v for k,v in entry.items()) and saved['step']==n and saved['test']==label
                and saved['states']==['NOT_MONITORED','NOT_MONITORED'] and saved['test_events_cancelled'] is True,
                'PARTIAL_STEP_RESULT_DRIFT')
            if n==1:need(saved['fresh_source_at_commit'] is True and saved['fresh_source_at_evaluation'] is True,'PARTIAL_T05_DRIFT')
            verified.append(saved)
        else:verified.append(entry)
    return verified

def retry_lock(operation,unchanged,*,seconds=120):
    # Only retry acquisition errors, never an uncertain or changed write.
    from hioc.assets import AssetLockTimeout
    end=time.monotonic()+seconds
    while True:
        try:return operation()
        except AssetLockTimeout:
            need(unchanged() and time.monotonic()<end,'LOCK_CONTENTION_REVIEW_REQUIRED')
            time.sleep(1)


def pi3():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='RETAINED_RECOVERY_AND_POLICY'
    q=git_module('pe74_recovery',RECOVERY_RELEASE,'tools/pe74_source_recovery_session.py',RECOVERY_RUNNER_SHA)
    check=git_module('pe74_source_review',REVIEW_RELEASE,'tools/pe74_source_evidence_review.py',REVIEW_RUNNER_SHA)
    r=q.reviewer();v=r.module()
    review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.assets import AssetLock,AssetLockTimeout
    from hioc.availability_contract import digest,strict_json,timestamp
    from hioc.availability_incidents import EngineState,validate_state
    from hioc.availability import AvailabilityReader
    from hioc.availability_local_source import TARGET,PEER
    d,controller,record=cont.delivery_identity(p,t);_,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    need(not any(x.name.startswith(PREFIX) for x in p.EVIDENCE.iterdir()),'TRANSITION_SESSION_EXISTS_NO_RETRY')
    for n,expected in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==expected,'PREPARED_CONFIGURATION_DRIFT')
    profiles=t.profile_assessment();need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    refs={digest(k):k for k in profiles};need(set(refs)=={TARGET,PEER},'COHORT_DRIFT')
    ids=[refs[TARGET],refs[PEER]];cohort={'target':ids[0],'peer':ids[1]}
    store=PolicyStore(p.HOME);service=PolicyService(store)
    engine=EngineState(p.HOME/p.ENGINE,Path(p.INCIDENT_LOCK));obs=p.HOME/p.OBS/'observations.json'
    prior=store.load_store()
    need(sha(store.read_bytes(store.store_path))==PARTIAL_STORE and store.durability_pair_confirmed(prior)
        and all(service.attachment(k)=='strong' for k in ids),'PRIOR_POLICY_DRIFT')
    need(sha(store.read_bytes(engine.path))==PARTIAL_ENGINE and sha(store.read_bytes(obs))==PARTIAL_OBS
        and not os.path.lexists(p.HOME/'config/pe7_availability.json'),'RECOVERY_STATE_DRIFT')
    old_raw=p.read_capture(t,evidence,q.V3_PREFIX+'receipt');need(sha(old_raw)==q.V3_RECEIPT,'OUTAGE_RECEIPT_DRIFT')
    recovery_raw=p.read_capture(t,evidence,q.PREFIX+'receipt');need(sha(recovery_raw)==check.RECOVERY,'RECOVERY_RECEIPT_DRIFT')
    rounds,events=check.success_chain(q,q.validate_retained(json.loads(old_raw),r.FINAL_STORE),json.loads(recovery_raw),r.FINAL_STORE)
    rows=strict_json(store.read_bytes(obs),limit=262144,depth=6)['observations']

    cfg=json.loads(t.read(files,'backend.bounded.json'));trust=cfg['issuer_trusts'][0]
    actor=next(iter(trust['actors']));grants=trust['actors'][actor]
    need(len(cfg['issuer_trusts'])==len(trust['actors'])==1 and trust['enabled'] is True
        and set(grants)=={'get','create','update','result','availability_status'}
        and all(type(x) is list and len(x)==2 and set(x)==set(ids) for x in grants.values())
        and cfg['local_observation_trust']['enabled'] is True and cfg['observation_trusts']==[],'TRANSITION_SCOPE')
    trust['actors'][actor]={k:grants[k] for k in ('get','update','result','availability_status')}
    source_path=p.HOME/q.SOURCE_BIN;source_sha=controller.snapshot()[q.SOURCE_BIN]['sha256']
    adapter_path=p.HOME/'pi4/bin/hioc-availability-adapter.py';adapter_sha=controller.snapshot()['pi4/bin/hioc-availability-adapter.py']['sha256']
    need(sha(source_path.read_bytes())==source_sha and sha(adapter_path.read_bytes())==adapter_sha,'RUNTIME_DRIFT')
    engine_path=p.HOME/q.ENGINE_BIN
    need(not any(x.is_symlink() for x in (engine_path,*engine_path.parents)),'ENGINE_RUNTIME_DRIFT')
    need(json.loads(t.read(files,'engine.bounded.json'))==dict(enabled=True,policy_profiles=profiles,notifications_enabled=False),'EVALUATOR_SCOPE')
    engine_mod=v.load_module('pe74_transition_cycle',engine_path.read_bytes(),engine_path,q.ENGINE_SHA)
    need(engine_mod.HIOC_HOME==p.HOME,'ENGINE_HOME_DRIFT')
    need(not subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10).strip(),'LISTENER_ACTIVE')
    migration=json.loads(t.read(evidence,'continuation-receipt.json'))['migration'];backup=store.backup_dir/migration['backup_name']
    # Retain and independently re-read the stopped idle session before opening
    # a different named transaction. No proof is inferred from its ten changes.
    old=p.read_capture(t,evidence,PRIOR_PREFIX+'receipt');old_receipt=json.loads(old)
    need(sha(old)==PRIOR_STOP_SHA and canonical(old_receipt)==old,'PRIOR_IDLE_RECEIPT_DRIFT')
    verify_idle_stop(old_receipt,r.FINAL_STORE,check.ENGINE,check.OBSERVATIONS,[x['event_id'] for x in events])
    a,b=(r.capture(p,t,ev,evidence,PRIOR_PREFIX+label,old_receipt[label]) for label in ('before','after'))
    old_diff=p.compare(ev,a,b,backup)
    for row in old_diff:row.update(allowed=False,session_candidate=False)
    need(canonical(old_diff)==canonical(old_receipt['differences']),'PRIOR_IDLE_CAPTURE_DRIFT')
    need(not any(x.name.startswith((PRIOR_PREFIX+'step-',PRIOR_PREFIX+'result-')) for x in p.EVIDENCE.iterdir()),'UNEXPECTED_PRIOR_TRANSITION_GATES')
    public(dict(result='PRIOR_IDLE_STOP_VERIFIED',completed_steps=0,source_rounds=0,unadjudicated_count=10,prior_receipt_sha256=PRIOR_STOP_SHA))
    second=p.read_capture(t,evidence,SECOND_PREFIX+'receipt');receipt=json.loads(second)
    need(sha(second)==SECOND_STOP_SHA and canonical(receipt)==second and receipt['prior_idle_stop_sha256']==PRIOR_STOP_SHA,'SECOND_STOP_RECEIPT_DRIFT')
    verify_baseline_stop(receipt,r.FINAL_STORE,[x['event_id'] for x in events])
    a,b=(r.capture(p,t,ev,evidence,SECOND_PREFIX+label,receipt[label]) for label in ('before','after'))
    second_diff=p.compare(ev,a,b,backup)
    keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
    owned|={('historical_journals',str(store.backup_dir))}
    owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
    for row in second_diff:row.update(allowed=False,session_candidate=keys[row['object_sha256']] in owned)
    need(canonical(second_diff)==canonical(receipt['differences']),'SECOND_STOP_CAPTURE_DRIFT')
    gates={x.name for x in p.EVIDENCE.iterdir() if x.name.startswith((SECOND_PREFIX+'step-',SECOND_PREFIX+'result-'))}
    need(gates=={SECOND_PREFIX+'step-3.json'},'SECOND_STOP_GATE_SCOPE')
    gate=dict(asset_id=ids[0],store_epoch=prior['store_epoch'],expected_store_revision=3,expected_revision=1,fields=TRANSITIONS[0][1])
    need(t.read(evidence,SECOND_PREFIX+'step-3.json')==canonical(gate),'SECOND_STOP_GATE_DRIFT')
    second_sha=sha(second)
    public(dict(result='SECOND_BASELINE_STOP_VERIFIED',completed_steps=0,source_rounds=1,unadjudicated_count=19,prior_receipt_sha256=second_sha))
    partial_raw=p.read_capture(t,evidence,PARTIAL_PREFIX+'receipt');partial=json.loads(partial_raw)
    need(sha(partial_raw)==PARTIAL_RECEIPT and canonical(partial)==partial_raw,'PARTIAL_RECEIPT_DRIFT')
    verify_partial_stop(partial,[x['event_id'] for x in events])
    a,b=(r.capture(p,t,ev,evidence,PARTIAL_PREFIX+label,partial[label]) for label in ('before','after'))
    partial_backups=r.new_backups(p,store,a,b)
    diffs=p.compare(ev,a,b,backup);keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
    owned|={('historical_journals',str(f)) for f in partial_backups|{store.backup_dir}}
    owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
    for row in diffs:row.update(allowed=False,session_candidate=keys[row['object_sha256']] in owned)
    need(canonical(diffs)==canonical(partial['differences']),'PARTIAL_CAPTURE_DRIFT')
    gates={x.name for x in p.EVIDENCE.iterdir() if x.name.startswith((PARTIAL_PREFIX+'step-',PARTIAL_PREFIX+'result-'))}
    need(gates=={PARTIAL_PREFIX+f'step-{n}.json' for n in range(3,10)}|{PARTIAL_PREFIX+f'result-{n}.json' for n in range(1,7)},'PARTIAL_GATE_SCOPE')
    verified=verify_partial_chain(store,t,evidence,prior,partial_backups,partial,cohort,digest(trust['issuer']),digest(actor))
    from hioc.availability_local_source import validate_batch
    validate_batch(rows)
    state=validate_state(strict_json(store.read_bytes(engine.path),limit=16777216,depth=24))
    case_key=digest(['pe7_expected_availability',ids[0]])
    need(set(state['cases'])=={case_key} and set(state['evaluations'])==set(ids) and state['legacy_active'] is None,'PARTIAL_CASE_SCOPE')
    case=state['cases'][case_key]
    need(case['incident_id']==q.INCIDENT and case['episode']==1 and case['lifecycle']=='resolved'
        and case['resolved_at']==rounds[-1]['evaluated_at'] and case['suppression_reason']=='OPERATOR_DISABLED'
        and set(state['outbox'])=={x['event_id'] for x in events}
        and all(x['state']=='CANCELLED' and x['grant'] is None for x in state['outbox'].values())
        and [state['evaluations'][k]['policy_revision'] for k in ids]==[2,6]
        and all(state['evaluations'][k]['evaluation']['availability_state']=='NOT_MONITORED' for k in ids)
        and [prior['assets'][k]['revision'] for k in ids]==[2,7]
        and all(x['evidence_kind']=='POSITIVE' for x in rows),'PARTIAL_PENDING_EVALUATION_DRIFT')
    public(dict(result='SEVEN_COMMITS_VERIFIED_SIX_EVALUATIONS_RETAINED',store_revision=10,
        test_events_cancelled=True,prior_receipt_sha256=PARTIAL_RECEIPT))
    reader=AvailabilityReader(service,engine,q.now)
    def evaluate(rows,expected,events_cancelled):
        before_engine=sha(store.read_bytes(engine.path));before_store=sha(store.read_bytes(store.store_path));before_obs=sha(store.read_bytes(obs))
        def unchanged():
            return (sha(store.read_bytes(engine.path))==before_engine and sha(store.read_bytes(store.store_path))==before_store
                    and sha(store.read_bytes(obs))==before_obs)
        def invoke():
            if expected=='AVAILABLE':
                need(all(timestamp(q.now())<timestamp(x['valid_until']) for x in rows),'FRESH_EVIDENCE_EXPIRED_DURING_LOCK_WAIT')
            return engine_mod.run_availability_cycle(service,engine,profiles,rows,q.now(),operator_enabled=lambda:False,transport=None,publisher=None)
        value=retry_lock(invoke,unchanged)
        need(value['outcomes']=={},'DISPATCH_UNEXPECTED')
        def read_engine():
            with engine.transaction():return engine.read()
        state=retry_lock(read_engine,lambda:sha(store.read_bytes(store.store_path))==before_store)
        case=state['cases'][digest(['pe7_expected_availability',ids[0]])]
        need(case['incident_id']==q.INCIDENT and case['episode']==1 and case['lifecycle']=='resolved'
             and set(state['outbox'])=={x['event_id'] for x in events}
             and all(x['grant'] is None and x['state']==('CANCELLED' if events_cancelled else 'PENDING_AUTHORIZATION') for x in state['outbox'].values()),
             'CASE_OR_TEST_EVENT_DRIFT')
        read_end=time.monotonic()+120
        while True:
            statuses=[reader.read(k) for k in ids]
            if all(x['result']=='READ' for x in statuses):break
            need(time.monotonic()<read_end and sha(store.read_bytes(store.store_path))==before_store,'STATUS_READ_CONTENTION_REVIEW_REQUIRED')
            time.sleep(1)
        need([x['evaluation']['availability_state'] for x in statuses]==[expected,'NOT_MONITORED']
             and all(x['policy_binding']=='CURRENT' and x['applied_policy_revision']==x['current_policy_revision'] for x in statuses),'APPLIED_POLICY_STATE_DRIFT')
        return dict(states=[x['evaluation']['availability_state'] for x in statuses],
            reasons=[x['evaluation']['reason_code'] for x in statuses],
            revisions=[x['applied_policy_revision'] for x in statuses],status_sha256=[digest(x) for x in statuses],
            engine_sha256=sha(store.read_bytes(engine.path)),test_events_cancelled=events_cancelled)
    STAGE='CAPTURE_AND_FINITE_TRANSITIONS'
    with d.common_mutex(controller.fs):
        need(sha(store.read_bytes(store.store_path))==PARTIAL_STORE,'PRIOR_STORE_CHANGED')
        before,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'before',p.canonical(raw))
        t.write(evidence,PREFIX+'backend.json',canonical(cfg))
        t.write(evidence,PREFIX+'intent.json',canonical(dict(authorization=AUTH,maximum_updates=3,maximum_source_rounds=2,
            maximum_source_requests=12,maximum_step_seconds=STEP_SECONDS,maximum_seconds=BACKEND_SECONDS,prior_recovery_sha256=check.RECOVERY,prior_idle_stop_sha256=PRIOR_STOP_SHA,second_idle_stop_sha256=second_sha,
            prior_partial_receipt_sha256=PARTIAL_RECEIPT,before_sha256=before.digest,transition_fields=[dict(asset_ref=digest(cohort[role]),fields=f,test=label) for role,f,label,_ in TRANSITIONS[7:]],
            notifications_enabled=False,publication_enabled=False)))
        initial=set(store.backup_dir.glob('assets-*.json'));proc=child=stream=None;completed=list(verified[:6]);failure=None;source_rounds=0;event_retired=True
        try:
            proc=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s',str(BACKEND_SECONDS)+'s',sys.executable,
                '-I','-B','-c',ADAPTER_GUARD,str(adapter_path),adapter_sha,str(p.HOME),str(p.EVIDENCE/(PREFIX+'backend.json')),str(p.EVIDENCE)],
                start_new_session=True,stdin=subprocess.DEVNULL)
            deadline=time.monotonic()+15
            while time.monotonic()<deadline and proc.poll() is None:
                if ports(proc):break
                time.sleep(.25)
            need(ports(proc) and proc.poll() is None,'LISTENER_NOT_READY')
            public(dict(result='FINITE_POLICY_TRANSITION_LISTENER_READY',maximum_updates=3,maximum_source_rounds=2,maximum_step_seconds=STEP_SECONDS,notifications_enabled=False))
            need(wait_tty(HA_READY_SECONDS,'Keep PI5 active. Hard-refresh Dashboard and reload confirmed Wyze Regleta 192.168.100.115 policy (Expected OFF). Do not save yet. Press Enter HERE when ready.',proc)=='DONE','HA_SESSION_NOT_READY')
            # Complete the already-durable seventh commit without issuing a
            # second save or modifying the policy store.
            detail=evaluate(rows,'NOT_MONITORED',True)
            entry=dict(step=7,test=TRANSITIONS[6][2],fresh_source_at_commit=timestamp(prior['assets'][ids[1]]['updated_at'])<timestamp(rows[0]['valid_until']),
                fresh_source_at_evaluation=timestamp(q.now())<timestamp(rows[0]['valid_until']),**verified[6],**detail)
            t.write(evidence,PREFIX+'result-7.json',canonical(entry));completed.append(entry);public(entry)
            command=['/usr/bin/timeout','--signal=TERM','--kill-after=5s',str(BACKEND_SECONDS)+'s','/usr/bin/sudo','-n','/usr/bin/setpriv',
                '--reuid=1000','--regid=1000','--init-groups','--bounding-set=-all,+net_raw','--inh-caps=-all,+net_raw','--ambient-caps=-all,+net_raw',
                '--no-new-privs',sys.executable,'-I','-B','-u','-c',q.SOURCE_WRAPPER,str(source_path),source_sha,str(p.PRIVATE/'source.bounded.json')]
            child=subprocess.Popen(command,start_new_session=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            stream=q.SourceOutput(child)
            need(stream.result(35)==dict(result='READY_BOUNDED_SOURCE_SESSION',maximum_rounds=6,maximum_requests=36,recurring=False),'SOURCE_NOT_READY')
            def collect(number):
                nonlocal source_rounds
                need(source_rounds==number-1 and number<=2,'SOURCE_ROUND_LIMIT')
                source_rounds+=1;stream.next();value=stream.result(115)
                if value.get('result')!='OBSERVATIONS_RECEIVED':
                    # Existing child's sanitized diagnostics, no observation payload.
                    if value.get('result')=='RECOVERY_EVIDENCE_NOT_READY':
                        public(dict(result='TRANSITION_SOURCE_NOT_READY',evidence=value.get('evidence')))
                    elif value.get('result')=='SOURCE_FAILURE':public(q.source_failure(value))
                    raise Stop('TRANSITION_SOURCE_NOT_READY')
                data=strict_json(store.read_bytes(obs),limit=262144,depth=6)
                return q.round_receipt(value,number,data['observations'],ids,'POSITIVE')
            current=prior
            for n,(role,f,label,instruction) in enumerate(TRANSITIONS[7:],8):
                STAGE='TRANSITION_'+str(n)
                if n==8:
                    wait=max(0,(timestamp(rows[0]['valid_until'])-timestamp(q.now())).total_seconds()+1)
                    if wait:print('Waiting for the previous sample to expire before stale-evidence test.',flush=True);time.sleep(wait)
                key=cohort[role];gate=dict(asset_id=key,store_epoch=current['store_epoch'],expected_store_revision=current['store_revision'],
                    expected_revision=current['assets'][key]['revision'],fields=f)
                t.write(evidence,PREFIX+'step-'+str(current['store_revision'])+'.json',canonical(gate))
                old_backups=set(store.backup_dir.glob('assets-*.json'))
                prior_sha=sha(store.read_bytes(store.store_path))
                print(f'Step {n}/10: {instruction} Click Save policy once (reload confirmed policy first if switching devices). You have 30 minutes.',flush=True)
                seconds=STEP_SECONDS
                end=time.monotonic()+seconds;next_store=None
                while time.monotonic()<end and proc.poll() is None:
                    try:
                        with AssetLock(store.lock_path,shared=True,read_only=True):
                            candidate=store.load_store()
                            if candidate['store_revision']!=current['store_revision']:
                                need(store.durability_pair_confirmed(candidate),'TRANSITION_DURABILITY_DRIFT')
                                next_store=candidate;break
                    except AssetLockTimeout:
                        # A busy reader is not an ambiguous mutation. Wait for
                        # the exact durable commit; never resubmit the save.
                        pass
                    time.sleep(1)
                need(next_store is not None,'OPERATOR_STEP_TIMEOUT_NO_RETRY')
                receipt=verified_transition(store,current,next_store,gate,set(store.backup_dir.glob('assets-*.json'))-old_backups,digest(trust['issuer']),digest(actor),prior_sha)
                current=next_store
                fresh_at_commit=timestamp(current['assets'][key]['updated_at'])<timestamp(rows[0]['valid_until'])
                # Human wait never consumes source freshness. Qualify a new
                # positive sample AFTER the verified commit, BEFORE evaluation.
                if n==10:
                    print('Policy saved. Collecting a fresh positive assessment before applying the policy; no action needed.',flush=True)
                    rows=collect(1)
                    need(all(timestamp(x['observed_at'])>=timestamp(current['assets'][key]['updated_at']) for x in rows),'POST_SAVE_OBSERVATION_ORDER')
                fresh=timestamp(q.now())<timestamp(rows[0]['valid_until'])
                expected='STALE' if n==8 else 'AVAILABLE' if n==10 else 'NOT_MONITORED'
                if n==10:need(fresh,'POSITIVE_STEP_EXPIRED')
                event_retired=True
                try:detail=evaluate(rows,expected,True)
                except Stop as e:
                    if n!=10 or str(e)!='FRESH_EVIDENCE_EXPIRED_DURING_LOCK_WAIT':raise
                    # Only an unexecuted evaluator attempt with exact unchanged
                    # state can reach this branch; one bounded fresh replacement.
                    rows=collect(2);detail=evaluate(rows,expected,True);fresh=True
                entry=dict(step=n,test=label,fresh_source_at_commit=fresh_at_commit,fresh_source_at_evaluation=fresh,**receipt,**detail)
                t.write(evidence,PREFIX+f'result-{n}.json',canonical(entry));completed.append(entry);public(entry)
            stream.stop();need(child.wait(timeout=10)==0,'SOURCE_EXIT')
            public(dict(result='TEN_TRANSITIONS_APPLIED_TEST_EVENTS_CANCELLED',store_revision=current['store_revision']))
            need(wait_tty(FINISH_SECONDS,'All transitions verified. Press Enter on PI5 to restore HA, then press Enter HERE after HA is restored.',proc)=='DONE','HA_RESTORATION_NOT_ACKNOWLEDGED')
        except (Exception,KeyboardInterrupt) as e:failure=code(e)
        finally:
            if stream:stream.stop()
            if child is not None:close_child(child)
            if proc is not None:close_child(proc)
        STAGE='POST_SESSION_RETAINED_EVIDENCE'
        need(controller.observe()==record['before']['scheduler'],'SCHEDULER_DRIFT')
        after,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'after',p.canonical(raw))
        final=store.load_store();new_backups=set(store.backup_dir.glob('assets-*.json'))-initial
        diff=p.compare(ev,before,after,backup);keys={sha(canonical(k)):k for k in set(before._objects)|set(after._objects)}
        owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
        owned|={('historical_journals',str(f)) for f in new_backups|{store.backup_dir}}
        owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
        for row in diff:row['allowed']=False;row['session_candidate']=keys[row['object_sha256']] in owned
        final_state=validate_state(strict_json(store.read_bytes(engine.path),limit=16777216,depth=24))
        outbox=[dict(event_id=k,state=x['state'],grant_present=x['grant'] is not None) for k,x in sorted(final_state['outbox'].items())]
        result=dict(result='BOUNDED_TRANSITIONS_VERIFIED' if len(completed)==10 and failure is None else 'STOP_TRANSITIONS_REVIEW_REQUIRED',
            prior_idle_stop_sha256=PRIOR_STOP_SHA,second_idle_stop_sha256=second_sha,prior_partial_receipt_sha256=PARTIAL_RECEIPT,completed_steps=len(completed),steps=completed,error=failure,source_rounds=source_rounds,retained_source_rounds=2,store_revision=final['store_revision'],
            store_sha256=sha(store.read_bytes(store.store_path)),engine_sha256=sha(store.read_bytes(engine.path)),observation_sha256=sha(store.read_bytes(obs)),
            test_outbox=outbox,test_outbox_retired=bool(outbox) and all(x['state']=='CANCELLED' and not x['grant_present'] for x in outbox),
            before=dict(sha256=before.digest,started_at=before.started_at,ended_at=before.ended_at),
            after=dict(sha256=after.digest,started_at=after.started_at,ended_at=after.ended_at),
            differences=diff,listener_active=False,notifications_dispatched=False,recurring_activation=False,automatic_retry=False,
            historical_p_gap_preserved=True,protection_disposition='INDEPENDENT_REVIEW_REQUIRED')
        raw=canonical(result);p.write_capture(t,evidence,PREFIX+'receipt',raw)
        return {k:v for k,v in result.items() if k!='differences'}|dict(receipt_sha256=sha(raw),difference_count=len(diff),session_candidate_count=sum(x['session_candidate'] for x in diff))

def ha_module():
    path=HA_TOOLKIT/'tools/pe73_completion.py'
    need(not any(x.is_symlink() for x in (path,*path.parents)),'TOOLKIT_PATH_UNSAFE')
    raw=path.read_bytes()
    c=load_module('pe74_ha_toolkit',raw,path,HA_RUNNER)
    c.toolkit(HA_MANIFEST);return c

def ha_settings(packet):
    value=copy.deepcopy(packet['ha'])
    need(set(value)=={'hioc_operator'} and set(value['hioc_operator'])=={'operator','notifications','observations'} and
         value['hioc_operator']['notifications']==value['hioc_operator']['observations']=={'enabled':False},'HA_OPERATOR_PACKET_SHAPE')
    operator=value['hioc_operator']['operator']
    need(operator['enabled'] is False and len(operator['operator_allowlist'])==1,'HA_DISABLED_OPERATOR_SCOPE')
    operator['enabled']=True
    return canonical(value['hioc_operator'])

def activated_config(before,private_name):
    need(sha(before)==HA_BEFORE and re.fullmatch(r'hioc_pe73_[0-9a-f]{16}',private_name),'HA_BASELINE_OR_PRIVATE_SCOPE')
    need(not re.search(rb'\bhioc_operator\b',before),'HA_EXISTING_OPERATOR_MENTION')
    return before+(b'' if before.endswith(b'\n') else b'\n')+(
        '\n# HIOC finite policy transitions v4\nhioc_operator: !include '+private_name+'/'+HA_INCLUDE+'\n').encode()

def replace_config(parent,expected,raw,temp):
    before,orig=read_at(parent,'configuration.yaml',(0,0),0o644)
    need(before==expected,'HA_CONFIGURATION_CHANGED_NO_OVERWRITE')
    new_at(parent,temp,raw,0o644)
    need(read_at(parent,'configuration.yaml',(0,0),0o644)==(before,orig),'HA_CONFIGURATION_RACE')
    os.replace(temp,'configuration.yaml',src_dir_fd=parent,dst_dir_fd=parent);os.fsync(parent)
    need(read_at(parent,'configuration.yaml',(0,0),0o644)[0]==raw,'HA_CONFIGURATION_READBACK')

def ha_cli(command):
    path=shutil.which('ha')
    need(path and Path(path).is_absolute() and command in ('check','restart'),'HA_CLI_UNAVAILABLE')
    r=subprocess.run([path,'core',command],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    public(dict(result='HA_CORE_COMMAND_RESULT',command=command,returncode=r.returncode,
                output_within_limit=len(r.stdout)+len(r.stderr)<=MAX))
    need(r.returncode==0 and len(r.stdout)+len(r.stderr)<=MAX,'HA_CORE_'+command.upper()+'_FAILED')

def tuya_projection(registry,states,component_loaded):
    """Local HA recovery check only. Retain hashed entity IDs and availability
    classes; discard all other states, attributes, names and registry fields."""
    need(type(registry) is dict and type(registry.get('entities')) is list and len(registry['entities'])<=10000
         and type(states) is list and len(states)<=10000,'HA_HEALTH_RESPONSE_SHAPE')
    ids=set()
    for row in registry['entities']:
        if type(row) is not dict or row.get('pl')!='tuya':continue
        key=row.get('ei')
        need(type(key) is str and re.fullmatch(r'[a-z0-9_]+\.[a-z0-9_]+',key) and key not in ids,'TUYA_ENTITY_IDENTITY')
        ids.add(key)
    found={}
    for row in states:
        if type(row) is not dict:continue
        key=row.get('entity_id')
        if type(key) is not str or key not in ids:continue
        value=row.get('state')
        need(type(value) is str and key not in found,'TUYA_STATE_IDENTITY')
        found[key]=value not in ('unavailable','unknown')
    ref=lambda k:sha(k.encode())
    return {'component_loaded':component_loaded,'registered':sorted(ref(k) for k in ids),
            'present':sorted(ref(k) for k in found),'available':sorted(ref(k) for k,v in found.items() if v)}

def health_summary(projection,baseline=None):
    need(type(projection) is dict and set(projection)=={'component_loaded','registered','present','available'},'HEALTH_PROJECTION_SHAPE')
    for key in ('registered','present','available'):
        rows=projection[key];need(type(rows) is list and len(rows)<=10000 and rows==sorted(set(rows)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in rows),'HEALTH_PROJECTION_IDENTITY')
    reg,present,available=(set(projection[k]) for k in ('registered','present','available'))
    need(available<=present<=reg,'HEALTH_PROJECTION_ORDER')
    result={'tuya_component_loaded':projection['component_loaded'] is True,'tuya_registered':len(reg),'tuya_present':len(present),
            'tuya_available':len(available),'tuya_unavailable_or_unknown':len(present-available),'tuya_missing':len(reg-present),
            'projection_sha256':sha(canonical(projection))}
    if baseline is not None:
        health_summary(baseline)
        missing_reg=set(baseline['registered'])-reg
        missing_present=set(baseline['present'])-present
        missing_available=set(baseline['available'])-available
        result.update(baseline_registered_missing=len(missing_reg),baseline_present_missing=len(missing_present),
            baseline_available_not_recovered=len(missing_available),
            recovered=projection['component_loaded'] is True and bool(available) and not (missing_reg or missing_present or missing_available))
    return result

def operator_snapshot(b,fs,expected,baseline=None):
    # Use the accepted authenticated transport. Two additional *fixed read*
    # commands only, local transient projection, no HA observation ingress.
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        proxy.deadline=time.monotonic()+35
        services=api.call({'type':'get_services'});config=api.call({'type':'get_config'})
        need(type(config) is dict and type(config.get('components')) is list and type(services) is dict,'HA_SERVICE_RESPONSE_SHAPE')
        components=config['components'];names=services.get('hioc_operator',{})
        need(type(names) is dict,'HA_OPERATOR_SERVICE_SHAPE')
        operator_ok=('hioc_operator' in components and set(names)==SERVICES) if expected else ('hioc_operator' not in components and 'hioc_operator' not in services)
        raw_state=config.get('state');state=raw_state.upper() if type(raw_state) is str else None
        boot_ok=state is None or state=='RUNNING'
        report={'operator_confirmed':operator_ok,'operator_component': 'hioc_operator' in components,
                'operator_service_count':len(names),'core_state':state if state in ('RUNNING','STARTING','STOPPING','NOT_RUNNING','FINAL_WRITE') else 'NOT_REPORTED_OR_OTHER',
                'core_ready':boot_ok,'tuya_health':None,'error':None}
        if not boot_ok or not operator_ok:return report,None
        try:
            registry=api._request('config/entity_registry/list_for_display',{})
            states=api._request('get_states',{})
            projection=tuya_projection(registry,states,'tuya' in components)
            report['tuya_health']=health_summary(projection,baseline)
            return report,projection
        except Exception as e:
            report['error']=code(e);return report,None

def ha_baseline(b,fs):
    report,projection=operator_snapshot(b,fs,False)
    need(report['operator_confirmed'] and report['core_ready'],'HA_OPERATOR_NOT_DISABLED')
    need(projection is not None,'TUYA_BASELINE_READ_FAILED_'+str(report['error'] or 'UNKNOWN'))
    need(projection['component_loaded'] is True and bool(projection['available']),'TUYA_BASELINE_NOT_OPERATIONAL')
    return report,projection

def wait_ha(c,q,b,expected,baseline):
    end=time.monotonic()+STARTUP_SECONDS;attempts=0;errors={};last=None;last_print=None
    while time.monotonic()<end and attempts<STARTUP_ATTEMPTS:
        attempts+=1
        try:
            _,_,_,fs=c.private(q,b,'pi5')
            report,_=operator_snapshot(b,fs,expected,baseline)
            last=report
            if report['operator_confirmed'] and report['core_ready'] and report['tuya_health'] is not None and report['tuya_health']['recovered']:
                return dict(ready=True,attempts=attempts,error_counts=errors,last=report)
            label=report['error'] or ('HA_OPERATOR_SERVICE_STATE_PENDING' if not report['operator_confirmed'] else
                'HA_CORE_STARTUP_PENDING' if not report['core_ready'] else 'TUYA_BASELINE_RECOVERY_PENDING')
        except Exception as e:
            label=code(e);last=None
        errors[label]=errors.get(label,0)+1
        if label!=last_print:
            public(dict(result='HA_STARTUP_WAIT',expected_operator_enabled=expected,attempt=attempts,stage=label,observation=last))
            last_print=label
        if time.monotonic()<end and attempts<STARTUP_ATTEMPTS:time.sleep(min(10,max(0,end-time.monotonic())))
    return dict(ready=False,attempts=attempts,error_counts=errors,last=last)

def check_fix_receipt(fix,prior):
    need(fix.get('result')=='NATIVE_YAML_DEFECT_REPRODUCED_FIX_DELIVERED_DISABLED'
         and fix.get('old_sha256')==fix.get('backup_sha256')==HA_OLD_SOURCE
         and fix.get('new_sha256')==HA_FIXED_SOURCE and fix.get('configuration_sha256')==HA_BEFORE
         and fix.get('native_proof_sha256')==HA_FIX_PROOF and fix.get('restart_attempted') is False
         and fix.get('live_services_registered') is False and fix.get('recurring_activation') is False,'FIX_RECEIPT_SCOPE')
    need(prior.get('result')=='HA_SESSION_RESTORED_DISABLED' and prior.get('configuration_restored') is True
         and prior.get('activation_confirmed') is False and prior.get('configuration_sha256')==HA_BEFORE
         and prior.get('recurring_activation') is False,'PRIOR_HA_RECEIPT_SCOPE')

def ha_fix_binding():
    prior=tx_dir(path=HA_PRIOR_TX)
    try:old_receipt=read_at(prior,'receipt.json',(0,0),0o600)[0]
    finally:os.close(prior)
    fixed=tx_dir(path=HA_FIX_TX)
    try:
        fix_receipt=read_at(fixed,'receipt.json',(0,0),0o600)[0]
        need(sha(old_receipt)==HA_PRIOR_RECEIPT and sha(fix_receipt)==HA_FIX_RECEIPT,'NATIVE_FIX_OR_PRIOR_RECEIPT_DRIFT')
        check_fix_receipt(json.loads(fix_receipt),json.loads(old_receipt))
        need(sha(read_at(fixed,'operator.before',(0,0),0o600)[0])==HA_OLD_SOURCE,'FIX_BACKUP_DRIFT')
        intent=json.loads(read_at(fixed,'intent.json',(0,0),0o600)[0])
        need(intent['old_sha256']==HA_OLD_SOURCE and intent['new_sha256']==HA_FIXED_SOURCE and
             intent['configuration_sha256']==HA_BEFORE and intent['prior_receipt_sha256']==HA_PRIOR_RECEIPT and
             sha(canonical(intent['native_proof']))==HA_FIX_PROOF,'FIX_INTENT_DRIFT')
    finally:os.close(fixed)

def check_editor_receipts(v2,editor):
    need(v2.get('result')=='HA_SESSION_RESTORED_DISABLED' and v2.get('activation_confirmed') is True
         and v2.get('configuration_restored') is True and v2.get('configuration_sha256')==HA_BEFORE
         and v2.get('operator_disabled_confirmed') is True and v2.get('restoration_error') is None
         and v2.get('recurring_activation') is False and v2.get('observation_enabled') is False
         and v2.get('notifications_enabled') is False and v2.get('fix_receipt_sha256')==HA_FIX_RECEIPT
         and v2.get('restoration_observation',{}).get('ready') is True,'V2_HA_RECEIPT_SCOPE')
    need(editor.get('result')=='ASSET_EDITOR_FIX_DELIVERED_DISABLED'
         and editor.get('old_sha256')==editor.get('backup_sha256')==HA_EDITOR_OLD
         and editor.get('new_sha256')==HA_EDITOR_NEW and editor.get('configuration_sha256')==HA_BEFORE
         and editor.get('session_receipt_sha256')==HA_V2_RECEIPT and editor.get('route_verified') is True
         and editor.get('restart_attempted') is False and editor.get('recurring_activation') is False
         and editor.get('production_mutated') is True,'EDITOR_RECEIPT_SCOPE')

def editor_binding():
    prior=tx_dir(path=HA_V2_TX)
    try:
        raw=read_at(prior,'receipt.json',(0,0),0o600)[0]
        need(sha(raw)==HA_V2_RECEIPT,'V2_HA_RECEIPT_DRIFT')
        need(sha(read_at(prior,'configuration.before',(0,0),0o600)[0])==HA_BEFORE,'V2_HA_BACKUP_DRIFT')
    finally:os.close(prior)
    tx=tx_dir(path=HA_EDITOR_TX)
    try:
        fixed=read_at(tx,'receipt.json',(0,0),0o600)[0]
        need(sha(fixed)==HA_EDITOR_RECEIPT,'EDITOR_RECEIPT_DRIFT')
        check_editor_receipts(json.loads(raw),json.loads(fixed))
        need(sha(read_at(tx,'editor.before',(0,0),0o600)[0])==HA_EDITOR_OLD,'EDITOR_BACKUP_DRIFT')
        intent=json.loads(read_at(tx,'intent.json',(0,0),0o600)[0])
        need(intent['session_receipt_sha256']==HA_V2_RECEIPT and intent['old_sha256']==HA_EDITOR_OLD
             and intent['new_sha256']==HA_EDITOR_NEW and intent['source_blob']==HA_EDITOR_BLOB
             and intent['configuration_sha256']==HA_BEFORE,'EDITOR_INTENT_DRIFT')
    finally:os.close(tx)

def verify_ha_payloads(b,fs):
    for name,path in b.d.FILES.items():
        expected=HA_FIXED_SOURCE if name==HA_OPERATOR_FILE else HA_EDITOR_NEW if name==HA_EDITOR_FILE else b.d.MANIFEST[name][0]
        need(sha(fs.read(path,0o644))==expected,'HA_PAYLOAD_DRIFT')

def tx_dir(create=False,path=None):
    if path is None:path=HA_TX
    need(path in (HA_TX,HA_PRIOR_TX,HA_FIX_TX,HA_V2_TX,HA_EDITOR_TX,HA_V3_TX,HA_TRANSITION_V1_TX,HA_TRANSITION_V2_TX) and (not create or path==HA_TX),'TX_DIRECTORY_SCOPE')
    d=os.open('/data',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(d);need(st.st_uid==0 and not st.st_mode&0o022,'DURABLE_DATA_SECURITY');no_acl(d)
        if create:os.mkdir(path.name,0o700,dir_fd=d);os.fsync(d)
        fd=os.open(path.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d)
        st=os.fstat(fd);need(st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o700,'HA_TX_SECURITY');no_acl(fd)
        return fd
    finally:os.close(d)

def restore_at(parent,tx):
    intent=json.loads(read_at(tx,'intent.json',(0,0),0o600)[0])
    need(intent['authorization']==AUTH and list(anchor(os.fstat(parent)))==intent['root_anchor'],'HA_RESTORE_ROOT_DRIFT')
    before=read_at(tx,'configuration.before',(0,0),0o600)[0]
    active=activated_config(before,intent['private_name'])
    need(sha(active)==intent['active_sha256'],'HA_RESTORE_INTENT_DRIFT')
    now=read_at(parent,'configuration.yaml',(0,0),0o644)[0]
    need(now in (before,active),'HA_EXTERNAL_CONFIGURATION_CHANGE_NO_OVERWRITE')
    if now==active:replace_config(parent,active,before,'.pe74-policy-restore-v4.tmp')
    return sha(before)

def pi5():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    STAGE='HA_OPERATOR_BASELINE'
    c=ha_module();q,b=c.environment('pi5');files,plan,ctx,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root in ('/config','/homeassistant'),'HA_ROOT_SCOPE')
    trust=b.TrustSide('ha',files,b.native_packet(files,files.parent+'/packet.json'),core_root=fs._root)
    with trust.context():pass
    packet=trust.read_packet();settings=ha_settings(packet)
    need(packet['backend']['bind_address']=='192.168.100.252' and packet['backend']['port']==18443 and
         packet['backend']['ha_address']=='192.168.100.251','HA_ENDPOINT_DRIFT')
    ha_fix_binding();editor_binding();verify_ha_payloads(b,fs)
    old=tx_dir(path=HA_V3_TX)
    try: prior=json.loads(read_at(old,'receipt.json',(0,0),0o600)[0])
    finally:os.close(old)
    need(sha(canonical(prior))=='5443fd3ee9b07c50f6f4f06d89aa2cc38027aec675c6616848fb5460f79203f5'
         and prior['result']=='HA_SESSION_RESTORED_DISABLED' and prior['configuration_restored'] is True
         and prior['operator_disabled_confirmed'] is True and prior['restoration_error'] is None,
         'V3_HA_RESTORATION_RECEIPT_DRIFT')
    old=tx_dir(path=HA_TRANSITION_V1_TX)
    try:
        old_raw=read_at(old,'receipt.json',(0,0),0o600)[0]
        prior_transition=json.loads(old_raw)
        need(canonical(prior_transition)==old_raw,'PRIOR_TRANSITION_HA_RECEIPT_FORMAT')
        recovery_raw=None
        if prior_transition['result']=='HA_RESTORATION_REVIEW_REQUIRED':
            recovery_raw=read_at(old,'recovery-receipt.json',(0,0),0o600)[0]
            recovery=json.loads(recovery_raw)
            need(canonical(recovery)==recovery_raw,'PRIOR_EXPLICIT_RECOVERY_RECEIPT_FORMAT')
        else:recovery=None
        verify_ha_idle_restoration(prior_transition,json.loads(read_at(old,'intent.json',(0,0),0o600)[0]),
            read_at(old,'configuration.before',(0,0),0o600)[0],recovery)
        recovery_sha=sha(recovery_raw) if recovery_raw is not None else None
    finally:os.close(old)
    public(dict(result='PRIOR_TRANSITION_HA_RESTORATION_VERIFIED',receipt_sha256=sha(old_raw),explicit_recovery_receipt_sha256=recovery_sha))
    second_tx=tx_dir(path=HA_TRANSITION_V2_TX)
    try:
        second_raw=read_at(second_tx,'receipt.json',(0,0),0o600)[0]
        second_ha=json.loads(second_raw)
        second_intent=json.loads(read_at(second_tx,'intent.json',(0,0),0o600)[0])
        second_before=read_at(second_tx,'configuration.before',(0,0),0o600)[0]
        need(canonical(second_ha)==second_raw and second_ha['result']=='HA_SESSION_RESTORED_DISABLED'
            and second_ha['activation_confirmed'] is True and second_ha['configuration_restored'] is True
            and second_ha['configuration_sha256']==HA_BEFORE and second_ha['operator_disabled_confirmed'] is True
            and second_ha['restoration_error'] is None and second_ha['restoration_observation']['ready'] is True
            and second_ha['restoration_observation']['last']['operator_service_count']==0
            and second_ha['restoration_observation']['last']['operator_confirmed'] is True
            and second_ha['restoration_observation']['last']['tuya_health']['recovered'] is True
            and second_ha['prior_idle_ha_receipt_sha256']==sha(old_raw)
            and second_ha['prior_explicit_recovery_sha256']==recovery_sha
            and sha(second_before)==HA_BEFORE and second_intent['before_sha256']==HA_BEFORE
            and second_intent['authorization']==AUTH and second_intent['operator_config_sha256']==HA_INCLUDE_SHA,
            'SECOND_HA_RESTORATION_UNCONFIRMED')
    finally:os.close(second_tx)
    public(dict(result='SECOND_HA_RESTORATION_VERIFIED',receipt_sha256=sha(second_raw)))
    need(plan['frontend_origin']=='http://192.168.100.251:8123' and plan['ha_address']=='192.168.100.251','EDITOR_ROUTE_ORIGIN_DRIFT')
    need(b.RouteProbe(plan['frontend_origin'],plan['ha_address'])('/local/hioc-asset-editor.js',HA_EDITOR_NEW)==dict(url='/local/hioc-asset-editor.js',sha256=HA_EDITOR_NEW,status=200,identity_encoding=True),'EDITOR_ROUTE_DRIFT')
    baseline_report,baseline=ha_baseline(b,fs)
    public(dict(result='HA_TUYA_BASELINE_READY',observation=baseline_report))
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        need(sha(canonical(api.call({'type':'lovelace/config','url_path':b.d.DASHBOARD})))==HA_DASHBOARD,'DASHBOARD_DRIFT')
    private_name=Path(files.parent).name
    need(not os.path.lexists(HA_TX),'HA_SESSION_ALREADY_EXISTS')
    need(sha(settings)==HA_INCLUDE_SHA and files.read(files.parent+'/'+HA_INCLUDE)==settings,'RETAINED_OPERATOR_INCLUDE_DRIFT')
    with fs._directory('') as parent:
        before,identity=read_at(parent,'configuration.yaml',(0,0),0o644)
        active=activated_config(before,private_name)
        # Confirm live authenticated TLS route using existing client cert only,
        # not a forged operator identity or service call.
        import socket
        with trust.context() as (tls,_,__):
            with socket.create_connection(('192.168.100.252',18443),timeout=8) as raw:
                with tls.wrap_socket(raw,server_hostname='192.168.100.252') as channel:
                    b.peer_identity(channel,packet,'ha')
        need(shutil.which('ha') is not None,'HA_CLI_UNAVAILABLE')
        print('Starting the approved finite operation: two Home Assistant Core restarts (activation and restoration).',flush=True)
        fs._live()
        # A real baseline immediately before the approved restart, no repeated provisioning.
        baseline_report,baseline=ha_baseline(b,fs)
        need(read_at(parent,'configuration.yaml',(0,0),0o644)==(before,identity),'HA_BASELINE_CHANGED')
        STAGE='HA_DURABLE_INTENT'
        tx=tx_dir(True);restart_attempted=False;active_confirmed=False;failure=None;restore_failure=None;restored=False;reason='NOT_STARTED';intent_saved=False
        activation=None;restoration=None;operator_disabled_confirmed=False
        try:
            new_at(tx,'configuration.before',before)
            new_at(tx,'intent.json',canonical(dict(authorization=AUTH,root=fs._root,root_anchor=list(anchor(os.fstat(parent))),
                private_name=private_name,active_sha256=sha(active),before_sha256=sha(before),operator_config_sha256=sha(settings),
                prior_idle_ha_receipt_sha256=sha(old_raw),prior_explicit_recovery_sha256=recovery_sha,second_ha_receipt_sha256=sha(second_raw),prior_receipt_sha256=HA_PRIOR_RECEIPT,fix_receipt_sha256=HA_FIX_RECEIPT,prior_v2_receipt_sha256=HA_V2_RECEIPT,editor_delivery_receipt_sha256=HA_EDITOR_RECEIPT,tuya_baseline=baseline)))
            intent_saved=True
            need(files.read(files.parent+'/'+HA_INCLUDE)==settings,'RETAINED_INCLUDE_CHANGED')
            STAGE='HA_CONFIG_CHECK_AND_RESTART'
            replace_config(parent,before,active,'.pe74-policy-activate-v4.tmp')
            ha_cli('check');restart_attempted=True;ha_cli('restart')
            activation=wait_ha(c,q,b,True,baseline)
            active_confirmed=bool(activation.get('last') and activation['last']['operator_confirmed'])
            need(activation['ready'],'HA_ACTIVATION_OR_TUYA_RECOVERY_NOT_CONFIRMED')
            public(dict(result='HA_OPERATOR_SERVICES_READY',maximum_ui_seconds=UI_SECONDS,observation_enabled=False,
                        notifications_enabled=False,configuration_sha256=sha(active),tuya_health=activation['last']['tuya_health']))
            reason=wait_tty(UI_SECONDS,'Follow PI3 instructions for each exact Save policy; after PI3 says all transitions verified, press Enter here to restore HA. Press Enter once to close early; wait for restoration to complete.')
        except (Exception,KeyboardInterrupt) as e:failure=code(e)
        finally:
            STAGE='HA_PLANNED_RESTORATION'
            try:
                if intent_saved:restore_at(parent,tx)
                else:need(read_at(parent,'configuration.yaml',(0,0),0o644)[0]==before,'HA_BASELINE_CHANGED')
                restored=True  # exact original config bytes restored independently
                if restart_attempted:
                    ha_cli('check');ha_cli('restart')
                    restoration=wait_ha(c,q,b,False,baseline)
                    operator_disabled_confirmed=bool(restoration.get('last') and restoration['last']['operator_confirmed'])
                    need(operator_disabled_confirmed,'HA_DISABLED_SERVICE_STATE_NOT_CONFIRMED')
                    need(restoration['ready'],'HA_TUYA_RECOVERY_NOT_CONFIRMED')
                else:
                    _,_,_,fresh=c.private(q,b,'pi5')
                    report,_=operator_snapshot(b,fresh,False,baseline)
                    operator_disabled_confirmed=report['operator_confirmed']
                    restoration=dict(ready=operator_disabled_confirmed and report['core_ready'] and bool(report['tuya_health'] and report['tuya_health']['recovered']),attempts=1,error_counts={},last=report)
                    need(restoration['ready'],'HA_DISABLED_BASELINE_NOT_CONFIRMED')
            except (Exception,KeyboardInterrupt) as e:restore_failure=code(e)
            result=('HA_SESSION_RESTORED_DISABLED' if restored and operator_disabled_confirmed and restoration and restoration['ready'] else
                    'HA_SESSION_RESTORED_DISABLED_TUYA_REVIEW_REQUIRED' if restored and operator_disabled_confirmed else 'HA_RESTORATION_REVIEW_REQUIRED')
            report=dict(result=result,prior_idle_ha_receipt_sha256=sha(old_raw),prior_explicit_recovery_sha256=recovery_sha,second_ha_receipt_sha256=sha(second_raw),activation_confirmed=active_confirmed,reason=reason,error=failure,restoration_error=restore_failure,
                operator_disabled_confirmed=operator_disabled_confirmed,tuya_baseline=health_summary(baseline),
                activation_observation=activation,restoration_observation=restoration,fix_receipt_sha256=HA_FIX_RECEIPT,prior_v2_receipt_sha256=HA_V2_RECEIPT,editor_delivery_receipt_sha256=HA_EDITOR_RECEIPT,
                configuration_restored=restored,configuration_sha256=HA_BEFORE if restored else None,
                recurring_activation=False,observation_enabled=False,notifications_enabled=False,automatic_retry=False)
            try:new_at(tx,'receipt.json',canonical(report))
            finally:os.close(tx)
        return report

def pi5_restore():
    """Explicit recovery only if interrupted; no retry of activation or overwrite of drift."""
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    tx=tx_dir()
    try:
        try:
            prior=json.loads(read_at(tx,'receipt.json',(0,0),0o600)[0])
        except FileNotFoundError:prior={}
        need(prior.get('operator_disabled_confirmed') is not True,'HA_ALREADY_DISABLED_NO_RESTART')
        try:read_at(tx,'recovery-receipt.json',(0,0),0o600)
        except FileNotFoundError:pass
        else:raise Stop('HA_ALREADY_RECOVERED_NO_RESTART')
        intent=json.loads(read_at(tx,'intent.json',(0,0),0o600)[0]);root=intent['root']
        need(root in ('/config','/homeassistant'),'HA_RESTORE_ROOT_SCOPE')
        parent=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            no_acl(parent);value=restore_at(parent,tx)
        finally:os.close(parent)
        c=ha_module();q,b=c.environment('pi5')
        _,_,_,fs=c.private(q,b,'pi5')
        current,_=operator_snapshot(b,fs,False,intent['tuya_baseline'])
        restarted=False
        if current['operator_confirmed']:
            observation=dict(ready=current['core_ready'] and bool(current['tuya_health'] and current['tuya_health']['recovered']),attempts=1,error_counts={},last=current)
        else:
            ha_cli('check');ha_cli('restart');restarted=True
            observation=wait_ha(c,q,b,False,intent['tuya_baseline'])
        report=dict(result='HA_EXPLICIT_RESTORATION_VERIFIED' if observation['ready'] else 'HA_EXPLICIT_RESTORATION_REVIEW_REQUIRED',
                    configuration_sha256=value,recurring_activation=False,restart_attempted=restarted,restoration_observation=observation)
        new_at(tx,'recovery-receipt.json',canonical(report));return report
    finally:os.close(tx)

def interrupted(_signum,_frame):raise KeyboardInterrupt

def main():
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGHUP,interrupted)
    try:
        need(len(sys.argv)==2 and sys.argv[1]=='pi3','ROLE_REQUIRED')
        public({'pi3':pi3,'pi5':pi5,'pi5-restore':pi5_restore}[sys.argv[1]]());return 0
    except (Exception,KeyboardInterrupt) as e:
        public(dict(result='STOP_OPERATOR_SESSION_REVIEW_REQUIRED',stage=STAGE,error=code(e),automatic_retry=False));return 1
if __name__=='__main__':sys.exit(main())
