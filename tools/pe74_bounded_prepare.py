#!/usr/bin/env python3
"""PE-7.4 exact empty-store migration + finite-session preparation.

Reuses existing Asset/incident writer and historical protected capture primitives.
No Asset creation/edit, listener, collector, evaluation, HA write, MQTT or cron.
Private evidence only; no automatic retry/rollback after a partial operation.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

HOME=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
PRIVATE=HOME/'hioc_pe74_targeted_v1'
EVIDENCE=PRIVATE/'bounded-preparation'
BASE='eb53456f0a2b7f57436e9f820d04b767cffda032'
TRUST_COMMIT='e28fb26befbd43c232135a1c3b2713c4f429bc35'
TRUST_SHA='02f4ae316324fcb07206c4b32ea58d383bad9d24116f34461a5762552175e167'
TRUST_HASHES={
 'backend.disabled.json':'2ef34c3ba82f4434362b08e9e46aa8d5ceac627b159ff6373ac9ed0ea5908347',
 'source.disabled.json':'93c0cd95f37bb9f7bb812941d03253ddeba9c14a8ea786ef8334e41c530da5ce',
 'source-chain.pem':'7e71179c82dd400bdceb36fa09b30aa0ee622324cb7f33aed83946ed7aa1c1e0'}
AUTH='PE74_BOUNDED_MIGRATION_PREPARATION_APPROVED'
CAPTURE_TOOL='tools/pe6_hostname_acceptance.py'
CAPTURE_SHA='a71842ce745590e3dac11ca0b0e60367f6c40d1d89b89b0b30518bb0a12d8c61'
EVIDENCE_TOOL='tools/pe6_protected_state_evidence.py'
EVIDENCE_SHA='7155d0f490ebffdc4c94cf2974bda7b9ae4a3e01cb94c3571ae01921a6bb9c4d'
STORE='state/inventory/assets.json'
STATUS='state/inventory/assets_status.json'
MARKER='state/inventory/assets_transaction_status.json'
ENGINE='state/incidents/pe7.json'
OBS='state/incidents/pe7'
ASSET_LOCK='/tmp/hioc-assets.lock'
INCIDENT_LOCK='/tmp/hioc-incident-engine.lock'
CONFIG_NAMES=('backend.bounded.json','source.bounded.json','engine.bounded.json')
MAX_CAPTURE=16777216
STAGE='ENTRY'


class Stop(ValueError):pass


def need(value,code):
    if not value:raise Stop(code)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def source_module(commit,path,expected):
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',commit+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==expected,'SOURCE_MODULE_IDENTITY')
    m=types.ModuleType('pe74_'+Path(path).stem);m.__file__=str(SOURCE/path)
    sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__)
    return m


def safe_lock(path):
    p=Path(path)
    if not os.path.lexists(p):return
    s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode) in (0o600,0o644),'LOCK_IDENTITY_UNSAFE')


def scoped_configs(backend,source,profiles):
    from hioc.availability_local_source import validate_scope
    from hioc.availability_protocol import IssuerTrust, POPULATION_SCOPES
    from hioc.availability_network import SOURCE as SOURCE_ID
    ids=sorted(profiles)
    for key in ids:validate_scope(ids,profiles[key])
    need(backend['enabled'] is False and source['enabled'] is False and backend['observation_trusts']==[] and
         backend['local_observation_trust']['enabled'] is False and
         backend['local_observation_trust']['sources']=={key:[SOURCE_ID] for key in ids},'DISABLED_TRUST_SCOPE')
    value=copy.deepcopy(backend);value['enabled']=True
    value['local_observation_trust']['enabled']=True
    complete=False
    for trust in value['issuer_trusts']:
        need(trust['enabled'] is False,'OLD_OPERATOR_TRUST_ACTIVE')
        scoped={}
        for actor,grants in trust['actors'].items():
            operations={}
            for operation,allowed in grants.items():
                if type(allowed) is dict:
                    need(operation in POPULATION_SCOPES and allowed['scope']==POPULATION_SCOPES[operation] and
                         allowed['amendment']=='PE73_FULL_INVENTORY_ASSET_AUTHORIZATION_V1','OPERATOR_GRANT_SCOPE')
                    selected=ids
                else:
                    need(type(allowed) is list,'OPERATOR_GRANT_SCOPE')
                    selected=sorted(set(ids)&set(allowed))
                if selected:operations[operation]=selected
            if operations:scoped[actor]=operations
            if set(operations)==set(POPULATION_SCOPES) and all(x==ids for x in operations.values()):complete=True
        trust['actors']=scoped;trust['enabled']=True
        IssuerTrust(trust['issuer'],trust['key_id'],bytes(32),trust['client_spki_sha256'],
            {actor:{op:frozenset(keys) for op,keys in ops.items()} for actor,ops in scoped.items()},True).validate()
    need(complete,'NO_APPROVED_OPERATOR_FOR_BOTH_ASSETS')
    return (value,dict(source,enabled=True),dict(enabled=True,policy_profiles=profiles,notifications_enabled=False))


def preflight(t):
    global STAGE
    STAGE='DELIVERY_AND_TRUST'
    # No automatic re-issuance. Recheck actual prepared trust and accepted delivery.
    r=t.user_action('verify',None)
    need(r['result']=='TARGETED_TRUST_PREPARED_DISABLED' and r['backend_configuration_sha256']==TRUST_HASHES['backend.disabled.json']
        and r['source_configuration_sha256']==TRUST_HASHES['source.disabled.json'] and r['public_certificate_sha256']==TRUST_HASHES['source-chain.pem'],'TRUST_RECEIPT_DRIFT')
    d,controller=t.verify_delivery()
    q,binding,old,plan,backend,ca=t.runtime_context()
    files=binding.PrivateFiles(str(PRIVATE),(1000,1000))
    for name,expected in TRUST_HASHES.items():need(sha(t.read(files,name))==expected,'TRUST_FILE_DRIFT')
    profiles=t.profile_assessment()
    need(t.read(files,'profiles.json')==t.canonical(profiles),'PROFILE_DRIFT')
    sys.path.insert(0,str(HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    store=PolicyStore(HOME)
    need(store.lock_path==Path(ASSET_LOCK),'ASSET_LOCK_PATH_DRIFT')
    before=store.load_store()
    need(before['schema_version']=='1.0' and before['asset_count']==0 and before['assets']=={},'ASSET_BASELINE_DRIFT')
    need(all(PolicyService(store).attachment(key)=='strong' for key in profiles),'COHORT_ATTACHMENT_DRIFT')
    raw=store.read_bytes(store.store_path)
    for path in (EVIDENCE,HOME/ENGINE,HOME/OBS,HOME/'config/pe7_availability.json',*(PRIVATE/n for n in CONFIG_NAMES)):
        need(not os.path.lexists(path),'EXISTING_OUTPUT_NO_RETRY')
    for lock in (ASSET_LOCK,INCIDENT_LOCK):safe_lock(lock)
    configs=scoped_configs(json.loads(t.read(files,'backend.disabled.json')),json.loads(t.read(files,'source.disabled.json')),profiles)
    return d,controller,binding,files,store,before,raw,configs


def schedule_scan(h,path):
    rows=h.metadata(path)
    for name,fp in tuple(rows.items()):
        if fp is None or not stat.S_ISREG(fp[2]):continue
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
        try:
            need(h.fp(os.fstat(fd))==fp,'SCHEDULE_CAPTURE_DRIFT')
            digest=hashlib.sha256();size=0
            while True:
                chunk=os.read(fd,65536)
                if not chunk:break
                size+=len(chunk);need(size<=MAX_CAPTURE,'SCHEDULE_CAPTURE_LIMIT');digest.update(chunk)
            need(h.fp(os.fstat(fd))==fp==h.fp(Path(name).lstat()),'SCHEDULE_CAPTURE_DRIFT')
            rows[name]=[fp,digest.hexdigest()]
        finally:os.close(fd)
    return rows


def observation(h,controller):
    # Same eight categories, pinned relevant runtime code, metadata-only private
    # producer/journal captures. Historical PE6-specific classifier prohibition
    # is not a PE7 authorization rule; separately enforce the current PE7 guard.
    controller.observe()
    code=controller.snapshot();code.update(controller.dependency_snapshot())
    pins={p:row['sha256'] for p,row in code.items()}
    rc,b,e=h.command(['/usr/bin/crontab','-l'])
    need(rc==0,'USER_CRONTAB_UNAVAILABLE')
    config=h.metadata(HOME/'config')
    # Explicit additional private configuration paths; evidence output itself is
    # excluded as in the prior instrument. Never read private key contents here.
    for path in sorted(PRIVATE.iterdir()):
        if path==EVIDENCE:continue
        config.update(h.metadata(path))
    return dict(code={str(HOME/p):h.code_identity(HOME/p,digest) for p,digest in pins.items()},
        configuration=config,producer_state=h.metadata(HOME/'state'),historical_journals=h.metadata(HOME/'backups'),
        runtime_root=h.fp(HOME.lstat()),locks={str(p):h.metadata(p) for p in Path('/tmp').glob('hioc*')},
        schedule={k:v for p in h.CRON for k,v in schedule_scan(h,Path(p)).items()},user_crontab=[rc,sha(b),sha(e)])


def capture(h,ev,controller):
    values={}
    def observe():
        values.update(observation(h,controller));return values
    cap=ev.capture_protected(observe,require_pe5_endpoint_evidence=True)
    need(cap.completeness=='COMPLETE' and not cap.protected_failure,'PROTECTED_CAPTURE_INCOMPLETE_OR_UNSAFE')
    return cap,values


def object_safe(obj,directory=False):
    if obj is None or obj.fp is None:return False
    f=obj.fp
    return (f[3:5]==(1000,1000) and (stat.S_ISDIR(f[2]) if directory else stat.S_ISREG(f[2])) and
        (directory or f[5]==1) and stat.S_IMODE(f[2])==(0o700 if directory else 0o600))


def compare(ev,before,after,backup_path):
    # No pathname-only authorization for existing protected files. Only the
    # exact operation-owned paths below can change, with identity/mode constraints.
    allowed_files={('producer_state',str(HOME/p)) for p in (STORE,STATUS,MARKER,ENGINE)}
    allowed_files|={('historical_journals',str(backup_path))}
    allowed_files|={('configuration',str(PRIVATE/n)) for n in CONFIG_NAMES}
    dirs={('producer_state',str(HOME/'state/inventory')),('producer_state',str(HOME/'state/incidents')),
        ('historical_journals',str(HOME/'backups')),('historical_journals',str(HOME/'backups/assets'))}
    new_dirs={('producer_state',str(HOME/OBS)),('historical_journals',str(HOME/'backups/assets'))}
    locks={('locks',ASSET_LOCK),('locks',INCIDENT_LOCK)}
    create_only={('producer_state',str(HOME/ENGINE)),('historical_journals',str(backup_path)),*(('configuration',str(PRIVATE/n)) for n in CONFIG_NAMES)}
    differences=[]
    for key in sorted(set(before._objects)|set(after._objects)):
        a=before._objects.get(key);b=after._objects.get(key)
        if a==b:continue
        prior=a is not None and a.fp is not None
        permitted=False
        if key in allowed_files:
            permitted=object_safe(b) and (not prior or key not in create_only and object_safe(a))
        elif key in new_dirs and not prior:
            permitted=object_safe(b,directory=True)
        elif key in dirs and prior and b and b.fp:
            # Existing directory identity/mode/owner fixed; only nlink/size/
            # timestamps may change due to exact admitted child writes.
            permitted=a.fp[:5]==b.fp[:5] and stat.S_ISDIR(a.fp[2])
        elif key in locks:
            permitted=object_safe(b) and (not prior or
                stat.S_ISREG(a.fp[2]) and a.fp[3:5]==(1000,1000) and a.fp[5]==1 and
                stat.S_IMODE(a.fp[2]) in (0o600,0o644) and a.fp[:2]==b.fp[:2] and a.fp[3:7]==b.fp[3:7])
        differences.append(dict(category=key[0],object_sha256=sha(canonical(key)),allowed=bool(permitted),
            before=None if a is None else {'fp':a.fp,'sha256':a.sha256,'control':a.control},
            after=None if b is None else {'fp':b.fp,'sha256':b.sha256,'control':b.control}))
    return differences


def write_capture(t,files,label,raw):
    # The accepted private-file primitive caps individual objects at 1 MiB.
    # Retain the complete capture in bounded parts, not a truncated report.
    need(0<len(raw)<=MAX_CAPTURE,'CAPTURE_SIZE_LIMIT')
    parts=[]
    for index,offset in enumerate(range(0,len(raw),524288)):
        chunk=raw[offset:offset+524288];name=f'{label}.part-{index:02d}'
        t.write(files,name,chunk);parts.append(dict(name=name,sha256=sha(chunk)))
    t.write(files,label+'.json',canonical(dict(parts=parts,sha256=sha(raw),size=len(raw))))


def read_capture(t,files,label):
    index=json.loads(t.read(files,label+'.json'))
    need(0<len(index['parts'])<=32 and 0<index['size']<=MAX_CAPTURE,'CAPTURE_INDEX_SCOPE')
    parts=[]
    for i,entry in enumerate(index['parts']):
        need(entry['name']==f'{label}.part-{i:02d}','CAPTURE_INDEX_NAME')
        raw=t.read(files,entry['name']);need(0<len(raw)<=524288 and sha(raw)==entry['sha256'],'CAPTURE_PART_DRIFT')
        parts.append(raw)
    value=b''.join(parts)
    need(len(value)==index['size'] and sha(value)==index['sha256'],'CAPTURE_INDEX_DRIFT')
    return value


def read_optional(t,files,name,store,path):
    if os.path.lexists(path):t.write(files,name,store.read_bytes(path))


def native_prepare(t,h,ev,context,authority):
    global STAGE
    need(authority==AUTH,'AUTHORIZATION_REQUIRED')
    d,controller,binding,files,store,prior,prior_raw,configs=context
    from hioc.asset_policy import PolicyService
    from hioc.availability_incidents import EngineState
    with d.common_mutex(controller.fs):
        STAGE='BEFORE_CAPTURE'
        controller.verify()
        for name,expected in TRUST_HASHES.items():need(sha(t.read(files,name))==expected,'TRUST_FILE_DRIFT')
        need(t.read(files,'profiles.json')==canonical(configs[2]['policy_profiles']),'PROFILE_DRIFT')
        for path in (EVIDENCE,HOME/ENGINE,HOME/OBS,HOME/'config/pe7_availability.json',*(PRIVATE/n for n in CONFIG_NAMES)):
            need(not os.path.lexists(path),'EXISTING_OUTPUT_NO_RETRY')
        for lock in (ASSET_LOCK,INCIDENT_LOCK):safe_lock(lock)
        before,raw_before=capture(h,ev,controller)
        # Receipt directory is a distinct private evidence output, never a
        # product configuration or a scheduler. Preserve before bytes first.
        os.mkdir(EVIDENCE,0o700)
        evidence=binding.PrivateFiles(str(EVIDENCE),(1000,1000))
        with files.directory() as fd:os.fsync(fd)
        write_capture(t,evidence,'before',canonical(raw_before))
        t.write(evidence,'asset-before.json',prior_raw)
        read_optional(t,evidence,'status-before.json',store,store.status_path)
        read_optional(t,evidence,'marker-before.json',store,store.transaction_status_path)
        STAGE='MIGRATION'
        need(store.read_bytes(store.store_path)==prior_raw,'ASSET_BASELINE_DRIFT')
        migrated=PolicyService(store).migrate(sha(prior_raw),writers_stopped=True)
        need(migrated['schema_version']=='2.0' and migrated['asset_count']==0 and migrated['assets']=={} and
            migrated['store_revision']==1 and migrated['policy_requests']==[] and store.load_store()==migrated and
            store.durability_pair_confirmed(migrated),'MIGRATION_NOT_CONFIRMED')
        initial_backups=set(raw_before['historical_journals'])
        candidates=[p for p in store.backup_dir.glob('assets-*.json') if str(p) not in initial_backups]
        need(len(candidates)==1 and store.read_bytes(candidates[0])==prior_raw,'EXACT_MIGRATION_BACKUP_NOT_CONFIRMED')
        backup=candidates[0]
        STAGE='ENGINE_INITIALIZATION'
        engine=EngineState(HOME/ENGINE,Path(INCIDENT_LOCK))
        with engine.transaction():
            engine.initialize_explicitly()
            state=engine.read()
            need(state['cases']=={} and state['outbox']=={} and state['evaluations']=={} and state['legacy_active'] is None,'ENGINE_INITIALIZATION_DRIFT')
            os.mkdir(HOME/OBS,0o700)
            fd=os.open(HOME/OBS,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:os.fsync(fd)
            finally:os.close(fd)
            fd=os.open((HOME/OBS).parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:os.fsync(fd)
            finally:os.close(fd)
        STAGE='FINITE_CONFIG_PREPARATION'
        for n,v in zip(CONFIG_NAMES,configs):t.write(files,n,canonical(v))
        need(not os.path.lexists(HOME/'config/pe7_availability.json'),'OPERATIVE_CONFIG_UNEXPECTED')
        STAGE='AFTER_CAPTURE'
        after,raw_after=capture(h,ev,controller)
        write_capture(t,evidence,'after',canonical(raw_after))
        need(before.ended_at<=after.started_at,'CAPTURE_ORDER_INVALID')
        changes=compare(ev,before,after,backup)
        primary=dict(schema='2.0',asset_count=0,store_revision=1,store_sha256=sha(store.read_bytes(store.store_path)),
            status_sha256=sha(store.read_bytes(store.status_path)),marker_sha256=sha(store.read_bytes(store.transaction_status_path)),
            backup_sha256=sha(store.read_bytes(backup)),backup_name=backup.name,engine_sha256=sha(store.read_bytes(HOME/ENGINE)),
            config_sha256={n:sha(t.read(files,n)) for n in CONFIG_NAMES})
        public=dict(result='BOUNDED_PREPARATION_VERIFIED' if all(x['allowed'] for x in changes) else 'STOP_PROTECTED_DIFFERENCES',
            authorization=AUTH,primary=primary,before={'sha256':before.digest,'started_at':before.started_at,'ended_at':before.ended_at},
            after={'sha256':after.digest,'started_at':after.started_at,'ended_at':after.ended_at},categories=list(ev.CATEGORIES),
            before_count=len(before._objects),after_count=len(after._objects),difference_count=len(changes),
            unauthorized_count=sum(not x['allowed'] for x in changes),differences=changes,
            pe5_endpoint_evidence=[ev._pe5_endpoint_observation(x._objects) for x in (before,after)],
            listener_started=False,evaluation_run=False,notifications=False,recurring_activation=False)
        raw=canonical(public);t.write(evidence,'receipt.json',raw)
        return dict(result=public['result'],receipt_sha256=sha(raw),**{k:public[k] for k in ('primary','before','after','categories','before_count','after_count','difference_count','unauthorized_count','listener_started','evaluation_run','notifications','recurring_activation')})


def verify(t,h,ev):
    global STAGE
    STAGE='RECEIPT_VERIFICATION'
    # The delivery verifier's original empty v1 guard cannot be run after
    # authorized migration. Instead verify the still-preserved runtime identities.
    q,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(PRIVATE),(1000,1000))
    evidence=binding.PrivateFiles(str(EVIDENCE),(1000,1000))
    raw=t.read(evidence,'receipt.json');result=json.loads(raw)
    need(result['result']=='BOUNDED_PREPARATION_VERIFIED' and result['authorization']==AUTH,'PREPARATION_NOT_CONFIRMED')
    captures=[]
    for label in ('before','after'):
        raw_capture=read_capture(t,evidence,label)
        need(sha(raw_capture)==result[label]['sha256'],'CAPTURE_HASH_DRIFT')
        objects=ev._flatten(json.loads(raw_capture))
        captures.append(types.SimpleNamespace(_objects=objects))
    name=result['primary']['backup_name']
    from hioc.assets import BACKUP_RE
    need(type(name) is str and BACKUP_RE.fullmatch(name) is not None,'BACKUP_NAME_SCOPE')
    changes=compare(ev,*captures,HOME/'backups/assets'/name)
    need(canonical(changes)==canonical(result['differences']) and all(x['allowed'] for x in changes) and
        result['difference_count']==len(changes) and result['unauthorized_count']==0,'PROTECTED_RECEIPT_DRIFT')
    from hioc.asset_policy import PolicyStore
    store=PolicyStore(HOME);current=store.load_store();p=result['primary']
    need(current['schema_version']=='2.0' and current['store_revision']==1 and current['assets']=={} and
        store.durability_pair_confirmed(current),'MIGRATION_DRIFT')
    for file,field in ((store.store_path,'store_sha256'),(store.status_path,'status_sha256'),(store.transaction_status_path,'marker_sha256'),
        (HOME/ENGINE,'engine_sha256'),(store.backup_dir/p['backup_name'],'backup_sha256')):
        need(sha(store.read_bytes(file))==p[field],'OUTPUT_DRIFT')
    for n,digest in p['config_sha256'].items():need(n in CONFIG_NAMES and sha(t.read(files,n))==digest,'FINITE_CONFIG_DRIFT')
    for n,digest in TRUST_HASHES.items():need(sha(t.read(files,n))==digest,'TRUST_FILE_DRIFT')
    need(not os.path.lexists(HOME/'config/pe7_availability.json') and not os.path.lexists(HOME/OBS/'observations.json'),'UNEXPECTED_OPERATIONAL_STATE')
    # Existing delivery and trust objects remain untouched; actual journal
    # identities verified against the historic pinned controller snapshot.
    d=source_module(t.DELIVERY,'tools/pe74_source_delivery.py',t.DELIVERY_SHA)
    primitive,payload=d.source_gate();controller=d.Delivery(primitive.NativeFS(HOME),payload)
    record=controller.load();need(controller.receipt(record)['journal_sha256']==t.JOURNAL,'DELIVERY_JOURNAL_DRIFT')
    expected={**record['before']['runtime'],**record['installed']}
    need(controller.snapshot()==expected and controller.dependency_snapshot()==record['before']['dependencies'] and
         controller.observe()==record['before']['scheduler'],'RUNTIME_OR_SCHEDULER_DRIFT')
    return dict(result='BOUNDED_PREPARATION_INDEPENDENT_READ_ONLY_PASS',receipt_sha256=sha(raw),asset_count=0,store_revision=1,
        listener_started=False,evaluation_run=False,notifications=False,recurring_activation=False)


def main():
    global STAGE
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('assess','prepare','verify'));p.add_argument('--authorization')
    args=p.parse_args()
    try:
        need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'TARGET_IDENTITY')
        t=source_module(TRUST_COMMIT,'tools/pe74_source_trust.py',TRUST_SHA)
        h=source_module(BASE,CAPTURE_TOOL,CAPTURE_SHA);ev=source_module(BASE,EVIDENCE_TOOL,EVIDENCE_SHA)
        if args.action=='verify':
            sys.path.insert(0,str(HOME/'pi4/lib'));result=verify(t,h,ev)
        else:
            context=preflight(t)
            if args.action=='assess':
                result=dict(result='READY_BOUNDED_MIGRATION_AND_PREPARATION',approved_asset_count=2,current_assets=0,
                    source_schema='1.0',target_schema='2.0',listener_started=False,recurring_activation=False)
            else:result=native_prepare(t,h,ev,context,args.authorization)
        print(canonical(result).decode(),flush=True);return 1 if result['result']=='STOP_PROTECTED_DIFFERENCES' else 0
    except (Exception,KeyboardInterrupt) as error:
        code=str(error)
        if not re.fullmatch('[A-Z][A-Z0-9_]{0,127}',code):code=type(error).__name__
        print(canonical(dict(result='STOP_NO_AUTOMATIC_RETRY',stage=STAGE,error=code,
            listener_started=False,recurring_activation=False,retained_state='REVIEW_PRIVATE_EVIDENCE_IF_PRESENT')).decode(),flush=True)
        return 1


if __name__=='__main__':raise SystemExit(main())
