#!/usr/bin/env python3
"""Recovery-only continuation of the retained four native outage rounds.

Two actual positive rounds via installed source/adapter and existing incident
engine function. No HA activation, policy edits, MQTT, notifications, legacy
engine invocation, scheduler or recurring activation. Retain test outbox.
"""
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
REVIEW_RELEASE='54189afe6ecee19110ffe3621f40b80ad474cc86'
REVIEW_SHA='f971cb09566c0f686ff05bac2510e0c8bd7770428d5aa770a2f6dcfd4686ce96'
ENGINE_SHA='6e9ec9d591ae2e48d19825c095aceb54542405329c842e271a367094475ffffe'
PREFIX='source-recovery-session-v1-'
V3_PREFIX='source-evaluation-session-v3-'
V3_RECEIPT='54bc6f6d5101dacbbcc837b37b1dad9bfa0c1e0216ca85ff6f2eaf109da75e1a'
LAST_ENGINE='766023c70b3494e7dd783fd28f7c28da6d6de54f96b9863f9adfc4b241dd68d6'
LAST_OBSERVATIONS='f4d4b768311c83c6acb1feeeaf160eecbb5aeb793eff0a281b8ee714d5eb08d1'
INCIDENT='0a4f26ee4586572c59bfbe01f58ae16cdc4c3b5eb10040e68640d20162bf5e3b'
OUTAGE_EVENT='cfc15d4e22278da103941c9b66e279e94c1b619738005451adadc3075d33cc89'

V2_PREFIX='source-evaluation-session-v2-'
V2_RECEIPT='de0b1b4a92552c4a3627803ce1d2e235be25eaeb8940d4014b69a5425d9451fc'
PRIOR_PREFIX='source-evaluation-session-v1-'
PRIOR_RECEIPT='5be09ab767eedb91773716dfdf72210196b2b0da5e00bcd261676d0950b3b888'
SOURCE_ERRORS=frozenset(('VALIDATION_FAILED','FORBIDDEN','TRUST_INVALID','AUTH_REQUIRED',
    'ASSERTION_EXPIRED','REPLAY_CONFLICT','REVISION_CONFLICT','IDENTITY_UNSAFE','RATE_LIMITED',
    'BUSY','STORE_UNAVAILABLE','COMMIT_UNKNOWN','UNSUPPORTED_SCHEMA','SUBMISSION_NOT_CONFIRMED',
    'BINDING_CHANGED','TimeoutError','SSLCertVerificationError','SSLError','ConnectionRefusedError',
    'ConnectionResetError','RemoteDisconnected','BrokenPipeError','OSError','ValueError','KeyError',
    'TypeError','AttributeError','RecursionError','AssertionError','PermissionError','NameError','OverflowError','RuntimeError','NotImplementedError','ImportError','ModuleNotFoundError','KeyboardInterrupt','OTHER'))
SOURCE_STAGES=frozenset(('CONFIGURATION','ASSESSMENT','SUBMISSION_VALIDATION','HTTP_CONSTRUCTOR','TLS_CONNECT',
    'SERVER_PIN','HTTP_REQUEST','HTTP_RESPONSE','HTTP_BODY','SUBMISSION_RECEIPT'))

SOURCE_BIN='pi4/bin/hioc-submit-targeted-network.py'
ENGINE_BIN='pi4/bin/hioc-incident-engine-v2.py'
AUTH='OWNER_APPROVED_PE74_BOUNDED_TWO_ASSET_FUNCTIONAL_SCOPE'
WINDOW=300
CADENCE=67
MAX_LINE=65536
STAGE='ENTRY'
PLAN=[
 ('BASELINE','POSITIVE','AVAILABLE',None,0),
 ('NEGATIVE_1','NEGATIVE','DEGRADED','detected',0),
 ('NEGATIVE_2','NEGATIVE','DEGRADED','detected',0),
 ('NEGATIVE_3','NEGATIVE','OFFLINE','active',1),
 ('RECOVERY_1','POSITIVE','RECOVERING','recovering',1),
 ('RECOVERY_2','POSITIVE','AVAILABLE','resolved',2)]
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(v):print(canonical(v).decode(),flush=True)
def code(e):return str(e) if isinstance(e,Stop) else type(e).__name__

def reviewer():
    path='tools/pe74_operator_evidence_review.py'
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',REVIEW_RELEASE+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==REVIEW_SHA,'REVIEW_SOURCE_DRIFT')
    m=types.ModuleType('pe74_reviewed_operator');m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def narrow_source(value):
    out=copy.deepcopy(value)
    need(out['enabled'] is True and out['local_observation_trust']['enabled'] is True
        and len(out['issuer_trusts'])==1 and out['observation_trusts']==[],'SOURCE_SCOPE')
    # Retain distinct identity for local trust checks but disable all HA grants.
    out['issuer_trusts'][0]['enabled']=False
    return out

def now():
    from hioc.availability_contract import time_text
    return time_text(datetime.now(timezone.utc))

# This wrapper is launched only AFTER sudo setpriv drops to uid/gid 1000.
# Validate exact net_raw-only capability and exact existing installed script.
SOURCE_WRAPPER=r'''
import hashlib,os,sys
assert os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000
with open('/proc/self/status') as f: status=dict(line.strip().split(':',1) for line in f if ':' in line)
for field in ('CapEff','CapPrm','CapAmb','CapBnd'):assert int(status[field].strip(),16)==1<<13
assert status['NoNewPrivs'].strip()=='1'
path,expected,config=sys.argv[1:]
with open(path,'rb') as f:raw=f.read(1048577)
assert len(raw)<=1048576 and hashlib.sha256(raw).hexdigest()==expected
sys.argv=[path,'--configuration',config,'--submit']
# Load the verified installed source without its generic exception suppressor.
# The exact run() function, input cadence, validation and transport stay intact.
import json,signal,http.client
ns={'__name__':'pe74_source_diagnostic','__file__':path}
exec(compile(raw,path,'exec'),ns)
from hioc.availability_contract import PolicyError
from hioc import availability_local_source as local
stage='CONFIGURATION'
http_status=None
backend_error=None
allowed_errors=__ERRORS__
original_assessment=ns['assessment']
original_send=ns['send_round']
original_pin=local.peer_public_key_sha256
original_connection=http.client.HTTPSConnection
original_init=original_connection.__init__
original_connect=original_connection.connect
original_request=original_connection.request
original_response=original_connection.getresponse

def assessed(*args,**kwargs):
    global stage
    stage='ASSESSMENT'
    return original_assessment(*args,**kwargs)

def submitted(*args,**kwargs):
    global stage,http_status,backend_error
    stage='SUBMISSION_VALIDATION'
    http_status=backend_error=None
    # A recovery-only session may never submit a further negative/unknown
    # round. Report the actual evidence and fail closed before any HTTP write.
    rows=args[7]
    kinds=[row['evidence_kind'] for row in rows]
    if kinds!=['POSITIVE','POSITIVE']:
        print(json.dumps(dict(result='RECOVERY_EVIDENCE_NOT_READY',evidence=kinds),sort_keys=True),flush=True)
        raise SystemExit(2)
    return original_send(*args,**kwargs)

def pinned(*args,**kwargs):
    global stage
    stage='SERVER_PIN'
    return original_pin(*args,**kwargs)

# Never replace the HTTPSConnection class symbol: some CPython versions
# use explicit super(HTTPSConnection, self) in __init__, which a replacement
# class breaks. Preserve type identity and wrap only the original methods.
def connection_init(self,*args,**kwargs):
    global stage
    stage='HTTP_CONSTRUCTOR'
    original_init(self,*args,**kwargs)

def connected(self,*args,**kwargs):
    global stage
    stage='TLS_CONNECT'
    return original_connect(self,*args,**kwargs)

def requested(self,*args,**kwargs):
    global stage
    stage='HTTP_REQUEST'
    return original_request(self,*args,**kwargs)

def responded(self,*args,**kwargs):
    global stage,http_status
    stage='HTTP_RESPONSE'
    response=original_response(self,*args,**kwargs)
    http_status=response.status if type(response.status) is int and 100<=response.status<=599 else None
    original_read=response.read
    def read(*args,**kwargs):
        global stage,backend_error
        stage='HTTP_BODY'
        result=original_read(*args,**kwargs)
        try:
            value=json.loads(result) if len(result)<=8192 else None
            code=value.get('error_code') if type(value) is dict else None
            backend_error=code if type(code) is str and code in allowed_errors else None
        except (ValueError,TypeError,UnicodeError,RecursionError):pass
        stage='SUBMISSION_RECEIPT'
        return result
    response.read=read
    return response

ns['assessment']=assessed
ns['send_round']=submitted
local.peer_public_key_sha256=pinned
original_connection.__init__=connection_init
original_connection.connect=connected
original_connection.request=requested
original_connection.getresponse=responded
signal.signal(signal.SIGALRM,ns['timed_out'])
try:
    import ssl
    dry=original_connection('127.0.0.1',18443,context=ssl.create_default_context(),timeout=5,
        source_address=('127.0.0.1',0))
    assert type(dry) is original_connection and http.client.HTTPSConnection is original_connection
    dry.close()
    stage='CONFIGURATION'
    config_value=ns['strict_json'](ns['Path'](ns['private_file'](config)).read_bytes(),limit=8192,depth=3)
    result=ns['run'](config_value)
except (Exception,KeyboardInterrupt) as error:
    cause=error.code if isinstance(error,PolicyError) else type(error).__name__
    source_line=None
    tb=error.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code is original_send.__code__:
            source_line=tb.tb_lineno
        tb=tb.tb_next
    print(json.dumps(dict(result='SOURCE_FAILURE',stage=stage,code=cause if cause in allowed_errors else 'OTHER',
        http_status=http_status,backend_error=backend_error,source_line=source_line),sort_keys=True),flush=True)
    result=1
finally:
    signal.alarm(0)
raise SystemExit(result)
'''.replace('__ERRORS__',repr(tuple(sorted(SOURCE_ERRORS))))

def source_failure(value):
    need(type(value) is dict and set(value)=={'result','stage','code','http_status','backend_error','source_line'}
         and value['result']=='SOURCE_FAILURE' and value['stage'] in SOURCE_STAGES
         and value['code'] in SOURCE_ERRORS and (value['backend_error'] is None or value['backend_error'] in SOURCE_ERRORS)
         and (value['source_line'] is None or type(value['source_line']) is int and 1<=value['source_line']<=10000)
         and (value['http_status'] is None or type(value['http_status']) is int and 100<=value['http_status']<=599),
         'SOURCE_DIAGNOSTIC_INVALID')
    return value

class SourceOutput:
    def __init__(self,proc):self.proc=proc;self.buf=b''
    def result(self,seconds):
        end=time.monotonic()+seconds
        while True:
            if b'\n' in self.buf:
                line,self.buf=self.buf.split(b'\n',1)
                prompt=b'Type NEXT to authorize one assessment and submission, or STOP: '
                if line.startswith(prompt):line=line[len(prompt):]
                need(line.startswith(b'{'),'SOURCE_CHILD_UNCONFIRMED')
                return json.loads(line)
            remaining=end-time.monotonic()
            need(remaining>0 and bool(select.select([self.proc.stdout],[],[],remaining)[0]),'SOURCE_CHILD_DEADLINE')
            raw=os.read(self.proc.stdout.fileno(),4096)
            need(bool(raw),'SOURCE_CHILD_EXITED')
            self.buf+=raw;need(len(self.buf)<=MAX_LINE,'SOURCE_OUTPUT_LIMIT')
    def next(self):
        self.proc.stdin.write(b'NEXT\n');self.proc.stdin.flush()
    def stop(self):
        if self.proc.poll() is None:
            try:self.proc.stdin.write(b'STOP\n');self.proc.stdin.flush()
            except (OSError,BrokenPipeError):pass

def physical(prompt):
    print(prompt,flush=True)
    with open('/dev/tty','r') as tty:
        need(bool(select.select([tty],[],[],180)[0]),'OPERATOR_PHYSICAL_STEP_TIMEOUT')
        need(tty.readline()=='\n','PHYSICAL_STEP_CANCELLED')

def round_receipt(value,number,rows,ids,expected):
    from hioc.availability_contract import digest, timestamp
    from hioc.availability_local_source import validate_batch
    validate_batch(rows)
    ordered=[next(x for x in rows if x['asset_id']==key) for key in ids]
    need(value.get('result')=='OBSERVATIONS_RECEIVED' and value.get('round')==number
        and value.get('completed_requests')==6 and value.get('receipt_sha256')==digest(ordered)
        and value.get('sample_ids')==[x['sample_id'] for x in ordered]
        and value.get('evidence')==[expected,'POSITIVE']
        and [x['evidence_kind'] for x in ordered]==[expected,'POSITIVE']
        and all(x['collection_status']=='SUCCESS' and x['completeness']=='COMPLETE' for x in ordered)
        and value.get('observed_at')==ordered[0]['observed_at'],'UNEXPECTED_SOURCE_EVIDENCE')
    need(all(timestamp(x['collected_at'])<=timestamp(now())<timestamp(x['valid_until']) for x in rows),'SOURCE_BATCH_NOT_FRESH')
    return ordered

def check_state(state,reader,ids,expected,lifecycle,n,incident):
    from hioc.availability_contract import digest
    target,peer=ids
    need(set(state['evaluations'])==set(ids) and state['legacy_active'] is None,'EVALUATION_SCOPE')
    statuses=[reader.read(k) for k in ids]
    need(all(s['result']=='READ' and s['policy_binding']=='CURRENT'
             and s['current_policy_revision']==s['applied_policy_revision']==1 for s in statuses),'POLICY_APPLICATION_NOT_CONFIRMED')
    need([s['expected_availability'] for s in statuses]==[True,False]
        and [s['evaluation']['availability_state'] for s in statuses]==[expected,'NOT_MONITORED']
        and statuses[0]['evaluation']['freshness']=='FRESH'
        and statuses[1]['evaluation']['reason_code']=='OPERATOR_DISABLED'
        and statuses[1]['observations']==[],'EVALUATION_STATE_MISMATCH')
    key=digest(['pe7_expected_availability',target])
    need(set(state['cases'])==({key} if lifecycle else set()),'CASE_SCOPE')
    case=state['cases'].get(key)
    if case:
        need(case['lifecycle']==lifecycle and case['severity']=='warning' and case['episode']==1
            and case['suppression_reason'] is None and case['policy_revision']==1
            and (incident is None or incident==case['incident_id']),'CASE_LIFECYCLE_OR_IDENTITY')
        incident=case['incident_id']
    need(len(state['outbox'])==n and all(x['asset_id']==target and x['grant'] is None
        and x['state']=='PENDING_AUTHORIZATION' for x in state['outbox'].values()),'TEST_OUTBOX_SCOPE')
    kinds=sorted(x['event']['event_kind'] for x in state['outbox'].values())
    need(kinds==([] if n==0 else ['OUTAGE_STARTED'] if n==1 else ['OUTAGE_RECOVERED','OUTAGE_STARTED']),'TEST_OUTBOX_EVENTS')
    return incident,dict(states=[s['evaluation']['availability_state'] for s in statuses],
        reasons=[s['evaluation']['reason_code'] for s in statuses],
        applied_revisions=[s['applied_policy_revision'] for s in statuses],
        target_counts={k:state['evaluations'][target]['machine'][k] for k in ('negative_count','positive_count')},
        incident_id=incident,lifecycle=lifecycle,queued_test_events=kinds,status_sha256=[digest(s) for s in statuses])

def validate_retained(v3,final_store):
    need(v3['result']=='STOP_BOUNDED_SOURCE_EVALUATION_REVIEW_REQUIRED'
        and v3['error']=='SOURCE_DIAGNOSTIC_STOP' and v3['completed_rounds']==4
        and v3['previous_source_stop_sha256']==PRIOR_RECEIPT and v3['previous_v2_stop_sha256']==V2_RECEIPT
        and v3['policy_store_sha256']==final_store
        and not any(v3[k] for k in ('listener_active','notifications_dispatched','publication_attempted','recurring_activation','automatic_retry'))
        and v3['source_diagnostic']==dict(result='SOURCE_FAILURE',stage='SUBMISSION_VALIDATION',
            code='FORBIDDEN',http_status=None,backend_error=None,source_line=95)
        and v3['test_outbox']==[dict(event_id=OUTAGE_EVENT,event_kind='OUTAGE_STARTED',state='PENDING_AUTHORIZATION')],
        'V3_SOURCE_STOP_DRIFT')
    old=v3['rounds']
    need(len(old)==4 and [x['number'] for x in old]==[1,2,3,4]
        and [x['stage'] for x in old]==['BASELINE','NEGATIVE_1','NEGATIVE_2','NEGATIVE_3']
        and [x['states'] for x in old]==[[x,'NOT_MONITORED'] for x in ('AVAILABLE','DEGRADED','DEGRADED','OFFLINE')]
        and [x['lifecycle'] for x in old]==[None,'detected','detected','active']
        and [x['incident_id'] for x in old]==[None,INCIDENT,INCIDENT,INCIDENT]
        and all(x['applied_revisions']==[1,1] for x in old)
        and [x['target_counts'] for x in old]==[dict(negative_count=n,positive_count=int(n==0)) for n in range(4)]
        and old[-1]['engine_sha256']==LAST_ENGINE and old[-1]['observation_store_sha256']==LAST_OBSERVATIONS
        and old[-1]['queued_test_events']==['OUTAGE_STARTED'],'V3_ROUND_CHAIN_DRIFT')
    return old

def check_active(state,ids):
    from hioc.availability_contract import digest
    target,peer=ids
    key=digest(['pe7_expected_availability',target])
    need(set(state['cases'])=={key} and set(state['evaluations'])==set(ids)
        and set(state['outbox'])=={OUTAGE_EVENT} and state['legacy_active'] is None,'RETAINED_ACTIVE_SCOPE')
    case=state['cases'][key];event=state['outbox'][OUTAGE_EVENT]
    need(case['incident_id']==INCIDENT and case['episode']==1 and case['lifecycle']=='active'
        and case['availability_state']=='OFFLINE' and case['policy_revision']==1
        and case['events']==[OUTAGE_EVENT] and case['suppression_reason'] is None
        and event['state']=='PENDING_AUTHORIZATION' and event['grant'] is None
        and event['asset_id']==target and event['event']['event_kind']=='OUTAGE_STARTED'
        and state['evaluations'][target]['machine']['negative_count']==3
        and state['evaluations'][peer]['evaluation']['availability_state']=='NOT_MONITORED','RETAINED_ACTIVE_DRIFT')

def main():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='PREPARED_RUNTIME_AND_EXISTING_POLICIES'
    r=reviewer();v=r.module()
    review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import digest,strict_json,timestamp
    from hioc.availability_local_source import TARGET,PEER
    from hioc.availability_incidents import EngineState
    from hioc.availability import AvailabilityReader
    d,controller,record=cont.delivery_identity(p,t)
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    need(not any(x.name.startswith(PREFIX) for x in p.EVIDENCE.iterdir()),'SOURCE_SESSION_EXISTS_NO_RETRY')
    prior_raw=p.read_capture(t,evidence,PRIOR_PREFIX+'receipt')
    prior=json.loads(prior_raw)
    need(sha(prior_raw)==PRIOR_RECEIPT and canonical(prior)==prior_raw
         and prior['result']=='STOP_BOUNDED_SOURCE_EVALUATION_REVIEW_REQUIRED'
         and prior['error']=='SOURCE_CHILD_UNCONFIRMED' and prior['completed_rounds']==0
         and prior['rounds']==[] and prior['test_outbox']==[]
         and prior['policy_store_sha256']==r.FINAL_STORE
         and all(prior[k] is False for k in ('listener_active','notifications_dispatched','publication_attempted','recurring_activation','automatic_retry')),
         'PRIOR_SOURCE_STOP_DRIFT')
    for label in ('before','after'):
        need(sha(p.read_capture(t,evidence,PRIOR_PREFIX+label))==prior[label]['sha256'],'PRIOR_CAPTURE_DRIFT')
    v2_raw=p.read_capture(t,evidence,V2_PREFIX+'receipt')
    v2=json.loads(v2_raw)
    need(sha(v2_raw)==V2_RECEIPT and canonical(v2)==v2_raw
        and v2['result']=='STOP_BOUNDED_SOURCE_EVALUATION_REVIEW_REQUIRED'
        and v2['error']=='SOURCE_DIAGNOSTIC_STOP' and v2['completed_rounds']==0
        and v2['rounds']==[] and v2['test_outbox']==[]
        and v2['source_diagnostic']==dict(result='SOURCE_FAILURE',stage='SUBMISSION_VALIDATION',
            code='OTHER',http_status=None,backend_error=None)
        and v2['previous_source_stop_sha256']==PRIOR_RECEIPT
        and v2['policy_store_sha256']==r.FINAL_STORE
        and all(v2[k] is False for k in ('listener_active','notifications_dispatched','publication_attempted','recurring_activation','automatic_retry')),
        'V2_SOURCE_STOP_DRIFT')
    for label in ('before','after'):
        need(sha(p.read_capture(t,evidence,V2_PREFIX+label))==v2[label]['sha256'],'V2_CAPTURE_DRIFT')
    v3_raw=p.read_capture(t,evidence,V3_PREFIX+'receipt')
    v3=json.loads(v3_raw)
    need(sha(v3_raw)==V3_RECEIPT and canonical(v3)==v3_raw,'V3_RECEIPT_DRIFT')
    old=validate_retained(v3,r.FINAL_STORE)
    for label in ('before','after'):
        need(sha(p.read_capture(t,evidence,V3_PREFIX+label))==v3[label]['sha256'],'V3_CAPTURE_DRIFT')
    for row in old:
        need(t.read(evidence,V3_PREFIX+f"round-{row['number']}.json")==canonical(row),'V3_ROUND_FILE_DRIFT')
    for name,expected in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,name))==expected,'PREPARED_CONFIG_DRIFT')
    previous=p.read_capture(t,evidence,'operator-session-v3-receipt')
    need(sha(previous)==r.SESSIONS['v3'][0] and json.loads(previous)['creation_receipts']==r.CREATIONS,'CREATION_RECEIPT_DRIFT')
    profiles=t.profile_assessment();need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    store=PolicyStore(p.HOME);service=PolicyService(store)
    keys={digest(k):k for k in profiles};need(set(keys)=={TARGET,PEER},'PROFILE_COHORT_DRIFT')
    ids=[keys[TARGET],keys[PEER]]
    def policy_check():
        current=store.load_store()
        need(set(current['assets'])==set(ids) and current['store_revision']==3 and current['asset_count']==2
            and sha(store.read_bytes(store.store_path))==r.FINAL_STORE and store.durability_pair_confirmed(current),'POLICY_STORE_DRIFT')
        for key,value in zip(ids,(True,False)):
            item=current['assets'][key]
            need(item['revision']==1 and item['expected_availability'] is value and item['infrastructure_device'] is False
                and item['infrastructure_type'] is None and service.attachment(key)=='strong','POLICY_OR_ATTACHMENT_DRIFT')
    policy_check()
    engine=EngineState(p.HOME/p.ENGINE,Path(p.INCIDENT_LOCK));reader=AvailabilityReader(PolicyService(store),engine,now)
    obs=p.HOME/p.OBS/'observations.json'
    def retained_check():
        need(sha(store.read_bytes(engine.path))==LAST_ENGINE and sha(store.read_bytes(obs))==LAST_OBSERVATIONS
            and set(x.name for x in obs.parent.iterdir())=={'observations.json'}
            and not os.path.lexists(p.HOME/'config/pe7_availability.json'),'RETAINED_ENGINE_OR_OBSERVATION_DRIFT')
        with engine.transaction(): state=engine.read()
        check_active(state,ids)
    retained_check()
    config=narrow_source(json.loads(t.read(files,'backend.bounded.json')))
    settings=json.loads(t.read(files,'engine.bounded.json'))
    need(settings==dict(enabled=True,policy_profiles=profiles,notifications_enabled=False),'EVALUATOR_SCOPE')
    # The accepted engine function, not its operational wrapper (which also
    # runs legacy engine and MQTT publishing), is the exact bounded writer.
    path=p.HOME/ENGINE_BIN;raw=path.read_bytes()
    need(sha(raw)==ENGINE_SHA and not any(x.is_symlink() for x in (path,*path.parents)),'ENGINE_RUNTIME_DRIFT')
    engine_mod=v.load_module('pe74_native_cycle',raw,path,ENGINE_SHA)
    need(engine_mod.HIOC_HOME==p.HOME,'ENGINE_HOME_DRIFT')
    source_path=p.HOME/SOURCE_BIN;source_sha=controller.snapshot()[SOURCE_BIN]['sha256']
    need(sha(source_path.read_bytes())==source_sha,'SOURCE_RUNTIME_DRIFT')
    need(not subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10).strip(),'PORT_ALREADY_IN_USE')
    migration=json.loads(t.read(evidence,'continuation-receipt.json'))['migration']
    backup=store.backup_dir/migration['backup_name']
    # Temporary source-only grant lives in private evidence; no public config.
    STAGE='PROSPECTIVE_CAPTURE'
    with d.common_mutex(controller.fs):
        retained_check()
        before,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'before',p.canonical(raw))
        backend_name=PREFIX+'backend.json'
        t.write(evidence,backend_name,canonical(config))
        t.write(evidence,PREFIX+'intent.json',canonical(dict(authorization=AUTH,before_sha256=before.digest,
            policy_store_sha256=r.FINAL_STORE,source_sha256=source_sha,engine_sha256=ENGINE_SHA,
            maximum_rounds=2,maximum_requests=12,maximum_seconds=WINDOW,operator_grant=False,
            previous_v3_stop_sha256=V3_RECEIPT,
            previous_source_stop_sha256=PRIOR_RECEIPT,previous_v2_stop_sha256=V2_RECEIPT,
            notifications_enabled=False,publication_enabled=False,prior_receipt_sha256=r.SESSIONS['v3'][0])))
        server=child=None;stream=None;rounds=[];failure=None;diagnostic=None;incident=INCIDENT
        try:
            STAGE='FINITE_SOURCE_LISTENER'
            server=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s',str(WINDOW)+'s',
                sys.executable,'-I','-B',str(p.HOME/'pi4/bin/hioc-availability-adapter.py'),
                '--home',str(p.HOME),'--configuration',str(p.EVIDENCE/backend_name),'--serve'],
                start_new_session=True,stdin=subprocess.DEVNULL)
            end=time.monotonic()+15
            while time.monotonic()<end and server.poll() is None:
                if v.ports(server):break
                time.sleep(.25)
            need(server.poll() is None and v.ports(server),'SOURCE_LISTENER_NOT_READY')
            STAGE='LEAST_PRIVILEGE_SOURCE'
            command=['/usr/bin/timeout','--signal=TERM','--kill-after=5s',str(WINDOW)+'s',
                '/usr/bin/sudo','-n','/usr/bin/setpriv','--reuid=1000','--regid=1000','--init-groups',
                '--bounding-set=-all,+net_raw','--inh-caps=-all,+net_raw','--ambient-caps=-all,+net_raw','--no-new-privs',
                sys.executable,'-I','-B','-u','-c',SOURCE_WRAPPER,str(source_path),source_sha,str(p.PRIVATE/'source.bounded.json')]
            child=subprocess.Popen(command,start_new_session=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            stream=SourceOutput(child)
            ready=stream.result(35)
            if ready.get('result')=='SOURCE_FAILURE':
                diagnostic=source_failure(ready);public(diagnostic);raise Stop('SOURCE_DIAGNOSTIC_STOP')
            need(ready==dict(result='READY_BOUNDED_SOURCE_SESSION',maximum_rounds=6,maximum_requests=36,recurring=False),'NATIVE_SOURCE_NOT_READY')
            public(dict(result='FINITE_RECOVERY_ONLY_READY',maximum_rounds=2,maximum_requests=12,
                retained_outage_rounds=4,notifications_enabled=False,ha_restart=False))
            last_start=None;last_observed=None;samples={x for row in old for x in row['sample_ids']}
            for number,(label,kind,target_state,lifecycle,outbox) in enumerate(PLAN[4:],5):
                STAGE=label
                if last_start is not None:time.sleep(max(0,last_start+CADENCE-time.monotonic()))
                policy_check();need(server.poll() is None and child.poll() is None,'BOUND_CHILD_EXITED')
                last_start=time.monotonic();stream.next();value=stream.result(48)
                if value.get('result')=='RECOVERY_EVIDENCE_NOT_READY':
                    need(set(value)=={'result','evidence'} and type(value['evidence']) is list
                         and len(value['evidence'])==2 and all(x in ('POSITIVE','NEGATIVE','UNKNOWN') for x in value['evidence']),
                         'RECOVERY_DIAGNOSTIC_INVALID')
                    diagnostic=value;public(value);raise Stop('RECOVERY_POSITIVE_EVIDENCE_NOT_READY')
                if value.get('result')=='SOURCE_FAILURE':
                    diagnostic=source_failure(value);public(diagnostic);raise Stop('SOURCE_DIAGNOSTIC_STOP')
                data=store.read_bytes(obs);snapshot=strict_json(data,limit=262144,depth=6)
                need(set(snapshot)=={'schema_version','observations'} and snapshot['schema_version']=='1.0'
                    and len(snapshot['observations'])==2,'OBSERVATION_STORE_SCOPE')
                rows=round_receipt(value,number-4,snapshot['observations'],ids,kind)
                need(not samples.intersection(value['sample_ids']) and len(set(value['sample_ids']))==2,'REPEATED_SAMPLE')
                samples.update(value['sample_ids'])
                observed=timestamp(value['observed_at'])
                if number==6:
                    need(60<=(observed-last_observed).total_seconds()<=75,'BOUNDED_CADENCE_MISSED')
                last_observed=observed
                evaluated=now()
                result=engine_mod.run_availability_cycle(service,engine,profiles,rows,evaluated,
                    operator_enabled=lambda:False,transport=None,publisher=None)
                need(result['outcomes']=={},'NOTIFICATION_DISPATCH_UNEXPECTED')
                with engine.transaction():state=engine.read()
                incident,detail=check_state(state,reader,ids,target_state,lifecycle,outbox,incident)
                policy_check()
                entry=dict(stage=label,number=number,observed_at=value['observed_at'],evaluated_at=evaluated,
                    source_receipt_sha256=value['receipt_sha256'],sample_ids=value['sample_ids'],
                    observation_store_sha256=sha(data),engine_sha256=sha(store.read_bytes(engine.path)),**detail)
                t.write(evidence,PREFIX+f'round-{number}.json',canonical(entry))
                rounds.append(entry);public(entry)
            stream.stop()
            need(child.wait(timeout=10)==0,'SOURCE_SESSION_EXIT')
        except (Exception,KeyboardInterrupt) as e:failure=code(e)
        finally:
            if stream:stream.stop()
            if child is not None:v.close_child(child)
            if server is not None:v.close_child(server)
        STAGE='POST_SESSION_EVIDENCE'
        need(controller.observe()==record['before']['scheduler'],'SCHEDULER_BOUNDARY_DRIFT')
        try:
            policy_check()
            with engine.transaction():final_state=engine.read()
            final_outbox=[dict(event_id=k,state=x['state'],event_kind=x['event']['event_kind'])
                          for k,x in sorted(final_state['outbox'].items())]
            need(all(x['state']=='PENDING_AUTHORIZATION' for x in final_outbox),'FINAL_OUTBOX_STATE')
        except Exception as e:
            final_outbox=None;failure=failure or code(e)
        after,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'after',p.canonical(raw))
        diff=p.compare(ev,before,after,backup)
        paths={sha(canonical(key)):key for key in set(before._objects)|set(after._objects)}
        owned={('producer_state',str(x)) for x in (engine.path,obs,obs.parent,engine.path.parent)}
        owned.add(('locks','/tmp/hioc-pe7-observations.lock'))
        for item in diff:
            item['allowed']=False;item['session_candidate']=paths[item['object_sha256']] in owned
        report=dict(result='BOUNDED_RETAINED_OUTAGE_RECOVERY_PASS' if len(rounds)==2 and failure is None else 'STOP_BOUNDED_SOURCE_EVALUATION_REVIEW_REQUIRED',
            error=failure,source_diagnostic=diagnostic,previous_source_stop_sha256=PRIOR_RECEIPT,previous_v2_stop_sha256=V2_RECEIPT,previous_v3_stop_sha256=V3_RECEIPT,retained_outage_rounds=4,completed_recovery_rounds=len(rounds),completed_rounds=4+len(rounds),rounds=rounds,policy_store_sha256=sha(store.read_bytes(store.store_path)),
            before={'sha256':before.digest,'started_at':before.started_at,'ended_at':before.ended_at},
            after={'sha256':after.digest,'started_at':after.started_at,'ended_at':after.ended_at},
            differences=diff,protection_disposition='INDEPENDENT_REVIEW_REQUIRED',historical_p_gap_preserved=True,
            listener_active=False,notifications_dispatched=False,publication_attempted=False,recurring_activation=False,
            test_outbox=final_outbox,test_outbox_review_required=final_outbox is None or bool(final_outbox),automatic_retry=False)
        raw=canonical(report);p.write_capture(t,evidence,PREFIX+'receipt',raw)
        return {k:v for k,v in report.items() if k not in ('differences','rounds')}|dict(receipt_sha256=sha(raw),
            difference_count=len(diff),session_candidate_count=sum(x['session_candidate'] for x in diff))
def interrupted(*_):raise KeyboardInterrupt
if __name__=='__main__':
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGHUP,interrupted)
    try:public(main())
    except (Exception,KeyboardInterrupt) as e:public(dict(result='STOP_BOUNDED_SOURCE_EVALUATION_REVIEW_REQUIRED',stage=STAGE,error=code(e),automatic_retry=False,recurring_activation=False))
