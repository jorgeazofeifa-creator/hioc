#!/usr/bin/env python3
"""One bounded T06/T07 session, with T14 conflict and retirement of test events."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
V5='046d2f7cf347d212733f9895fec9f29330556506'
V5_SHA='acb41437fb64408f101076fbd920905f87bd65a4010258457fd1788c221a4337'
V3='229e58fcc16ed017e5ccb5732ddfec217b14f368'
V3_SHA='3a11f6b29ec156bf2be5159e6e4603b93e0048eedd5a52510ed69ac1aeb31e11'
DELIVERY='2ffad8d33ba473b3523e39fa87bd37314ae2c298'
DELIVERY_SHA='34ea54b01cdd3b8eb48698784635409958f007f92a30c16a44086e2ad2448fae'
JOURNAL='6a0631921568e940c0522bcf8c616b0ee7aec3bad4c174b6a2dfeefdd57a9f2a'
PRIOR='da3b392f53b265ae6d2600416a2e33f9e8fa190791e3ad296b6ed6f5eea009e1'
PREFIX='open-episode-v1-'
STORE='cd86a9376013de6309cbc4c1c52c1d67bb4a1df0bb14aa239cd92e34c4c94155'
ENGINE='c7e0a506cc9d3946422ce02fcde36a911201238db023f3e809eec5b1ed4c5eb3'
OBS='82ec9109e309637cd8bf07eea0c0d753e598d1c64786043fc1a4ae6d11747cee'
AUTH='PE74_OWNER_APPROVED_OPEN_EPISODE_AFFECTED_SCOPE'
STAGE='ENTRY'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(v):print(canonical(v).decode(),flush=True)
def module(name,commit,path,expected):
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',commit+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==expected,'MODULE_DRIFT')
    m=types.ModuleType(name);m.__file__=str(SOURCE/path);sys.modules[name]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

# Existing adapter performs mTLS/actor ACL first. Exact revision and fields
# are a second, additional restriction. T14 marker is emitted only on native 409.
GUARD=r'''
import hashlib,json,sys,os
from pathlib import Path
path,expected,home,config,evidence=sys.argv[1:]
raw=Path(path).read_bytes()
assert len(raw)<=1048576 and hashlib.sha256(raw).hexdigest()==expected
sys.path.insert(0,str(Path(home)/'pi4/lib'))
from hioc.asset_policy import PolicyService
from hioc.availability_contract import require,strict_json,PolicyError,digest
from hioc.availability_server import private_file
original=PolicyService.mutate_policy
def guarded(self,operation,payload,issuer,actor,reauthorize):
    require(operation=='update','FORBIDDEN')
    rev=payload['expected_store_revision']
    require(type(rev) is int and 13<=rev<=16,'FORBIDDEN')
    gate=Path(evidence)/('open-episode-v1-step-'+str(rev)+'.json')
    require(gate.is_file() and not gate.is_symlink(),'FORBIDDEN')
    value=strict_json(Path(private_file(str(gate))).read_bytes(),limit=8192,depth=3)
    require(value=={k:payload[k] for k in ('asset_id','store_epoch','expected_store_revision','expected_revision','fields')},'FORBIDDEN')
    try:return original(self,operation,payload,issuer,actor,reauthorize)
    except PolicyError as e:
        if rev==15 and e.code=='REVISION_CONFLICT':
            marker=Path(evidence)/'open-episode-v1-conflict.json'
            result=json.dumps(dict(code=e.code,operation_ref=digest(payload['operation_id']),gate_ref=digest(value)),sort_keys=True,separators=(',',':')).encode()
            try:
                fd=os.open(marker,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
            except FileExistsError:pass
            else:
                with os.fdopen(fd,'wb') as f:f.write(result);f.flush();os.fsync(f.fileno())
                parent=os.open(evidence,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)
                try:os.fsync(parent)
                finally:os.close(parent)
        raise
PolicyService.mutate_policy=guarded
sys.argv=[path,'--home',home,'--configuration',config,'--serve']
exec(compile(raw,path,'exec'),{'__name__':'__main__','__file__':path})
'''

def check_case(state,key,incident,episode,lifecycle,suppression,availability,old_events,new_kinds,*,retired=False):
    from hioc.availability_contract import digest
    need(set(state['cases'])=={key} and state['legacy_active'] is None,'CASE_SCOPE')
    c=state['cases'][key]
    need(c['episode']==episode and c['incident_id']==incident==digest([key,episode])
         and c['lifecycle']==lifecycle and c['suppression_reason']==suppression
         and c['availability_state']==availability and c['severity']=='warning','CASE_LIFECYCLE_DRIFT')
    events=state['outbox'];need(old_events<=set(events),'OLD_EVENT_LOST')
    need(all(e['grant'] is None for e in events.values())
         and all(events[k]['state']=='CANCELLED' for k in old_events),'OLD_TEST_EVENT_DRIFT')
    new=set(events)-old_events
    need(set(c['events'])==new and sorted(events[k]['event']['event_kind'] for k in new)==sorted(new_kinds)
         and all(events[k]['event']['incident_id']==incident for k in new),'NEW_EVENT_SCOPE')
    for k in new:
        item=events[k]
        expected='CANCELLED' if retired or (suppression=='OPERATOR_DISABLED') or (item['event']['event_kind']=='OUTAGE_STARTED' and lifecycle in ('recovering','resolved')) else 'PENDING_AUTHORIZATION'
        # During re-enable UNKNOWN the start is already cancelled.
        if item['event']['event_kind']=='OUTAGE_STARTED' and availability=='UNKNOWN':expected='CANCELLED'
        need(item['state']==expected,'NEW_EVENT_STATE_DRIFT')
    return c

def pi3():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    m=module('pe74_v5',V5,'tools/pe74_policy_transition_session_v5.py',V5_SHA)
    q=module('pe74_source_v3',V3,'tools/pe74_source_evaluation_session_v3.py',V3_SHA)
    delta=module('pe74_t07_delivery',DELIVERY,'tools/pe74_resume_delivery.py',DELIVERY_SHA)
    # Independently bind the successful delivery, before opening the new operation.
    old_argv=sys.argv;sys.argv=['pe74_resume_delivery.py','verify']
    try: verified=delta.main()
    finally:sys.argv=old_argv
    need(verified['journal_sha256']==JOURNAL and verified['result']=='T07_CORRECTION_DELIVERED_DISABLED','T07_DELIVERY_NOT_CONFIRMED')
    r=q.reviewer();v=r.module();review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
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
    d=p.source_module(t.DELIVERY,'tools/pe74_source_delivery.py',t.DELIVERY_SHA)
    primitive,payload=d.source_gate();controller=d.Delivery(primitive.NativeFS(p.HOME),payload)
    record=controller.load();jr=json.loads(controller.fs.read(delta.TX+'/journal.json'))
    expected_runtime={**jr['before'],**jr['installed']}
    need(sha(controller.fs.read(delta.TX+'/journal.json'))==JOURNAL and controller.snapshot()==expected_runtime
         and controller.dependency_snapshot()==record['before']['dependencies'] and controller.observe()==record['before']['scheduler'],'RUNTIME_DRIFT')
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    need(not any(x.name.startswith(PREFIX) for x in p.EVIDENCE.iterdir()),'SESSION_EXISTS_NO_RETRY')
    for n,expected in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==expected,'PREPARED_CONFIGURATION_DRIFT')
    prior_raw=p.read_capture(t,evidence,m.PREFIX+'receipt');prior=json.loads(prior_raw)
    need(sha(prior_raw)==PRIOR and prior['result']=='BOUNDED_TRANSITIONS_VERIFIED' and prior['completed_steps']==10
         and prior['test_outbox_retired'] and prior['store_sha256']==STORE and prior['engine_sha256']==ENGINE and prior['observation_sha256']==OBS,'PRIOR_RECEIPT_DRIFT')
    profiles=t.profile_assessment();need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    refs={digest(k):k for k in profiles};need(set(refs)=={TARGET,PEER},'COHORT_DRIFT');ids=[refs[TARGET],refs[PEER]]
    store=PolicyStore(p.HOME);service=PolicyService(store);engine=EngineState(p.HOME/p.ENGINE,Path(p.INCIDENT_LOCK))
    obs=p.HOME/p.OBS/'observations.json';reader=AvailabilityReader(service,engine,q.now)
    def hashes():return [sha(store.read_bytes(x)) for x in (store.store_path,engine.path,obs)]
    current=store.load_store()
    need(hashes()==[STORE,ENGINE,OBS] and current['store_revision']==13 and store.durability_pair_confirmed(current)
         and set(current['assets'])==set(ids) and all(service.attachment(k)=='strong' for k in ids),'INITIAL_STATE_DRIFT')
    need([(current['assets'][k]['expected_availability'],current['assets'][k]['infrastructure_device'],current['assets'][k]['infrastructure_type']) for k in ids]==[(True,False,None),(False,False,None)],'POLICY_SCOPE')
    state=validate_state(strict_json(store.read_bytes(engine.path),limit=16777216,depth=24));key=digest(['pe7_expected_availability',ids[0]])
    old_events=set(state['outbox']);old_case=state['cases'][key]
    need(old_case['lifecycle']=='resolved' and old_case['episode']==1 and len(old_events)==2 and all(x['state']=='CANCELLED' and x['grant'] is None for x in state['outbox'].values()),'INITIAL_CASE_DRIFT')
    episode=old_case['episode']+1;incident=digest([key,episode])
    cfg=json.loads(t.read(files,'backend.bounded.json'));trust=cfg['issuer_trusts'][0];actor=next(iter(trust['actors']));grants=trust['actors'][actor]
    need(len(cfg['issuer_trusts'])==len(trust['actors'])==1 and trust['enabled'] is True and set(grants)=={'get','create','update','result','availability_status'}
         and all(type(x) is list and set(x)==set(ids) for x in grants.values()) and cfg['local_observation_trust']['enabled'] is True and cfg['observation_trusts']==[],'TRUST_SCOPE')
    trust['actors'][actor]={k:grants[k] for k in ('get','update','result','availability_status')}
    need(json.loads(t.read(files,'engine.bounded.json'))==dict(enabled=True,policy_profiles=profiles,notifications_enabled=False),'ENGINE_SCOPE')
    engine_path=p.HOME/q.ENGINE_BIN;engine_mod=v.load_module('pe74_open_episode_cycle',engine_path.read_bytes(),engine_path,delta.FILES[q.ENGINE_BIN][2])
    need(engine_mod.HIOC_HOME==p.HOME,'ENGINE_HOME')
    source_path=p.HOME/q.SOURCE_BIN;adapter_path=p.HOME/'pi4/bin/hioc-availability-adapter.py'
    source_sha=expected_runtime[q.SOURCE_BIN]['sha256'];adapter_sha=expected_runtime['pi4/bin/hioc-availability-adapter.py']['sha256']
    migration=json.loads(t.read(evidence,'continuation-receipt.json'))['migration'];backup=store.backup_dir/migration['backup_name']
    STAGE='OPEN_EPISODE_SESSION'
    with d.common_mutex(controller.fs):
        need(hashes()==[STORE,ENGINE,OBS] and controller.snapshot()==expected_runtime,'PREFLIGHT_DRIFT')
        before,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'before',p.canonical(raw))
        # All previous episode state remains in an immutable private preimage.
        prior_engine=store.read_bytes(engine.path);need(sha(prior_engine)==ENGINE,'ENGINE_PREIMAGE_DRIFT')
        t.write(evidence,PREFIX+'engine-before.json',prior_engine)
        t.write(evidence,PREFIX+'backend.json',canonical(cfg))
        t.write(evidence,PREFIX+'intent.json',canonical(dict(authorization=AUTH,prior_receipt_sha256=PRIOR,delivery_journal_sha256=JOURNAL,before_sha256=before.digest,maximum_updates=4,maximum_rounds=6,maximum_requests=36,notifications=False,publication=False,maximum_step_seconds=1800)))
        initial=set(store.backup_dir.glob('assets-*.json'));proc=child=stream=None;steps=[];rounds=[];failure=None;disconnected=False;last_start=None;last_rows=None;conflict=None
        def persist(label,entry):
            t.write(evidence,PREFIX+label+'.json',canonical(entry));public(entry)
        def evaluate(rows,expected,lifecycle=None,suppression=None,kinds=(),retired=False,reason=None,count=None):
            previous=hashes()
            def invoke():
                if expected in ('AVAILABLE','DEGRADED','OFFLINE','RECOVERING') and not retired:
                    need(all(timestamp(q.now())<timestamp(row['valid_until']) for row in rows),'SAMPLE_EXPIRED')
                return engine_mod.run_availability_cycle(service,engine,profiles,rows,q.now(),operator_enabled=lambda:False,transport=None,publisher=None)
            output=m.retry_lock(invoke,lambda:hashes()==previous);need(output['outcomes']=={},'DISPATCH_UNEXPECTED')
            def read_engine():
                with engine.transaction():return engine.read()
            state=m.retry_lock(read_engine,lambda:hashes()[0]==previous[0])
            need(hashes()[0]==previous[0] and hashes()[2]==previous[2],'EVALUATOR_WRITE_SCOPE')
            end=time.monotonic()+120
            while True:
                statuses=[reader.read(k) for k in ids]
                if all(s['result']=='READ' for s in statuses):break
                need(time.monotonic()<end and hashes()[0]==previous[0],'READ_CONTENTION_REVIEW_REQUIRED');time.sleep(1)
            if isinstance(expected,tuple):
                actual=statuses[0]['evaluation']['availability_state'] if statuses[0]['evaluation'] else None
                need(actual in expected,'RESTORED_STATE_DRIFT');expected=actual
            want=[expected,'NOT_MONITORED']
            need(all(s['result']=='READ' and s['policy_binding']=='CURRENT' and s['current_policy_revision']==s['applied_policy_revision']==current['assets'][k]['revision'] for k,s in zip(ids,statuses))
                 and [s['evaluation']['availability_state'] for s in statuses]==want,'APPLIED_STATE_DRIFT')
            c=state['cases'][key]
            if lifecycle is not None:check_case(state,key,incident,episode,lifecycle,suppression,expected,old_events,kinds,retired=retired)
            if reason:need(statuses[0]['evaluation']['reason_code']==reason,'REASON_DRIFT')
            machine=state['evaluations'][ids[0]]['machine']
            if count is not None:need(machine['positive_count']==count,'POSITIVE_COUNT_DRIFT')
            return dict(states=want,reason=statuses[0]['evaluation']['reason_code'],applied_revisions=[s['applied_policy_revision'] for s in statuses],
                        lifecycle=c['lifecycle'],incident_id=c['incident_id'],suppression=c['suppression_reason'],positive_count=machine['positive_count'],negative_count=machine['negative_count'],
                        status_sha256=[digest(s) for s in statuses],engine_sha256=hashes()[1])
        def collect(kind):
            nonlocal last_start,last_rows
            need(len(rounds)<6,'ROUND_LIMIT')
            if last_start is not None:time.sleep(max(0,last_start+67-time.monotonic()))
            last_start=time.monotonic();stream.next();value=stream.result(115)
            if value.get('result')=='SOURCE_FAILURE':public(q.source_failure(value));raise Stop('SOURCE_DIAGNOSTIC_STOP')
            raw=strict_json(store.read_bytes(obs),limit=262144,depth=6)['observations']
            last_rows=q.round_receipt(value,len(rounds)+1,raw,ids,kind)
            row=dict(number=len(rounds)+1,kind=kind,source_receipt_sha256=value['receipt_sha256'],sample_ids=value['sample_ids'],observed_at=value['observed_at'])
            rounds.append(row);persist('source-'+str(len(rounds)),row)
            return last_rows
        def save(enabled,instruction):
            nonlocal current
            rev=current['store_revision'];need(13<=rev<=16,'UPDATE_LIMIT')
            fields=m.fields(enabled);gate=dict(asset_id=ids[0],store_epoch=current['store_epoch'],expected_store_revision=rev,expected_revision=current['assets'][ids[0]]['revision'],fields=fields)
            t.write(evidence,PREFIX+'step-'+str(rev)+'.json',canonical(gate))
            backs=set(store.backup_dir.glob('assets-*.json'));prior_sha=hashes()[0]
            print(instruction+' You have 30 minutes.',flush=True)
            end=time.monotonic()+1800;after=None
            while time.monotonic()<end and proc.poll() is None:
                try:
                    with AssetLock(store.lock_path,shared=True,read_only=True):
                        candidate=store.load_store()
                        if candidate['store_revision']!=rev:
                            need(store.durability_pair_confirmed(candidate),'DURABILITY_DRIFT');after=candidate;break
                except AssetLockTimeout:pass
                time.sleep(1)
            need(after is not None,'OPERATOR_STEP_TIMEOUT_NO_RETRY')
            result=m.verified_transition(store,current,after,gate,set(store.backup_dir.glob('assets-*.json'))-backs,digest(trust['issuer']),digest(actor),prior_sha)
            current=after;steps.append(result);persist('save-'+str(rev),result)
            return gate
        try:
            proc=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s','18000s',sys.executable,'-I','-B','-c',GUARD,str(adapter_path),adapter_sha,str(p.HOME),str(p.EVIDENCE/(PREFIX+'backend.json')),str(p.EVIDENCE)],start_new_session=True,stdin=subprocess.DEVNULL)
            end=time.monotonic()+15
            while time.monotonic()<end and proc.poll() is None:
                if m.ports(proc):break
                time.sleep(.25)
            need(m.ports(proc) and proc.poll() is None,'LISTENER_NOT_READY')
            public(dict(result='FINITE_OPEN_EPISODE_LISTENER_READY',maximum_updates=4,maximum_rounds=6,maximum_step_seconds=1800,notifications_enabled=False))
            need(m.wait_tty(1800,'Start PI5. When HA_OPERATOR_SERVICES_READY, hard-refresh Dashboard, select 192.168.100.115 (dev_477aac9468d832e8), do not save. Press Enter HERE.',proc)=='DONE','HA_NOT_READY')
            child=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s','18000s','/usr/bin/sudo','-n','/usr/bin/setpriv','--reuid=1000','--regid=1000','--init-groups','--bounding-set=-all,+net_raw','--inh-caps=-all,+net_raw','--ambient-caps=-all,+net_raw','--no-new-privs',sys.executable,'-I','-B','-u','-c',q.SOURCE_WRAPPER,str(source_path),source_sha,str(p.PRIVATE/'source.bounded.json')],start_new_session=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            stream=q.SourceOutput(child);need(stream.result(35)==dict(result='READY_BOUNDED_SOURCE_SESSION',maximum_rounds=6,maximum_requests=36,recurring=False),'SOURCE_NOT_READY')
            disconnected=True
            need(m.wait_tty(1800,'Safely disconnect ONLY 192.168.100.115 (Wyze Regleta), keep peer/gateway connected. Press Enter after disconnect.',proc)=='DONE','DISCONNECT_NOT_CONFIRMED')
            for n in (1,2,3):
                rows=collect('NEGATIVE');result=evaluate(rows,'DEGRADED' if n<3 else 'OFFLINE',None if n<3 else 'active',kinds=('OUTAGE_STARTED',) if n==3 else ())
                need(result['negative_count']==n,'NEGATIVE_COUNT_DRIFT');persist('negative-'+str(n),result)
            need(m.wait_tty(1800,'Outage established. Reconnect 192.168.100.115 NOW. Let it reconnect normally; press Enter. No physical disconnection after this.',proc)=='DONE','RESTORE_NOT_CONFIRMED')
            disconnected=False
            save(False,'T06: 192.168.100.115 — reload confirmed policy; Expected Availability OFF, Infrastructure OFF. Save policy once.')
            result=evaluate(rows,'NOT_MONITORED','active','OPERATOR_DISABLED',('OUTAGE_STARTED',),reason='OPERATOR_DISABLED',count=0);persist('T06',result)
            rows=collect('POSITIVE');persist('off-positive',evaluate(rows,'NOT_MONITORED','active','OPERATOR_DISABLED',('OUTAGE_STARTED',),count=0))
            save(True,'T07: 192.168.100.115 — Expected Availability ON, Infrastructure OFF. Save policy once.')
            need(timestamp(rows[0]['observed_at'])<timestamp(current['assets'][ids[0]]['updated_at']),'PRE_RESUME_SAMPLE_ORDER')
            persist('T07-old',evaluate(rows,'UNKNOWN','active',None,('OUTAGE_STARTED',),reason='SOURCE_OUT_OF_ORDER',count=0))
            rows=collect('POSITIVE');need(timestamp(rows[0]['observed_at'])>=timestamp(current['assets'][ids[0]]['updated_at']),'POST_RESUME_SAMPLE_ORDER');persist('T07-first',evaluate(rows,'RECOVERING','recovering',None,('OUTAGE_STARTED',),count=1))
            rows=collect('POSITIVE');persist('T07-second',evaluate(rows,'AVAILABLE','resolved',None,('OUTAGE_STARTED','OUTAGE_RECOVERED'),count=2))
            # Retire only test events via the existing operator OFF semantics.
            need(m.wait_tty(1800,'T06/T07 verified. T14: open TWO dashboard tabs, both select 192.168.100.115, reload confirmed policy in both (ON). Uncheck Expected Availability in BOTH without saving. Press Enter HERE.',proc)=='DONE','CONFLICT_PREPARATION_TIMEOUT')
            gate=save(False,'T14 / retire test events: Save policy ONCE in FIRST tab only; leave second tab stale.')
            previous=hashes()
            print('Now click Save policy ONCE in the SECOND stale tab. It must show Revision conflict. Do not reload before saving.',flush=True)
            end=time.monotonic()+1800
            while time.monotonic()<end and proc.poll() is None:
                if (p.EVIDENCE/(PREFIX+'conflict.json')).is_file():
                    conflict=json.loads(t.read(evidence,PREFIX+'conflict.json'));break
                time.sleep(1)
            need(conflict and conflict['code']=='REVISION_CONFLICT' and conflict['gate_ref']==digest(gate)
                 and conflict['operation_ref']!=digest(next(x['operation_id'] for x in current['policy_requests'] if x['committed_store_revision']==current['store_revision'])) and hashes()==previous,'NATIVE_CONFLICT_NOT_CONFIRMED')
            persist('T14',dict(result='NATIVE_REVISION_CONFLICT_VERIFIED',store_revision=current['store_revision'],conflict=conflict))
            persist('retired',evaluate(rows,'NOT_MONITORED','resolved','OPERATOR_DISABLED',('OUTAGE_STARTED','OUTAGE_RECOVERED'),retired=True))
            save(True,'Restore initial policy: use FIRST tab, reload confirmed policy; Expected Availability ON, Infrastructure OFF. Save policy once.')
            # No seventh source round. Apply only actual retained sample, truthfully stale if expired.
            expected=('AVAILABLE','STALE')
            result=evaluate(rows,expected,'resolved',None,('OUTAGE_STARTED','OUTAGE_RECOVERED'),retired=True)
            persist('restored',result)
            need(child.wait(timeout=15)==0,'SOURCE_EXIT')
            public(dict(result='OPEN_EPISODE_TRANSITIONS_VERIFIED',store_revision=current['store_revision']))
            need(m.wait_tty(1800,'All steps verified. Press Enter in PI5 to restore HA. After HA_SESSION_RESTORED_DISABLED, press Enter HERE.',proc)=='DONE','HA_RESTORE_NOT_ACKNOWLEDGED')
        except (Exception,KeyboardInterrupt) as e:
            failure=m.code(e)
        finally:
            if disconnected:print('RESTORE 192.168.100.115 to its original powered condition NOW.',flush=True)
            if stream:stream.stop()
            if child is not None:m.close_child(child)
            if proc is not None:m.close_child(proc)
        need(controller.observe()==record['before']['scheduler'] and controller.snapshot()==expected_runtime,'POST_RUNTIME_DRIFT')
        after,raw=p.capture(h,ev,controller);p.write_capture(t,evidence,PREFIX+'after',p.canonical(raw))
        final=store.load_store();new_backups=set(store.backup_dir.glob('assets-*.json'))-initial
        diff=p.compare(ev,before,after,backup);keys={sha(canonical(k)):k for k in set(before._objects)|set(after._objects)}
        owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
        owned|={('historical_journals',str(f)) for f in new_backups|{store.backup_dir}}
        owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
        for row in diff:row.update(allowed=False,session_candidate=keys[row['object_sha256']] in owned)
        final_state=validate_state(strict_json(store.read_bytes(engine.path),limit=16777216,depth=24))
        outbox=[dict(event_id=k,state=x['state'],grant_present=x['grant'] is not None) for k,x in sorted(final_state['outbox'].items())]
        report=dict(result='OPEN_EPISODE_NATIVE_PASS' if failure is None else 'STOP_OPEN_EPISODE_REVIEW_REQUIRED',error=failure,steps=steps,rounds=rounds,conflict=conflict,store_revision=final['store_revision'],store_sha256=hashes()[0],engine_sha256=hashes()[1],observation_sha256=hashes()[2],test_outbox=outbox,
            before=dict(sha256=before.digest,started_at=before.started_at,ended_at=before.ended_at),after=dict(sha256=after.digest,started_at=after.started_at,ended_at=after.ended_at),differences=diff,
            historical_p_gap_preserved=True,protection_disposition='INDEPENDENT_REVIEW_REQUIRED',listener_active=False,notifications_dispatched=False,recurring_activation=False,automatic_retry=False)
        raw=canonical(report);p.write_capture(t,evidence,PREFIX+'receipt',raw)
        return {k:v for k,v in report.items() if k not in ('differences','steps','rounds')}|dict(receipt_sha256=sha(raw),completed_updates=len(steps),completed_rounds=len(rounds),difference_count=len(diff))

def interrupted(*_):raise KeyboardInterrupt
if __name__=='__main__':
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGHUP,interrupted)
    try:public(pi3())
    except (Exception,KeyboardInterrupt) as e:
        public(dict(result='STOP_OPEN_EPISODE_REVIEW_REQUIRED',stage=STAGE,error=str(e) if isinstance(e,Stop) else type(e).__name__,automatic_retry=False));raise SystemExit(1)
