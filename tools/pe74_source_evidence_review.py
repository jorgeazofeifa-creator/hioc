#!/usr/bin/env python3
"""Read-only independent review of actual bounded outage and recovery evidence.
No listener, probes, evaluator, policy or outbox write, or HA access.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
PARENT='fd7980d30ec1c8795844e4ba417cc21cecbd5261'
RUNNER='tools/pe74_source_recovery_session.py'
RUNNER_SHA='8aecfde9ec2870114579f747846aada3a8fd6a4ebfd240703aec1b46313df587'
RECOVERY='28c7c18fb4022c2c61bdc97d5ab3a3c1901a097fe161f725ebdf657a07c4053a'
ENGINE='35ea822166a11ced06f018a74ad2e5f570c1d405a7f1b7b7d3fed61e1704439b'
OBSERVATIONS='49ccfb9f8b3a2571071ceabd5d7851c4672b2a01e2ed7f5f16a762fdae388a82'
RECOVERED='5e3279963e9399b3f841ceaaf42e36465fd6f407117c64b78d576cc3a2bd11e2'
STAGE='ENTRY'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()

def module():
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',PARENT+':'+RUNNER],cwd=SOURCE,timeout=20)
    need(sha(raw)==RUNNER_SHA,'RECOVERY_RUNNER_DRIFT')
    m=types.ModuleType('pe74_reviewed_recovery');m.__file__=str(SOURCE/RUNNER);sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def success_chain(q,old,new,final_store):
    from hioc.availability_contract import timestamp
    need(new['result']=='BOUNDED_RETAINED_OUTAGE_RECOVERY_PASS' and new['error'] is None
        and new['source_diagnostic'] is None and new['completed_rounds']==6
        and new['retained_outage_rounds']==4 and new['completed_recovery_rounds']==2
        and new['previous_source_stop_sha256']==q.PRIOR_RECEIPT and new['previous_v2_stop_sha256']==q.V2_RECEIPT
        and new['previous_v3_stop_sha256']==q.V3_RECEIPT and new['policy_store_sha256']==final_store
        and new['test_outbox_review_required'] is True
        and all(new[k] is False for k in ('listener_active','notifications_dispatched','publication_attempted','recurring_activation','automatic_retry')),
        'RECOVERY_RESULT_DRIFT')
    expected=[dict(event_id=RECOVERED,event_kind='OUTAGE_RECOVERED',state='PENDING_AUTHORIZATION'),
              dict(event_id=q.OUTAGE_EVENT,event_kind='OUTAGE_STARTED',state='PENDING_AUTHORIZATION')]
    need(new['test_outbox']==sorted(expected,key=lambda x:x['event_id']),'RECOVERY_OUTBOX_DRIFT')
    rounds=old+new['rounds']
    need(len(rounds)==6 and [x['number'] for x in rounds]==list(range(1,7))
        and [x['stage'] for x in rounds]==[x[0] for x in q.PLAN]
        and [x['states'] for x in rounds]==[[x[2],'NOT_MONITORED'] for x in q.PLAN]
        and [x['lifecycle'] for x in rounds]==[x[3] for x in q.PLAN]
        and [x['incident_id'] for x in rounds]==[None]+[q.INCIDENT]*5
        and all(x['applied_revisions']==[1,1] for x in rounds)
        and [x['target_counts'] for x in rounds]==[dict(negative_count=n,positive_count=p) for n,p in ((0,1),(1,0),(2,0),(3,0),(0,1),(0,2))]
        and rounds[-1]['engine_sha256']==ENGINE and rounds[-1]['observation_store_sha256']==OBSERVATIONS
        and rounds[-1]['queued_test_events']==['OUTAGE_RECOVERED','OUTAGE_STARTED'],'RECOVERY_ROUND_CHAIN_DRIFT')
    samples=[s for row in rounds for s in row['sample_ids']]
    need(len(samples)==len(set(samples))==12,'SAMPLE_REUSE')
    observed=[timestamp(row['observed_at']) for row in rounds]
    evaluated=[timestamp(row['evaluated_at']) for row in rounds]
    need(all(a<b for a,b in zip(observed,observed[1:]))
         and all(a<=b for a,b in zip(observed,evaluated))
         and all(60<=(observed[n]-observed[n-1]).total_seconds()<=75 for n in (2,3,5)),
         'ROUND_CHRONOLOGY_DRIFT')
    return rounds,expected

def inspect_final(q,state,rows,ids,last,expected_events):
    from hioc.availability_contract import digest,timestamp
    from hioc.availability_local_source import validate_batch
    validate_batch(rows)
    need(set(state['evaluations'])==set(ids) and state['legacy_active'] is None,'FINAL_EVALUATION_SCOPE')
    target,peer=ids
    key=digest(['pe7_expected_availability',target])
    need(set(state['cases'])=={key},'FINAL_CASE_SCOPE')
    case=state['cases'][key]
    need(case['incident_id']==q.INCIDENT and case['episode']==1 and case['lifecycle']=='resolved'
        and case['availability_state']=='AVAILABLE' and case['resolved_at']==last['evaluated_at']
        and case['policy_revision']==1 and case['severity']=='warning' and case['suppression_reason'] is None
        and set(case['events'])=={x['event_id'] for x in expected_events},'FINAL_CASE_DRIFT')
    ordered=[next(x for x in rows if x['asset_id']==k) for k in ids]
    need(digest(ordered)==last['source_receipt_sha256'] and [x['sample_id'] for x in ordered]==last['sample_ids']
        and [x['evidence_kind'] for x in ordered]==['POSITIVE','POSITIVE']
        and all(x['observed_at']==last['observed_at'] for x in ordered),'FINAL_OBSERVATION_DRIFT')
    target_snapshot=state['evaluations'][target];peer_snapshot=state['evaluations'][peer]
    need(target_snapshot['machine']['positive_count']==2 and target_snapshot['machine']['negative_count']==0
        and target_snapshot['evaluation']['availability_state']=='AVAILABLE'
        and target_snapshot['evaluation']['evaluated_at']==last['evaluated_at']
        and peer_snapshot['evaluation']['availability_state']=='NOT_MONITORED'
        and peer_snapshot['observations']==[] and all(state['evaluations'][k]['policy_revision']==1 for k in ids)
        and case['machine']==target_snapshot['machine'],'FINAL_EVALUATION_DRIFT')
    need(set(state['outbox'])=={x['event_id'] for x in expected_events},'FINAL_OUTBOX_SCOPE')
    now=timestamp(q.now())
    events=[]
    for entry in expected_events:
        e=state['outbox'][entry['event_id']]
        need(e['state']=='PENDING_AUTHORIZATION' and e['grant'] is None
            and e['asset_id']==target and e['event']['incident_id']==q.INCIDENT
            and e['event']['event_kind']==entry['event_kind'] and e['policy_revision']==1,'FINAL_OUTBOX_DRIFT')
        events.append(entry|dict(grant_present=False,evidence_expired=now>=timestamp(e['evidence_valid_until'])))
    return events

def review_diff(q,r,p,ev,review,t,evidence,backup,prefix,receipt,count,nominated):
    need(review.ns(receipt['before']['started_at'])<=review.ns(receipt['before']['ended_at'])
        <=review.ns(receipt['after']['started_at'])<=review.ns(receipt['after']['ended_at']),'CAPTURE_ORDER')
    a,b=(r.capture(p,t,ev,evidence,prefix+label,receipt[label]) for label in ('before','after'))
    diff=p.compare(ev,a,b,backup)
    paths={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    engine=p.HOME/p.ENGINE;obs=p.HOME/p.OBS/'observations.json'
    owned={('producer_state',str(x)) for x in (engine,obs,obs.parent,engine.parent)}
    owned.add(('locks','/tmp/hioc-pe7-observations.lock'))
    for row in diff:
        row['allowed']=False;row['session_candidate']=paths[row['object_sha256']] in owned
    need(canonical(diff)==canonical(receipt['differences']) and len(diff)==count
        and sum(x['session_candidate'] for x in diff)==nominated,'RETAINED_DIFFERENCE_DRIFT')
    findings=[]
    for row in diff:
        key=paths[row['object_sha256']];old=a._objects.get(key);new=b._objects.get(key)
        artifact,_,writer,_=ev._authority(key,'UNRESOLVED_'+row['object_sha256'][:12])
        if key in owned:
            artifact={str(engine):'PE7_ENGINE',str(obs):'PE7_OBSERVATIONS',str(obs.parent):'PE7_OBSERVATION_DIRECTORY',
                      str(engine.parent):'INCIDENT_DIRECTORY','/tmp/hioc-pe7-observations.lock':'PE7_OBSERVATION_LOCK'}[key[1]]
            safe=r.safe_metadata(old,new,True)
            # Only changed mtime/ctime must be in the prospectively captured interval.
            if safe:
                lo=review.ns(receipt['before']['started_at']);hi=review.ns(receipt['after']['ended_at'])
                safe=all(lo<=new.fp[j]<=hi for j in (7,8) if old is None or old.fp is None or old.fp[j]!=new.fp[j])
            disposition='SCOPED_CANDIDATE_METADATA_CORROBORATED' if safe else 'SCOPED_CANDIDATE_REVIEW_REQUIRED'
        else:
            disposition='UNADJUDICATED_METADATA_COMPATIBLE' if key[0] in ('producer_state','locks') and r.safe_metadata(old,new) else 'UNADJUDICATED_REVIEW_REQUIRED'
        findings.append(dict(category=key[0],artifact=artifact,declared_writer=writer,
            object_sha256=row['object_sha256'],disposition=disposition))
    return findings,b

def main():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='RUNTIME_AND_RETAINED_RECEIPTS'
    q=module();r=q.reviewer();v=r.module()
    review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import digest,strict_json
    from hioc.availability_incidents import validate_state
    from hioc.availability_local_source import TARGET,PEER
    _,controller,record=cont.delivery_identity(p,t)
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    for n,expected in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==expected,'PREPARED_CONFIGURATION_DRIFT')
    profiles=t.profile_assessment();need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    ids={digest(k):k for k in profiles};need(set(ids)=={TARGET,PEER},'COHORT_DRIFT')
    ids=[ids[TARGET],ids[PEER]]
    store=PolicyStore(p.HOME);service=PolicyService(store)
    policy=store.load_store()
    need(policy['store_revision']==3 and policy['asset_count']==2 and set(policy['assets'])==set(ids)
        and sha(store.read_bytes(store.store_path))==r.FINAL_STORE and store.durability_pair_confirmed(policy),'FINAL_POLICY_DRIFT')
    for key,expected in zip(ids,(True,False)):
        row=policy['assets'][key]
        need(row['revision']==1 and row['expected_availability'] is expected and row['infrastructure_device'] is False
            and row['infrastructure_type'] is None and service.attachment(key)=='strong','FINAL_POLICY_SCOPE')
    need(not os.path.lexists(p.HOME/'config/pe7_availability.json'),'OPERATIVE_CONFIG_UNEXPECTED')
    previous=p.read_capture(t,evidence,'operator-session-v3-receipt')
    need(sha(previous)==r.SESSIONS['v3'][0] and json.loads(previous)['creation_receipts']==r.CREATIONS,'CREATION_RECEIPT_DRIFT')
    migration_raw=t.read(evidence,'continuation-receipt.json');need(sha(migration_raw)==review.RECEIPT,'MIGRATION_RECEIPT_DRIFT')
    migration=json.loads(migration_raw)['migration'];backup=store.backup_dir/migration['backup_name']
    sessions=[]
    for prefix,expected,count,nominated in ((q.PRIOR_PREFIX,q.PRIOR_RECEIPT,5,0),(q.V2_PREFIX,q.V2_RECEIPT,1,0),
        (q.V3_PREFIX,q.V3_RECEIPT,14,5),(q.PREFIX,RECOVERY,11,5)):
        raw=p.read_capture(t,evidence,prefix+'receipt');value=json.loads(raw)
        need(sha(raw)==expected and canonical(value)==raw,'SESSION_RECEIPT_DRIFT')
        sessions.append((prefix,expected,count,nominated,value))
    old=q.validate_retained(sessions[2][-1],r.FINAL_STORE)
    rounds,expected_events=success_chain(q,old,sessions[3][-1],r.FINAL_STORE)
    for row in rounds:
        prefix=q.V3_PREFIX if row['number']<=4 else q.PREFIX
        need(t.read(evidence,prefix+f"round-{row['number']}.json")==canonical(row),'ROUND_FILE_DRIFT')
    STAGE='PROTECTED_DIFFERENCE_REVIEW'
    report=[];last_capture=None
    for prefix,expected,count,nominated,value in sessions:
        findings,last_capture=review_diff(q,r,p,ev,review,t,evidence,backup,prefix,value,count,nominated)
        report.append(dict(receipt_sha256=expected,difference_count=count,findings=findings))
    STAGE='FINAL_NATIVE_STATE_AND_TEST_OUTBOX'
    engine=p.HOME/p.ENGINE;obs=p.HOME/p.OBS/'observations.json'
    engine_raw=store.read_bytes(engine);obs_raw=store.read_bytes(obs)
    need(sha(engine_raw)==ENGINE and sha(obs_raw)==OBSERVATIONS,'FINAL_NATIVE_STATE_DRIFT')
    state=validate_state(strict_json(engine_raw,limit=16777216,depth=24))
    obs_value=strict_json(obs_raw,limit=262144,depth=6)
    need(set(obs_value)=={'schema_version','observations'} and obs_value['schema_version']=='1.0' and len(obs_value['observations'])==2,'FINAL_OBSERVATIONS_SCOPE')
    events=inspect_final(q,state,obs_value['observations'],ids,rounds[-1],expected_events)
    for path in (engine,obs):
        need(r.fingerprint(path)==last_capture._objects[('producer_state',str(path))].fp,'FINAL_NATIVE_METADATA_DRIFT')
    need(sha(store.read_bytes(engine))==ENGINE and sha(store.read_bytes(obs))==OBSERVATIONS
        and sha(store.read_bytes(store.store_path))==r.FINAL_STORE,'FINAL_READBACK_DRIFT')
    need(not subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10).strip(),'LISTENER_ACTIVE')
    for pattern in ('[h]ioc-submit-targeted-network.py','[h]ioc-availability-adapter.py'):
        proc=subprocess.run(['/usr/bin/pgrep','-f',pattern],capture_output=True,timeout=10)
        need(proc.returncode==1 and not proc.stdout,'SOURCE_OR_ADAPTER_ACTIVE')
    need(controller.observe()==record['before']['scheduler'],'SCHEDULER_DRIFT')
    findings=[f for session in report for f in session['findings']]
    return dict(result='SOURCE_RECOVERY_AND_TEST_OUTBOX_READ_ONLY_REVIEWED',functional_rounds_verified=6,
        incident_ref=q.INCIDENT,incident_lifecycle='resolved',policy_store_sha256=r.FINAL_STORE,
        engine_sha256=ENGINE,observation_store_sha256=OBSERVATIONS,test_outbox=events,
        test_outbox_retired=False,test_outbox_activation_block=True,
        session_reviews=report,scoped_candidate_metadata_corroborated=sum(f['disposition']=='SCOPED_CANDIDATE_METADATA_CORROBORATED' for f in findings),
        unadjudicated_count=sum(f['disposition']!='SCOPED_CANDIDATE_METADATA_CORROBORATED' for f in findings),
        historical_migration_p_gap_preserved=True,protected_acceptance=False,pe74_acceptance=False,
        production_mutated=False,observation_submitted=False,evaluation_run=False,notifications_dispatched=False,recurring_activation=False)

if __name__=='__main__':
    try:result=main()
    except Exception as e:result=dict(result='STOP_SOURCE_READ_ONLY_REVIEW',stage=STAGE,error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)
    print(canonical(result).decode(),flush=True)
