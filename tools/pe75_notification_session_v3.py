#!/usr/bin/env python3
"""Finite two-event PE75 transport qualification. No persistent schedule or HA operator grants."""
import copy,hashlib,json,os,re,signal,stat,subprocess,sys,time,types,uuid
from pathlib import Path
ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
PRIOR_CONTROL=ROOT/'hioc_pe75_notification_v1'
V2_CONTROL=ROOT/'hioc_pe75_notification_v2'
CONTROL=ROOT/'hioc_pe75_notification_v3'
STAGE='STARTUP'
PRIOR_PI3='7d01b9f1ffd8334cc6138ef4a7e4aab27acd63212dac871a9d580eeb20813565'
PRIOR_PI5='6ed056fb5978f84876599c4daedb8f3d5bbe76ec4c3999cad59a4708deac2154'
OLD=ROOT/'hioc_pe75_recurring_v1'
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
CANDIDATE='86dcc06d9eed6ad0d6d70cbc174c46ac7d8089d7'
QREF='a2e0a096332123d25f0391eb91cfa0585e6d7717'
QSHA='e65cc039a1873c3408f6d5fea1adf4d136cfb4db10d2c4f007f94ff30934e11f'
RECEIPT='94fd3e534961f312ca2d2ad9ea5b91d126234d5ed7bc7af8dc73585a2aa6467b'
ENGINE='bfc87369bafadcfd1f982829b9401eccf260f10b46d8cef3e4fc04d52b976bf3'
OBS='7060697882d317cb07c46f8b11708f585b19495c010197793b2812861fc81744'
ASSETS='3cda0989306aeb8ef4534b16abb72fee8940c17e5eaf41e16e2c2f6c1a41b6b0'
SUMMARY='home/infrastructure/hioc/incidents/pe7/summary'
EVENT='home/infrastructure/hioc/incidents/pe7/transitions'
HA_BLOB='9a92ed6bb1120691f3f35d1f2e8166bde8e2160b'
HA_SHA='62f03eaf38a98cbf7381c453bd1ec8cb036df19bbc34fbad39ddfbcba7d91550'
HA_CONFIG='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
HA_MODULE='34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7'
HELPER='input_boolean.hioc_incident_notifications'
HA_PRIOR_TX=Path('/data/.hioc-pe75-notification-v1')
HA_TX=Path('/data/.hioc-pe75-notification-v2')
class Stop(ValueError):pass
def need(x,c):
    if not x:raise Stop(c)
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(x):print(canonical(x).decode(),flush=True)
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
def module(name,raw,expected,path):
    need(sha(raw)==expected,'CODE_DRIFT')
    m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    exec(compile(raw,str(path),'exec'),m.__dict__);return m
def source_module(ref,path,digest):
    return module(Path(path).stem,git('show',ref+':'+path),digest,SOURCE/path)
def read_live(path,expected):
    need(not any(p.is_symlink() for p in (path,*path.parents)) and path.is_file(),'RUNTIME_PATH')
    raw=path.read_bytes();need(sha(raw)==expected,'RUNTIME_DRIFT');return raw
def expected_events(old,new,allowed,kind):
    need(set(old)<=set(new) and all(new[k]==v for k,v in old.items()),'OLD_OUTBOX_CHANGED')
    pending={k for k,v in new.items() if v['state']=='PENDING_AUTHORIZATION'}
    need(pending==({allowed} if kind else set()),'PENDING_EVENT_SCOPE')
    if kind:
        e=new[allowed];need(e['event']['event_kind']==kind and e['grant'] is None,'NEW_EVENT_SCOPE')
def pause(message):
    import select
    print(message,flush=True)
    with open('/dev/tty','r') as tty:
        need(bool(select.select([tty],[],[],1800)[0]),'OPERATOR_TIMEOUT')
        need(tty.readline().strip()=='','OPERATOR_STOP')
def retry_lock(operation, unchanged, *, seconds=120):
    # Retry only actual lock acquisition errors with proof no write or external side effect occurred.
    from hioc.assets import AssetLockTimeout
    deadline=time.monotonic()+seconds
    while True:
        try:return operation()
        except AssetLockTimeout:
            need(unchanged() and time.monotonic()<deadline,'LOCK_CONTENTION_REVIEW_REQUIRED')
            time.sleep(1)

def reconcile_engine(previous,current,observations,old_obs_digest,actual_obs_digest,reserved,epoch,policies,profiles,target,peer):
    from hioc.availability_contract import digest
    from hioc.availability_incidents import apply_evaluation,validate_state
    from hioc.availability import evaluate,evaluation_snapshot
    from hioc.availability_recurrence import batch_digest
    validate_state(previous);validate_state(current)
    need(current['outbox']==previous['outbox'] and len(current['outbox'])==4 and all(v['state']=='CANCELLED' and v['grant'] is None for v in current['outbox'].values()),'PRIOR_EVENT_DRIFT')
    base=copy.deepcopy(previous);base['process_epoch']=current['process_epoch']
    if not reserved:
        need(previous==current and actual_obs_digest==old_obs_digest,'UNRESERVED_STATE_DRIFT')
        return 'LOCK_BEFORE_FIRST_RESERVATION'
    need(current['process_epoch']!=previous['process_epoch'],'PROCESS_EPOCH_NOT_RESTARTED')
    if actual_obs_digest==old_obs_digest:
        need(current==base,'UNACKNOWLEDGED_ENGINE_DRIFT')
        return 'RESERVATION_WITHOUT_NEW_OBSERVATION'
    batch_digest(observations)
    by={digest(x['asset_id']):x for x in observations}
    need(set(by)=={target,peer} and all(x['source_epoch']==epoch and x['evidence_kind']=='POSITIVE' and x['collection_status']=='SUCCESS' and x['completeness']=='COMPLETE' for x in observations),'PRIOR_BASELINE_EVIDENCE_DRIFT')
    if current==base:return 'FIRST_OBSERVATION_RETAINED_NOT_EVALUATED'
    # If the evaluation had committed before the readback lock failed, prove it
    # by reproducing the pure transition at the original recorded evaluation time.
    times={v['evaluation']['evaluated_at'] for v in current['evaluations'].values()}
    need(len(times)==1,'PRIOR_EVALUATION_TIME')
    at=next(iter(times));updated=base
    for policy,changed_at in policies:
        aid=policy['asset_id'];key=digest(['pe7_expected_availability',aid]);case=base['cases'].get(key)
        rows=[x for x in observations if x['asset_id']==aid];snapshot=base['evaluations'].get(aid)
        result=evaluate(policy,policy['attachment'],profiles.get(aid),rows,snapshot['machine'] if snapshot else None,at,case_open=case is not None and case['lifecycle']!='resolved',policy_changed_at=changed_at)
        updated=apply_evaluation(updated,policy,result)
        updated['evaluations'][aid]=evaluation_snapshot(policy,result,profiles.get(aid),rows)
    need(updated==current and {digest(k):v['evaluation']['availability_state'] for k,v in current['evaluations'].items()}=={target:'AVAILABLE',peer:'NOT_MONITORED'},'PRIOR_BASELINE_TRANSITION_DRIFT')
    return 'FIRST_BASELINE_EVALUATION_REPRODUCED'

def prior_evidence(q,p,ev):
    q.CONTROL=PRIOR_CONTROL;q.directory()
    raw=q.read(PRIOR_CONTROL/'receipt.json');r=json.loads(raw)
    need(sha(raw)==PRIOR_PI3 and canonical(r)==raw and r['result']=='STOP_PE75_NOTIFICATION_REVIEW_REQUIRED' and r['error']=='AssetLockTimeout' and r['completed_rounds']==0 and r['rounds']==[] and r['event_ids']=={} and r['cron_unchanged'] is True and r['recurring_activation'] is False,'PRIOR_RECEIPT_DRIFT')
    n=q.load('7703b6ef621493b131b2bdbf6ef371589ca5a72d','tools/pe75_natural_cycle_review.py','a5e96e942aa2b2873e781246d597d5c63e5f138e0047b3b1270fd1138a39ef90')
    n.CONTROL=PRIOR_CONTROL
    a=n.retained_capture(q.read,'before',r['before_capture_sha256'],ev);b=n.retained_capture(q.read,'after',r['after_capture_sha256'],ev)
    diff=p.compare(ev,a,b,None)
    for item in diff:item['allowed']=False
    need(canonical(diff)==canonical(r['differences']) and len(diff)==12,'PRIOR_CAPTURE_DRIFT')
    keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    findings=[n.classify(keys[x['object_sha256']],a._objects.get(keys[x['object_sha256']]),b._objects.get(keys[x['object_sha256']]),ev) for x in diff]
    from collections import Counter
    need(not any(x['disposition']=='UNEXPECTED_PROTECTED_CHANGE' for x in findings),'PRIOR_PROTECTED_CHANGE')
    before=q.read(PRIOR_CONTROL/'engine.before');need(sha(before)==ENGINE,'PRIOR_ENGINE_PREIMAGE')
    intent=q.obj(PRIOR_CONTROL/'intent.json')
    need(intent['receipt_sha256']==RECEIPT and intent['incident_id']==r['incident_id'] and intent['maximum_rounds']==6 and intent['maximum_requests']==36 and intent['notification_kinds']==['OUTAGE_STARTED','OUTAGE_RECOVERED'] and intent['scheduler_changes'] is False,'PRIOR_INTENT_DRIFT')
    need(re.fullmatch('[0-9a-f]{32}',intent['epoch']),'PRIOR_EPOCH_DRIFT')
    reserved=os.path.lexists(PRIOR_CONTROL/'round-1.reserved')
    if reserved:need(q.read(PRIOR_CONTROL/'round-1.reserved')==b'reserved','PRIOR_RESERVATION_DRIFT')
    need(not any(os.path.lexists(PRIOR_CONTROL/f'round-{i}.json') for i in range(1,7)) and not any(os.path.lexists(PRIOR_CONTROL/f'round-{i}.reserved') for i in range(2,7)),'PRIOR_ROUND_SCOPE')
    q.CONTROL=CONTROL
    return json.loads(before),intent,reserved,dict(Counter(x['disposition'] for x in findings))

def admission_lock(path, expected, operation):
    """Restore only a missing native ephemeral lock; acquire that same real flock."""
    from hioc.assets import AssetLock
    path=Path(path)
    need(path==Path(expected) and not path.is_symlink(),'ADMISSION_LOCK_PATH')
    if not os.path.lexists(path):
        try:
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        except FileExistsError:
            pass  # Another native owner won creation; validate, never replace.
        else:
            try:
                os.fchmod(fd,0o600)
                info=os.fstat(fd)
                need((info.st_dev,info.st_ino)==(path.lstat().st_dev,path.lstat().st_ino),'ADMISSION_LOCK_DRIFT')
            finally:os.close(fd)
            public(dict(result='EPHEMERAL_GUARD_REESTABLISHED',guard=path.name,asset_or_incident_state_written=False))
    info=path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==info.st_gid==1000 and info.st_nlink==1 and stat.S_IMODE(info.st_mode) in (0o600,0o644),'ADMISSION_LOCK_UNSAFE')
    if stat.S_IMODE(info.st_mode)==0o644:
        # Existing approved native mode tightening; no state rewrite.
        with AssetLock(path,shared=True,timeout=120):
            public(dict(result='EPHEMERAL_GUARD_MODE_NORMALIZED',guard=path.name,asset_or_incident_state_written=False))
            return operation()
    with AssetLock(path,shared=True,read_only=True,timeout=120):return operation()

def pi3():
    global STAGE
    STAGE='SOURCE_BASELINE'
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_DRIFT')
    q=source_module(QREF,'tools/pe75_recurring_qualification.py',QSHA)
    need(sha(q.read(OLD/'receipt.json'))==RECEIPT and not os.path.lexists(CONTROL) and not os.path.lexists(V2_CONTROL),'RECEIPT_OR_SESSION_DRIFT')
    STAGE='DELIVERY_DEPENDENCIES'
    fsmod=q.load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    prior=q.load(BASE,'tools/pe74_source_delivery.py','2c22ddfbb2d2d75223fe0e8151b62664cddc849d71cac40b62c930596ed52178')
    p=q.load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    fs=fsmod.NativeFS(ROOT);record_raw=fs.read('backups/pe75-recurring-delivery-v1/journal.json')
    need(sha(record_raw)==q.JOURNAL_SHA,'DELIVERY_DRIFT');record=json.loads(record_raw)
    sys.path.insert(0,str(ROOT/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.assets import AssetLock
    from hioc.availability_contract import digest,strict_json,time_text,timestamp
    from hioc.availability_incidents import EngineState,validate_state,restart
    from hioc.availability_recurrence import acknowledged_rows,epoch_admissible
    from hioc.availability_local_source import TARGET,PEER
    from hioc.mqtt import MqttClient,BoundedNotificationTransport
    from datetime import datetime,timezone
    now=lambda:time_text(datetime.now(timezone.utc))
    store=PolicyStore(ROOT);service=PolicyService(store);eng=EngineState(ROOT/'state/incidents/pe7.json',Path('/tmp/hioc-incident-engine.lock'))
    ob=ROOT/'state/incidents/pe7/observations.json'
    def fingerprints():return tuple(sha(q.read(x)) for x in (eng.path,ob,store.store_path))
    def admission_state():
        before=fingerprints()
        def read():
            return admission_lock(eng.incident_lock,'/tmp/hioc-incident-engine.lock',lambda:validate_state(strict_json(q.read(eng.path),limit=16777216,depth=24)))
        return retry_lock(read,lambda:fingerprints()==before)
    def state():
        before=fingerprints()
        def read():
            with eng.transaction():return eng.read()
        return retry_lock(read,lambda:fingerprints()==before)
    def disabled():
        need(sha(q.cron())==q.CRON_SHA and not os.path.lexists(q.CONFIG) and not os.path.lexists(OLD/'activation.json') and q.port_clear(),'DISABLED_SCOPE_DRIFT')
        need(sha(q.read(store.store_path))==ASSETS,'POLICY_DRIFT')
        for group in (record['installed'],record['protected']['dependencies']):
            need({k:fs.snapshot(k) for k in group}==group,'RUNTIME_DEPENDENCY_DRIFT')
    STAGE='RUNTIME_AND_PROFILE_BINDING'
    engine_path=ROOT/'pi4/bin/hioc-incident-engine-v2.py'
    m=module('pe75_exact_engine',read_live(engine_path,'b28b5ce968570617b359e9996830b4de96220da856873b014e30ff71238b2007'),'b28b5ce968570617b359e9996830b4de96220da856873b014e30ff71238b2007',engine_path)
    need(m.HIOC_HOME==ROOT and m.PI4_TOOLS_HOME==Path('/home/jazofv1/pi4-tools'),'ENGINE_ROOT_DRIFT')
    cp=ROOT/'pi4/bin/hioc-pe75-recurring-cycle.py'
    c=module('pe75_exact_source',read_live(cp,'0527297ddb0c8a823a5aa0d65adb245599e8eb3365b89ea0615571a79eab9f9a'),'0527297ddb0c8a823a5aa0d65adb245599e8eb3365b89ea0615571a79eab9f9a',cp)
    profiles=c.prepared(c.PREP/'engine.bounded.json',c.ENGINE_SHA)['policy_profiles']
    refs={digest(k):k for k in profiles};need(set(refs)=={TARGET,PEER},'ASSET_SCOPE')
    target=refs[TARGET];key=digest(['pe7_expected_availability',target])
    backend=c.prepared(c.PREP/'backend.bounded.json',c.BACKEND_SHA)
    need(len(backend['issuer_trusts'])==1 and backend['observation_trusts']==[] and backend['local_observation_trust']['enabled'] is True,'BACKEND_AUTHORITY')
    backend['issuer_trusts'][0]['enabled']=False
    source=c.prepared(c.PREP/'source.bounded.json',c.SOURCE_SHA);address=source['server_address']
    need(address==backend['bind_address']=='192.168.100.252' and c.private(Path(backend['profile_file']))==profiles,'SOURCE_SCOPE')
    configuration=m.cfg();transport=BoundedNotificationTransport(configuration,EVENT)
    q.CONTROL=CONTROL;c.CONTROL=CONTROL
    rows=[];start_events={};error=None;disconnected=False
    STAGE='DELIVERY_MUTEX'
    with prior.common_mutex(fs):
        STAGE='DISABLED_BASELINE'
        disabled()
        STAGE='PRIOR_NOTIFICATION_EVIDENCE'
        previous,prior_intent,reserved,findings=prior_evidence(q,p,ev)
        STAGE='INCIDENT_ADMISSION_GUARD'
        initial=admission_state();initial_hashes=fingerprints()
        STAGE='ASSET_ADMISSION_GUARD'
        def snapshot():
            current=store.load_store()
            need(store.durability_pair_confirmed(current),'POLICY_DURABILITY')
            return [(service._policy(current,k),v['updated_at']) for k,v in current['assets'].items()]
        def policy_snapshot():
            return admission_lock(store.lock_path,'/tmp/hioc-assets.lock',snapshot)
        policies=retry_lock(policy_snapshot,lambda:fingerprints()==initial_hashes)
        STAGE='PRIOR_STATE_RECONCILIATION'
        prior_rows=strict_json(q.read(ob),limit=262144,depth=6)['observations']
        stage=reconcile_engine(previous,initial,prior_rows,OBS,initial_hashes[1],reserved,prior_intent['epoch'],policies,profiles,TARGET,PEER)
        need(fingerprints()==initial_hashes,'ADMISSION_STATE_DRIFT')
        public(dict(result='PE75_PI3_RETRY_PREFLIGHT_READY',prior_stage=stage,prior_receipt_sha256=PRIOR_PI3,prior_protection_classifications=findings,old_events_cancelled=4,prior_new_events=0,cron_unchanged=True,recurring_activation=False,asset_or_incident_state_mutated=False))
        STAGE='WAIT_FOR_PI5'
        pause('Start PI5 v2 now. Only after PE75_HA_NOTIFICATION_RECEIVER_READY appears there, press Enter HERE. Ctrl+C closes without starting.')
        STAGE='POST_WAIT_BASELINE'
        disabled();need(fingerprints()==initial_hashes and admission_state()==initial,'WAIT_STATE_DRIFT')
        old=initial['outbox'];need(len(old)==4 and all(x['state']=='CANCELLED' and x['grant'] is None for x in old.values()),'OLD_EVENT_SCOPE')
        oldcase=initial['cases'][key];need(oldcase['lifecycle']=='resolved','CASE_NOT_RESOLVED')
        episode=oldcase['episode']+1;incident=digest([key,episode]);need(incident==prior_intent['incident_id'],'PRIOR_INCIDENT_DRIFT')
        epoch=uuid.uuid4().hex;epoch_admissible(initial,epoch)
        STAGE='CAPTURE_AND_SESSION_PREPARATION'
        before,values=q.capture(p,h,ev,fs,record)
        os.mkdir(CONTROL,0o700);q.fsync_dir(ROOT);q.directory();q.retain_capture('before',values)
        for name,raw in [('backend.json',q.canonical(backend)),('cycle.lock',b''),('engine.before',q.read(eng.path)),('intent.json',canonical(dict(receipt_sha256=RECEIPT,prior_failed_receipt_sha256=PRIOR_PI3,prior_stage=stage,incident_id=incident,epoch=epoch,maximum_rounds=6,maximum_requests=36,notification_kinds=['OUTAGE_STARTED','OUTAGE_RECOVERED'],scheduler_changes=False)))]:q.new(CONTROL/name,raw)
        # Only the foreground program may admit collection. No permanent gate.
        def source_guard():
            need(sha(q.cron())==q.CRON_SHA and not os.path.lexists(q.CONFIG) and not os.path.lexists(OLD/'activation.json'),'SCOPE_DRIFT')
            need(q.obj(CONTROL/'backend.json')==backend and c.prepared(c.PREP/'source.bounded.json',c.SOURCE_SHA)==source and sha(q.read(store.store_path))==ASSETS,'SOURCE_DRIFT')
            return address
        c.verify_config=source_guard
        STAGE='FINITE_SOURCE_SESSION'
        previous_start=None;failure_stage='RESTART_EPOCH'
        try:
            with c.cycle_lock(CONTROL/'cycle.lock') as fd:
                need(fd is not None,'OVERLAP')
                restart_before=fingerprints()
                def restart_engine():
                    with eng.transaction():eng.write(restart(eng.read()))
                retry_lock(restart_engine,lambda:fingerprints()==restart_before and not eng.uncertain)
                for i,(expected,evidence,kind) in enumerate([('AVAILABLE','POSITIVE',None),('DEGRADED','NEGATIVE',None),('DEGRADED','NEGATIVE',None),('OFFLINE','NEGATIVE','OUTAGE_STARTED'),('RECOVERING','POSITIVE',None),('AVAILABLE','POSITIVE','OUTAGE_RECOVERED')]):
                    if i==1:
                        disconnected=True;pause('Disconnect ONLY 192.168.100.115 (Wyze Regleta). Leave 192.168.100.247 and gateway connected. Press Enter when disconnected.')
                    if i==4:
                        pause('Restore 192.168.100.115 now; allow normal reconnection. Press Enter when connected.');disconnected=False
                    if previous_start is not None:time.sleep(max(0,previous_start+67-time.monotonic()))
                    failure_stage=f'ROUND_{i+1}_COLLECTION';disabled();previous_start=time.monotonic()
                    q.new(CONTROL/f'round-{i+1}.reserved',b'reserved')
                    ack=c.source_once(epoch,fd,address)
                    need(ack.get('result')=='ACK' and ack.get('epoch')==epoch and 0<ack.get('completed_requests',0)<=6,'SOURCE_ACK_REQUIRED')
                    samples=acknowledged_rows(strict_json(q.read(ob),limit=262144,depth=6),ack['batch_sha256'])
                    by={digest(x['asset_id']):x for x in samples}
                    need(set(by)=={TARGET,PEER} and by[TARGET]['evidence_kind']==evidence and by[PEER]['evidence_kind']=='POSITIVE' and all(x['source_epoch']==epoch and x['collection_status']=='SUCCESS' and x['completeness']=='COMPLETE' for x in samples),'ROUND_EVIDENCE')
                    event_id=digest([key,episode,kind]) if kind else None
                    published=[False]
                    def publish(projection):
                        published[0]=True
                        current=state();expected_events(old,current['outbox'],event_id,kind)
                        new=set(current['outbox'])-set(old)
                        need(new==set(start_events)|({event_id} if kind else set()),'UNEXPECTED_EVENT')
                        by_eval={digest(k):v['evaluation']['availability_state'] for k,v in current['evaluations'].items()}
                        need(by_eval=={TARGET:expected,PEER:'NOT_MONITORED'},'EXPECTED_STATE')
                        if kind:
                            item=current['outbox'][event_id];need(item['event']['incident_id']==incident and item['event']['asset_id_digest']==TARGET,'EVENT_IDENTITY')
                        with MqttClient(configuration,client_id='hioc-pe7-summary') as mqtt:mqtt.publish(SUMMARY,projection,retain=True)
                    failure_stage=f'ROUND_{i+1}_EVALUATION_OR_DISPATCH';evaluation_before=fingerprints()
                    def invoke():
                        at=now();need(all(timestamp(at)<timestamp(x['valid_until']) for x in samples),'FRESH_EVIDENCE_EXPIRED_DURING_LOCK_WAIT')
                        return m.run_availability_cycle(service,eng,profiles,samples,at,operator_enabled=lambda:kind is not None,transport=transport if kind else None,publisher=publish)
                    result=retry_lock(invoke,lambda:not published[0] and not eng.uncertain and fingerprints()==evaluation_before)
                    failure_stage=f'ROUND_{i+1}_READBACK'
                    current=state()
                    if kind:
                        need(result['outcomes']=={event_id:'TRANSPORT_ACCEPTED'},'BROKER_ACCEPTANCE_UNCONFIRMED')
                        start_events[event_id]=dict(kind=kind,event_sha256=sha(canonical(current['outbox'][event_id]['event'])))
                    else:need(result['outcomes']=={},'UNEXPECTED_DISPATCH')
                    row=dict(round=i+1,states=[expected,'NOT_MONITORED'],sample_ids=[by[k]['sample_id'] for k in (TARGET,PEER)],event_id=event_id,event_kind=kind,outcomes=result['outcomes'],engine_sha256=sha(q.read(eng.path)))
                    q.new(CONTROL/f'round-{i+1}.json',canonical(row));rows.append(row);public(row)
                final=state();need(len(start_events)==2 and final['cases'][key]['lifecycle']=='resolved' and all(final['outbox'][k]['state']=='TRANSPORT_ACCEPTED' for k in start_events),'RECOVERY_NOT_RESOLVED')
        except (Exception,KeyboardInterrupt) as exc:error=str(exc) if isinstance(exc,Stop) else type(exc).__name__
        finally:
            if disconnected:print('RESTORE 192.168.100.115 to its original powered condition now.',flush=True)
            disabled();after,values=q.capture(p,h,ev,fs,record);q.retain_capture('after',values)
            diff=p.compare(ev,before,after,None)
            for row in diff:row['allowed']=False
            report=dict(result='PE75_TWO_EVENTS_BROKER_ACCEPTED' if error is None else 'STOP_PE75_NOTIFICATION_REVIEW_REQUIRED',error=error,failure_stage=failure_stage if error else None,prior_failed_receipt_sha256=PRIOR_PI3,rounds=rows,event_ids=start_events,incident_id=incident,completed_rounds=len(rows),cron_unchanged=True,recurring_activation=False,automatic_retry=False,recipient_delivery_proven=False,before_capture_sha256=before.digest,after_capture_sha256=after.digest,differences=diff,protection_disposition='INDEPENDENT_REVIEW_REQUIRED')
            raw=canonical(report);q.new(CONTROL/'receipt.json',raw);public({k:v for k,v in report.items() if k not in ('rounds','differences')}|dict(receipt_sha256=sha(raw),difference_count=len(diff)))
    return 0 if error is None else 1

def interrupted(*_):raise KeyboardInterrupt
if __name__=='__main__':
    signal.signal(signal.SIGTERM,interrupted)
    try:
        need(sys.argv[1:]==['pi3'],'ROLE_USE_PI5_V2')
        raise SystemExit(pi3())
    except (Exception,KeyboardInterrupt) as exc:
        # Only fixed local evidence/guard names are disclosed; never credential paths.
        name=Path(exc.filename).name if isinstance(exc,FileNotFoundError) and exc.filename else None
        allowed={'receipt.json','before.json','after.json','intent.json','engine.before','observations.json','assets.json','pe7.json','hioc-assets.lock','hioc-incident-engine.lock','.pe73-delivery.lock','journal.json','backend.bounded.json','engine.bounded.json','source.bounded.json'}
        if name not in allowed and not (name and re.fullmatch(r'(before|after)\.part-[0-9]{2}',name)):name=None
        public(dict(result='STOP_PE75_NOTIFICATION_SESSION',error=str(exc) if isinstance(exc,Stop) else type(exc).__name__,stage=STAGE,missing_artifact=name,recurring_activation=False,automatic_retry=False))
        raise SystemExit(1)
