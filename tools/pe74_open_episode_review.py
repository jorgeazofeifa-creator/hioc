#!/usr/bin/env python3
"""Review retained native evidence and exercise identity faults in disposable storage.
No live network probes, policy edits, engine execution, or recurring activation.
"""
import hashlib,json,os,subprocess,sys,tempfile,types,uuid
from pathlib import Path
from datetime import datetime,timezone,timedelta

SOURCE=Path('/home/jazofv1/hioc-release-source')
RELEASE='346ba1595164b32dc87cfab6a94d01a8dff0d6e4'
RUNNER_SHA='1e4b280c642f66e6e59012996b78d8d7eb0c40155c27f9abbebcfc4993d49918'
RECEIPT='a46d6772d55a12582d21e75e943b2286941e9abdb61906f639457b5470587fa5'
STORE='3cda0989306aeb8ef4534b16abb72fee8940c17e5eaf41e16e2c2f6c1a41b6b0'
ENGINE='2ffc04f201508213c15591f491827eed634a535c96d846f164e80f5f8b4aab13'
OBS='3dc320a68e31fcc737abcdc9c7b0a194172dc6911b48a51f996525b79b18f980'
INCIDENT='b6553f8d124dc870aaa391f4ef7108eef91d38b2fc4ac553a54addb06fe155da'
class Stop(ValueError):pass
def need(x,c):
    if not x:raise Stop(c)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def module():
    name='tools/pe74_open_episode_session.py';raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',RELEASE+':'+name],cwd=SOURCE,timeout=20)
    need(sha(raw)==RUNNER_SHA,'RUNNER_DRIFT');m=types.ModuleType('open_episode');m.__file__=str(SOURCE/name);sys.modules[m.__name__]=m;exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def identity_fixture():
    from hioc import assets
    from hioc.inventory import stable_device_id
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import PolicyError,digest,time_text
    from hioc.availability import evaluate
    from hioc.availability_incidents import empty_state,apply_evaluation
    from hioc.availability_network import Binding,Snapshot,SOURCE as SOURCE_ID
    # Use only documentation-range addresses and locally administered test MACs.
    mac='02:00:00:00:00:02';key=stable_device_id({'mac':mac});peer_mac='02:00:00:00:00:03';peer=stable_device_id({'mac':peer_mac})
    clock=datetime(2026,1,1,tzinfo=timezone.utc);when=lambda sec:time_text(clock+timedelta(seconds=sec))
    def snap(ip):return Snapshot(uuid.uuid4().hex,'test0','192.0.2.4','02:00:00:00:00:04',
         Binding('192.0.2.1','02:00:00:00:00:01',None),(Binding(ip,mac,key),Binding('192.0.2.3',peer_mac,peer)))
    old_profile=snap('192.0.2.2').profile();new_profile=snap('192.0.2.22').profile()
    need(old_profile!=new_profile,'SOURCE_MAPPING_NOT_CHANGED')
    with tempfile.TemporaryDirectory(prefix='hioc-identity-',dir=Path.home()) as d:
        root=Path(d);st=PolicyStore(root,lock_path=root/'asset.lock');st.ensure_directories();st.timestamp=lambda:when(0)
        svc=PolicyService(st)
        def inventory(rows):
            value=dict(schema_version='1.0',updated=when(0),devices=rows,services=[],topology={},dependencies={},summary={})
            st.inventory_path.write_bytes(canonical(value));st.inventory_path.chmod(0o600)
        first=dict(id=key,mac=mac,ip='192.0.2.2');other=dict(id=peer,mac=peer_mac,ip='192.0.2.3')
        inventory([first,other]);need(svc.attachment(key)=='strong','FIXTURE_STRONG')
        raw=assets.serialize_store(dict(schema_version='1.0',updated_at=when(0),asset_count=0,assets={}))
        st.store_path.write_bytes(raw);st.store_path.chmod(0o600);svc.migrate(sha(raw),writers_stopped=True)
        def mutate(operation,k,enabled):
            v=st.load_store();row=v['assets'].get(k)
            return svc.mutate_policy(operation,dict(asset_id=k,store_epoch=v['store_epoch'],expected_store_revision=v['store_revision'],
                 expected_revision=row['revision'] if row else None,operation_id=uuid.uuid4().hex,fields={'expected_availability':enabled}),
                 'fixture','fixture',lambda:True)
        mutate('create',key,True);baseline=st.read_bytes(st.store_path);policy=svc.get_policy(key)['policy']
        def rows(profile,sec,kind):
            definition=profile['source_definitions'][SOURCE_ID]
            return [dict(schema_version='1.0',source_id=SOURCE_ID,source_kind='network',asset_id=key,device_id=key,
             source_epoch='1a1416eefec8448a898fdb27a8409a43',sample_id=digest([sec,kind]),observed_at=when(sec),collected_at=when(sec),
             collection_status='SUCCESS',completeness='COMPLETE',evidence_kind=kind,scope='DEVICE',
             authority_ref=digest([SOURCE_ID,definition['mapping_revision'],definition['mapping_sha256']]),
             valid_until=when(sec+90),reason_code='MATCHING_ARP_OR_ICMP' if kind=='POSITIVE' else 'CONTROLLED_DUAL_NONRESPONSE',source_sha256=digest([sec,kind]))]
        old=rows(old_profile,0,'POSITIVE')
        healthy=evaluate(policy,'strong',old_profile,old,None,when(0))
        need(healthy['availability_state']=='AVAILABLE','FIXTURE_BASELINE')
        moved=dict(first,ip='192.0.2.22');inventory([moved,other])
        need(svc.get_policy(key)['policy']==policy and st.read_bytes(st.store_path)==baseline,'T12_POLICY_IDENTITY_CHANGED')
        # A changed address is not authorization to reuse the old source mapping.
        changed=evaluate(policy,'strong',new_profile,old,healthy['state'],when(1))
        need(changed['availability_state']=='UNKNOWN','T12_OLD_MAPPING_ACCEPTED')
        # Establish an open case with the requalified *synthetic* mapping only.
        state=empty_state();prior=None
        for sec in (2,62,122):
            e=evaluate(policy,'strong',new_profile,rows(new_profile,sec,'NEGATIVE'),prior,when(sec))
            prior=e['state'];state=apply_evaluation(state,policy,e)
        case_key=digest(['pe7_expected_availability',key]);case=state['cases'][case_key]
        need(case['lifecycle']=='active','FIXTURE_OPEN_CASE')
        for devices,attachment,unsafe_new in [([moved,dict(other,mac=mac)],'conflicted',peer),([dict(moved,mac='02:00:00:00:00:09'),other],'conflicted','dev_ffffffffffffffff'),([other],'orphan','dev_ffffffffffffffff')]:
            inventory(devices);p=svc.get_policy(key)['policy'];need(p['attachment']==attachment and p['expected_availability'] is True,'T13_ATTACHMENT')
            for operation,target in [('update',key),('create',unsafe_new)]:
                try:mutate(operation,target,True)
                except PolicyError as error:need(error.code=='IDENTITY_UNSAFE','T13_DENIAL_CODE')
                else:raise Stop('T13_UNSAFE_WRITE')
            need(st.read_bytes(st.store_path)==baseline,'T13_WRITE_DRIFT')
            result=evaluate(p,attachment,new_profile,rows(new_profile,123,'POSITIVE'),prior,when(123),case_open=True)
            need(result['availability_state']=='UNKNOWN' and result['reason_code']=='UNKNOWN_IDENTITY' and result['state']['positive_count']==prior['positive_count'] and result['state']['negative_count']==prior['negative_count'],'T13_UNSAFE_EVALUATION')
            held=apply_evaluation(state,p,result)
            need(held['cases'][case_key]['incident_id']==case['incident_id'] and held['cases'][case_key]['lifecycle']=='active' and held['outbox']==state['outbox'],'T13_INCIDENT_DRIFT')
        mutate('update',key,False);need(svc.get_policy(key)['policy']['expected_availability'] is False and st.load_store()['asset_count']==1,'T13_EXPLICIT_OFF_DENIED')
    return dict(T12='NATIVE_ISOLATED_PASS',T13='NATIVE_ISOLATED_PASS',live_address_change=False,live_identity_fault=False,live_probes=0)

def validate_receipt(value):
    need(value['result']=='OPEN_EPISODE_NATIVE_PASS' and value['error'] is None and value['store_revision']==17
         and value['store_sha256']==STORE and value['engine_sha256']==ENGINE and value['observation_sha256']==OBS
         and len(value['steps'])==4 and len(value['rounds'])==6 and len(value['differences'])==28
         and [s['store_revision'] for s in value['steps']]==[14,15,16,17]
         and [r['kind'] for r in value['rounds']]==['NEGATIVE']*3+['POSITIVE']*3
         and [r['number'] for r in value['rounds']]==list(range(1,7))
         and len({x for r in value['rounds'] for x in r['sample_ids']})==12
         and all(value[k] is False for k in ('recurring_activation','notifications_dispatched','listener_active','automatic_retry'))
         and value['historical_p_gap_preserved'] is True and value['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED'
         and len(value['test_outbox'])==4 and all(x['state']=='CANCELLED' and x['grant_present'] is False for x in value['test_outbox'])
         and value['conflict']['code']=='REVISION_CONFLICT','RECEIPT_SCOPE')

def main():
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    o=module();m=o.module('pe74_v5',o.V5,'tools/pe74_policy_transition_session_v5.py',o.V5_SHA)
    q=o.module('pe74_source_v3',o.V3,'tools/pe74_source_evaluation_session_v3.py',o.V3_SHA)
    delta=o.module('resume_delivery',o.DELIVERY,'tools/pe74_resume_delivery.py',o.DELIVERY_SHA)
    r=q.reviewer();v=r.module();review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous();t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import digest,strict_json,timestamp
    from hioc.availability_incidents import validate_state
    from hioc.availability_local_source import TARGET,PEER,validate_batch
    d=p.source_module(t.DELIVERY,'tools/pe74_source_delivery.py',t.DELIVERY_SHA)
    primitive,payload=d.source_gate();controller=d.Delivery(primitive.NativeFS(p.HOME),payload);record=controller.load()
    need(controller.receipt(record)['journal_sha256']==delta.OLD_JOURNAL,'PREDECESSOR_JOURNAL_DRIFT')
    raw=controller.fs.read(delta.TX+'/journal.json');need(sha(raw)==o.JOURNAL,'DELIVERY_DRIFT');jr=json.loads(raw)
    expected={**jr['before'],**jr['installed']}
    def runtime():
        need(controller.snapshot()==expected and controller.dependency_snapshot()==record['before']['dependencies']
             and controller.observe()==record['before']['scheduler'] and not os.path.lexists(p.HOME/'config/pe7_availability.json'),'RUNTIME_DRIFT')
    runtime()
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    for n,h in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==h,'PREPARED_CONFIG_DRIFT')
    def saved(label):return json.loads(t.read(evidence,o.PREFIX+label+'.json'))
    raw=p.read_capture(t,evidence,o.PREFIX+'receipt');need(sha(raw)==RECEIPT,'RECEIPT_DRIFT');receipt=json.loads(raw);validate_receipt(receipt)
    store=PolicyStore(p.HOME);svc=PolicyService(store);engine=p.HOME/p.ENGINE;obs=p.HOME/p.OBS/'observations.json'
    def hashes():return [sha(store.read_bytes(x)) for x in (store.store_path,engine,obs)]
    need(hashes()==[STORE,ENGINE,OBS],'FINAL_BYTES_DRIFT')
    current=store.load_store();need(store.durability_pair_confirmed(current),'DURABILITY_NOT_CONFIRMED')
    ids={digest(k):k for k in current['assets']};need(set(ids)=={TARGET,PEER},'COHORT_DRIFT');ids=[ids[TARGET],ids[PEER]]
    need([current['assets'][k]['revision'] for k in ids]==[9,7] and [current['assets'][k]['expected_availability'] for k in ids]==[True,False] and all(svc.attachment(k)=='strong' for k in ids),'POLICY_SCOPE')
    state=validate_state(strict_json(store.read_bytes(engine),limit=16777216,depth=24))
    key=digest(['pe7_expected_availability',ids[0]]);case=state['cases'][key]
    need(case['episode']==2 and case['incident_id']==INCIDENT and case['lifecycle']=='resolved' and case['suppression_reason'] is None
         and [state['evaluations'][k]['policy_revision'] for k in ids]==[9,7]
         and [state['evaluations'][k]['evaluation']['availability_state'] for k in ids]==['STALE','NOT_MONITORED']
         and sorted((k,x['state'],x['grant'] is not None) for k,x in state['outbox'].items())==sorted((x['event_id'],x['state'],x['grant_present']) for x in receipt['test_outbox']),'FINAL_ENGINE_DRIFT')
    prior_engine=t.read(evidence,o.PREFIX+'engine-before.json');need(sha(prior_engine)==o.ENGINE,'ORIGINAL_EPISODE_PREIMAGE_DRIFT')
    old=validate_state(json.loads(prior_engine));need(old['cases'][key]['episode']==1 and set(old['outbox'])<set(state['outbox']),'HISTORICAL_EPISODE_DRIFT')
    for n,row in enumerate(receipt['rounds'],1):need(saved('source-'+str(n))==row,'SOURCE_RECEIPT_DRIFT')
    rows=strict_json(store.read_bytes(obs),limit=262144,depth=6)['observations'];validate_batch(rows)
    need({x['sample_id'] for x in rows}==set(receipt['rounds'][-1]['sample_ids']),'FINAL_SAMPLE_DRIFT')
    for label,availability,lifecycle,count,reason in [('T06','NOT_MONITORED','active',0,'OPERATOR_DISABLED'),('off-positive','NOT_MONITORED','active',0,'OPERATOR_DISABLED'),('T07-old','UNKNOWN','active',0,'SOURCE_OUT_OF_ORDER'),('T07-first','RECOVERING','recovering',1,'RECOVERY_PENDING'),('T07-second','AVAILABLE','resolved',2,'QUALIFIED_POSITIVE'),('retired','NOT_MONITORED','resolved',0,'OPERATOR_DISABLED'),('restored','STALE','resolved',0,'SOURCE_STALE')]:
        x=saved(label);need(x['states']==[availability,'NOT_MONITORED'] and x['incident_id']==INCIDENT and x['lifecycle']==lifecycle and x['positive_count']==count and x['reason']==reason,'TRANSITION_EVIDENCE_DRIFT')
    need(saved('restored')['engine_sha256']==ENGINE and saved('T14')['conflict']==receipt['conflict']==saved('conflict'),'CONFLICT_OR_FINAL_RESULT_DRIFT')
    a,b=(r.capture(p,t,ev,evidence,o.PREFIX+label,receipt[label]) for label in ('before','after'))
    backups=r.new_backups(p,store,a,b);need(len(backups)==4,'BACKUP_SET')
    chain={}
    for f in backups:
        need(r.fingerprint(f)==b._objects[('historical_journals',str(f))].fp,'BACKUP_METADATA_DRIFT')
        val,raw=store.load_backup(f.name);rev=val['store_revision'];need(rev not in chain,'BACKUP_DUPLICATE');chain[rev]=(val,sha(raw),f)
    need(set(chain)=={13,14,15,16} and chain[13][1]==o.STORE,'BACKUP_CHAIN')
    chain[17]=(current,STORE,None)
    cfg=json.loads(t.read(files,'backend.bounded.json'));trust=cfg['issuer_trusts'][0];actor=next(iter(trust['actors']))
    for n,enabled in zip(range(13,17),(False,True,False,True)):
        prior,prior_sha,f=chain[n];gate=saved('step-'+str(n));need(gate==dict(asset_id=ids[0],store_epoch=prior['store_epoch'],expected_store_revision=n,expected_revision=prior['assets'][ids[0]]['revision'],fields=m.fields(enabled)),'GATE_DRIFT')
        entry=m.verified_transition(store,prior,chain[n+1][0],gate,{f},digest(trust['issuer']),digest(actor),prior_sha)
        need(entry==saved('save-'+str(n))==receipt['steps'][n-13],'AUTHENTICATED_COMMIT_CHAIN_DRIFT')
    need(receipt['conflict']['gate_ref']==digest(saved('step-15')),'CONFLICT_GATE_DRIFT')
    migration=json.loads(t.read(evidence,'continuation-receipt.json'))['migration'];backup=store.backup_dir/migration['backup_name']
    diff=p.compare(ev,a,b,backup);keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
    owned|={('historical_journals',str(f)) for f in backups|{store.backup_dir}}
    owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
    findings=[]
    for row in diff:
        k=keys[row['object_sha256']];row.update(allowed=False,session_candidate=k in owned)
        x,y=a._objects.get(k),b._objects.get(k);safe=r.safe_metadata(x,y,k in owned)
        if safe and k in owned:
            lo=review.ns(receipt['before']['started_at']);hi=review.ns(receipt['after']['ended_at'])
            safe=all(lo<=y.fp[j]<=hi for j in (7,8) if x is None or x.fp is None or x.fp[j]!=y.fp[j])
        label,_,writer,_=ev._authority(k,'UNRESOLVED_'+row['object_sha256'][:12])
        findings.append(dict(object_sha256=row['object_sha256'],category=k[0],artifact=label,declared_writer=writer,disposition='SCOPED_CANDIDATE_METADATA_CORROBORATED' if safe and k in owned else 'UNADJUDICATED'))
    need(canonical(diff)==canonical(receipt['differences']),'PROTECTION_CAPTURE_DRIFT')
    fixture=identity_fixture();runtime();need(hashes()==[STORE,ENGINE,OBS],'FINAL_READBACK_DRIFT')
    return dict(result='OPEN_EPISODE_READ_ONLY_REVIEW_PASS',receipt_sha256=RECEIPT,verified_updates=4,verified_rounds=6,store_revision=17,
        T06='NATIVE_PASS',T07='NATIVE_PASS',T14='NATIVE_BACKEND_PASS',identity_fixture=fixture,
        scoped_candidate_metadata_corroborated=sum(f['disposition'].startswith('SCOPED') for f in findings),unadjudicated_count=sum(f['disposition']=='UNADJUDICATED' for f in findings),findings=findings,
        historical_migration_gap_preserved=True,protected_acceptance=False,pe74_acceptance=False,production_mutated=False,recurring_activation=False)
if __name__=='__main__':
    try:print(canonical(main()).decode(),flush=True)
    except Exception as e:print(canonical(dict(result='STOP_OPEN_EPISODE_REVIEW',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False)).decode(),flush=True);raise SystemExit(1)
