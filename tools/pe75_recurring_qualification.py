#!/usr/bin/env python3
"""One finite, three-slot natural-cron qualification; source-only, no dispatch.
Running qualify explicitly authorizes only this window. Never replay a window.
The installed cron guard expires even if the foreground terminal is lost.
"""
import contextlib,fcntl,hashlib,json,os,re,signal,stat,subprocess,sys,time,types
from pathlib import Path

ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
CONTROL=ROOT/'hioc_pe75_recurring_v1'
PREP=ROOT/'hioc_pe74_targeted_v1'
CONFIG=ROOT/'config/pe7_availability.json'
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
DELIVERY='be407294f6dafdab2f5d984704e3b0df60335f3d'
DELIVERY_SHA='63d1f50f2fa51c66bff8296a6295ffa3e21d0b11433f1b7ec96d5e9a170b4282'
JOURNAL_SHA='def5d8a1e75cc068397c3cdc7ec4fb3504c40db95282c2e5c0800e1f176c3c4c'
CRON_SHA='3f56b904fc1dd40ccbfa3fdd61cb910c4d215e9ac28a9bf2dcdf3721c73b62a9'
LINE_SHA='ea314cb1768fb9484a4a3ab71a936eb7feaf0e9a21c3a4b8a456cdc0c9b938ef'
ENGINE_CONFIG_SHA='e51a632f9b9e01283d0a8431b6b2e13d1dfeea6fb53c139e198127098571365e'
PY='/home/jazofv1/.hioc-pe73-provision-environment/venv/bin/python3'
SYSTEM='/usr/bin/python3'
SCOPE='PE75_TWO_ASSET_NO_NOTIFICATION_QUALIFICATION'
GATE=dict(schema_version=1,enabled=True,scope=SCOPE)
ENGINE=ROOT/'pi4/bin/hioc-incident-engine-v2.py'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(value):print(json.dumps(value,sort_keys=True),flush=True)
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
def load(ref,path,digest):
    raw=git('show',ref+':'+path);need(sha(raw)==digest,'TOOL_DRIFT')
    m=types.ModuleType('pe75_'+Path(path).stem);m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,path,'exec'),m.__dict__);return m

def cron():return subprocess.check_output(['/usr/bin/crontab','-l'],timeout=10)
def cron_line():
    return (f'* * * * * {PY} -I -B {CONTROL}/qualification.py tick >> {CONTROL}/cron.log 2>&1').encode()
def replace_line(raw):
    need(sha(raw)==CRON_SHA,'CRON_DRIFT')
    lines=raw.splitlines(keepends=True)
    selected=[i for i,line in enumerate(lines) if not line.lstrip().startswith(b'#') and b'hioc-incident-engine-v2.py' in line]
    need(len(selected)==1,'INCIDENT_SCHEDULE_SCOPE')
    i=selected[0];line=lines[i].rstrip(b'\n')
    need(sha(line)==LINE_SHA and line.split(None,5)[:5] in ([b'*']*5,[b'*/1',b'*',b'*',b'*',b'*']),'INCIDENT_LINE_DRIFT')
    need(b'flock' in line and b'/tmp/hioc-incident-engine.lock' in line and str(ENGINE).encode() in line,'LEGACY_COMMAND_SCOPE')
    need(not any(b'hioc-pe75' in x or b'hioc_pe75_recurring_v1' in x for x in lines),'DUPLICATE_SCHEDULE')
    lines[i]=cron_line()+b'\n'
    return b''.join(lines)
def install_cron(expected,new):
    need(cron()==expected,'CRON_COMPARE_FAILED')
    subprocess.run(['/usr/bin/crontab','-'],input=new,check=True,timeout=15)
    need(cron()==new,'CRON_READBACK_FAILED')
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def new(path,data):
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    fsync_dir(path.parent)
    need(read(path)==data,'NEW_FILE_READBACK')
def read(path,limit=16777216):
    path=Path(path)
    need(not any(p.is_symlink() for p in (path,*path.parents)),'UNSAFE_PRIVATE_PATH')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_uid==a.st_gid==1000 and stat.S_IMODE(a.st_mode)==0o600 and a.st_nlink==1,'UNSAFE_PRIVATE_FILE')
        with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(limit+1)
        need(len(raw)==a.st_size<=limit and fp(a)==fp(os.fstat(fd))==fp(path.lstat()),'PRIVATE_DRIFT')
        return raw
    finally:os.close(fd)
def fp(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_ctime_ns,s.st_mtime_ns)
def obj(path):return json.loads(read(path))
def directory():
    s=CONTROL.lstat();need(not any(p.is_symlink() for p in (CONTROL,*CONTROL.parents)) and stat.S_ISDIR(s.st_mode) and s.st_uid==s.st_gid==1000 and stat.S_IMODE(s.st_mode)==0o700,'CONTROL_UNSAFE')
@contextlib.contextmanager
def lock(path,seconds=120):
    fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_uid==a.st_gid==1000 and stat.S_IMODE(a.st_mode)==0o600 and a.st_nlink==1 and fp(a)==fp(path.lstat()),'LOCK_UNSAFE')
        deadline=time.monotonic()+seconds
        while True:
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                need(time.monotonic()<deadline,'LOCK_BUSY');time.sleep(.2)
        yield fd
    finally:os.close(fd)

def window_action(window,slot,current_boot,tick):
    if current_boot!=window['boot'] or tick>=window['expires_monotonic_ns'] or slot>window['last']:return 'EXPIRED'
    if slot<window['first']:return 'EARLY'
    return 'RUN'
def rollback():
    """Caller holds guard.lock. Restore cron only if exact before/after; no state rewind."""
    original=read(CONTROL/'cron.before');expected=replace_line(original)
    need(read(CONTROL/'cron.qualification')==expected,'CRON_BACKUP_DRIFT')
    with lock(CONTROL/'cycle.lock'):
        gate=CONTROL/'activation.json';drift=[]
        if os.path.lexists(gate):
            try:
                need(obj(gate)==GATE,'GATE_DRIFT')
                gate.unlink();fsync_dir(CONTROL)
            except Exception:drift.append('GATE_DRIFT')
        if os.path.lexists(CONFIG):
            try:
                need(sha(read(CONFIG))==ENGINE_CONFIG_SHA,'ENGINE_CONFIGURATION_DRIFT')
                CONFIG.unlink();fsync_dir(CONFIG.parent)
            except Exception:drift.append('ENGINE_CONFIGURATION_DRIFT')
        # Even a changed config must not prevent restoration of the exact cron
        # predecessor. Never overwrite a concurrently edited crontab.
        current=cron()
        if current==expected:install_cron(expected,original)
        else:need(current==original,'CRON_EXTERNAL_CHANGE_NOT_OVERWRITTEN')
        need(not drift,'PRIVATE_CONFIGURATION_REVIEW_REQUIRED')
    need(cron()==original and not os.path.lexists(CONFIG) and not os.path.lexists(CONTROL/'activation.json') and port_clear(),'RESTORATION_UNCONFIRMED')
    return True
def port_clear():
    return not subprocess.check_output(['/usr/bin/ss','-H','-ltn','sport = :18443'],timeout=5).strip()
def legacy():
    return subprocess.run(['/usr/bin/flock','-n','/tmp/hioc-incident-engine.lock',SYSTEM,'-I','-B',str(ENGINE)],stdin=subprocess.DEVNULL).returncode

def outcome(stdout):
    values=[]
    for line in stdout.splitlines():
        try:v=json.loads(line)
        except (ValueError,UnicodeError):continue
        if type(v) is dict:values.append(v)
    cycles=[v for v in values if v.get('result')=='PE75_CYCLE_FINISHED']
    evaluated=[v for v in values if v.get('result')=='evaluated']
    need(len(cycles)==len(evaluated)==1 and cycles[0]['source']=='ACK' and cycles[0]['engine']==0 and evaluated[0]['current_receipt_matched'] is True and evaluated[0]['notifications_enabled'] is False,'CYCLE_NOT_CONFIRMED')
    return cycles[0]['receipt_sha256']
def cycle_report(slot,receipt):
    sys.path.insert(0,str(ROOT/'pi4/lib'))
    from hioc.availability_recurrence import batch_digest
    from hioc.availability_local_source import TARGET,PEER
    from hioc.availability_contract import digest,timestamp
    from hioc.availability_incidents import validate_state
    journal=obj(CONTROL/'journal.json')
    source=journal['source'];need(journal['last_cycle_slot']==slot and source['slot']==slot and source['outcome']=='ACK','JOURNAL_SLOT_DRIFT')
    rows=obj(ROOT/'state/incidents/pe7/observations.json')['observations']
    need(batch_digest(rows)==receipt and all(r['source_epoch']==source['epoch'] for r in rows),'ACK_SNAPSHOT_DRIFT')
    state=validate_state(obj(ROOT/'state/incidents/pe7.json'))
    by_ref={digest(k):v for k,v in state['evaluations'].items()}
    need(set(by_ref)=={TARGET,PEER},'UNEXPECTED_EVALUATION_SCOPE')
    states=[by_ref[k]['evaluation']['availability_state'] for k in (TARGET,PEER)]
    revisions=[by_ref[k]['policy_revision'] for k in (TARGET,PEER)]
    need(states==['AVAILABLE','NOT_MONITORED'] and revisions==[9,7],'UNEXPECTED_AVAILABILITY_STATE')
    need(sha(read(ROOT/'state/inventory/assets.json'))=='3cda0989306aeb8ef4534b16abb72fee8940c17e5eaf41e16e2c2f6c1a41b6b0','ASSET_POLICY_DRIFT')
    need(len(state['outbox'])==4 and all(x['state']=='CANCELLED' and x['grant'] is None for x in state['outbox'].values()),'OUTBOX_DRIFT')
    samples={digest(r['asset_id']):r for r in rows}
    need(all(r['collection_status']=='SUCCESS' and r['completeness']=='COMPLETE' and r['evidence_kind']=='POSITIVE' for r in rows),'UNEXPECTED_EVIDENCE')
    for key in (TARGET,PEER):
        r=samples[key];e=by_ref[key]['evaluation']
        need(timestamp(r['observed_at'])<=timestamp(e['evaluated_at'])<timestamp(r['valid_until']),'EVALUATION_FRESHNESS')
    return dict(slot=slot,epoch=source['epoch'],boot=source['boot'],start_ns=source['start_ns'],sample_ids=[samples[k]['sample_id'] for k in (TARGET,PEER)],states=states,revisions=revisions,receipt_sha256=receipt,evaluated_at=by_ref[TARGET]['evaluation']['evaluated_at'],engine_sha256=sha(read(ROOT/'state/incidents/pe7.json')),observations_sha256=sha(read(ROOT/'state/incidents/pe7/observations.json')))
def validate_series(rows,window):
    need(len(rows)==3 and [r['slot'] for r in rows]==list(range(window['first'],window['last']+1)),'THREE_CONSECUTIVE_SLOTS_REQUIRED')
    need(len({r['epoch'] for r in rows})==1 and len({r['boot'] for r in rows})==1 and len({s for r in rows for s in r['sample_ids']})==6,'CADENCE_IDENTITY_DRIFT')
    need(all(45_000_000_000<=b['start_ns']-a['start_ns']<=75_000_000_000 for a,b in zip(rows,rows[1:])),'CADENCE_JITTER')
    return True

def tick():
    directory();window=obj(CONTROL/'window.json')
    with lock(CONTROL/'guard.lock',seconds=0):
        slot=int(time.time())//60;action=window_action(window,slot,boot(),time.monotonic_ns())
        # If a foreground rollback already ran, a queued cron process does not collect.
        if not os.path.lexists(CONTROL/'activation.json') or action=='EXPIRED':
            try:rollback()
            finally:rc=legacy()
            return rc
        if action=='EARLY':return legacy()
        try:
            need(cron()==read(CONTROL/'cron.qualification'),'CRON_CHANGED')
            path=CONTROL/f'slot-{slot}.json'
            need(not os.path.lexists(path) and not os.path.lexists(CONTROL/f'attempt-{slot}'),'SLOT_ALREADY_ATTEMPTED')
            # Never re-open an uncertain preceding slot or start a missed series.
            for prior in range(window['first'],slot):need(os.path.lexists(CONTROL/f'slot-{prior}.json'),'PREVIOUS_SLOT_MISSING')
            new(CONTROL/f'attempt-{slot}',b'reserved')
            child=subprocess.run([SYSTEM,'-I','-B',str(ROOT/'pi4/bin/hioc-pe75-recurring-cycle.py'),'--run-authorized-cycle'],stdin=subprocess.DEVNULL,capture_output=True)
            new(CONTROL/f'output-{slot}.json',canonical(dict(returncode=child.returncode,stdout=child.stdout.decode(errors='replace')[:65536],stderr=child.stderr.decode(errors='replace')[:65536])))
            need(child.returncode==0,'CYCLE_EXIT')
            report=cycle_report(slot,outcome(child.stdout));new(path,canonical(report))
            if slot==window['last']:
                validate_series([obj(CONTROL/f'slot-{x}.json') for x in range(window['first'],slot+1)],window)
                rollback()
            return 0
        except Exception as e:
            new(CONTROL/'stop.json',canonical(dict(code=str(e) if isinstance(e,Stop) else type(e).__name__,slot=slot)))
            rollback();return 1

def capture(p,h,ev,fs,record):
    class Controller:
        def snapshot(self):
            rows={k:fs.snapshot(k) for k in record['installed']}
            need(rows==record['installed'],'INSTALLED_RUNTIME_DRIFT');return rows
        def dependency_snapshot(self):
            rows={k:fs.snapshot(k) for k in record['protected']['dependencies']}
            need(rows==record['protected']['dependencies'],'DEPENDENCY_DRIFT');return rows
        def observe(self):need(sha(cron())==CRON_SHA,'CAPTURE_CRON_DRIFT')
    values={}
    def observe():
        values.update(p.observation(h,Controller()))
        # Include operation-owned control artifacts, but not the capture files themselves.
        if CONTROL.exists():
            for name in ('qualification.py','window.json','activation.json','backend.json','journal.json','cycle.lock','guard.lock'):
                values['configuration'].update(h.metadata(CONTROL/name))
        return values
    cap=ev.capture_protected(observe,require_pe5_endpoint_evidence=True)
    need(cap.completeness=='COMPLETE' and not cap.protected_failure,'PROTECTION_CAPTURE_INCOMPLETE')
    return cap,values
def retain_capture(label,values):
    raw=canonical(values);need(0<len(raw)<=16777216,'CAPTURE_LIMIT')
    parts=[]
    for i,offset in enumerate(range(0,len(raw),524288)):
        part=raw[offset:offset+524288];name=f'{label}.part-{i:02d}'
        new(CONTROL/name,part);parts.append(dict(name=name,sha256=sha(part)))
    new(CONTROL/(label+'.json'),canonical(dict(parts=parts,sha256=sha(raw),size=len(raw))))
def qualify(release,self_sha):
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_DRIFT')
    need(re.fullmatch('[0-9a-f]{40}',release) and re.fullmatch('[0-9a-f]{64}',self_sha),'RELEASE_ID')
    raw=git('show',release+':tools/pe75_recurring_qualification.py');need(sha(raw)==self_sha,'RUNNER_DRIFT')
    d=load(DELIVERY,'tools/pe75_disabled_delivery.py',DELIVERY_SHA)
    result=d.main('verify');need(result['journal_sha256']==JOURNAL_SHA and result['result']=='PE75_DELIVERED_DISABLED','DELIVERY_DRIFT')
    fsmod=load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    prior=load(BASE,'tools/pe74_source_delivery.py','2c22ddfbb2d2d75223fe0e8151b62664cddc849d71cac40b62c930596ed52178')
    p=load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    fs=fsmod.NativeFS(ROOT);rawrecord=fs.read(d.TX+'/journal.json');need(sha(rawrecord)==JOURNAL_SHA,'DELIVERY_JOURNAL_DRIFT');record=json.loads(rawrecord)
    with prior.common_mutex(fs):
        need(not os.path.lexists(CONTROL) and not os.path.lexists(CONFIG),'EXISTING_WINDOW_NO_RETRY')
        original=cron();replacement=replace_line(original)
        before,values=capture(p,h,ev,fs,record)
        need(prior.disabled()==CRON_SHA,'NATIVE_BASELINE_DRIFT')
        backend=read(PREP/'backend.bounded.json');need(sha(backend)=='529162a5443341444c67ca5df42f84fe78cba998da22fbb67b0c5e754d2f1c85','BACKEND_DRIFT')
        backend=json.loads(backend);need(backend['enabled'] is True and len(backend['issuer_trusts'])==1 and backend['observation_trusts']==[],'BACKEND_SCOPE')
        backend['issuer_trusts'][0]['enabled']=False
        settings=read(PREP/'engine.bounded.json');need(sha(settings)==ENGINE_CONFIG_SHA and json.loads(settings)['notifications_enabled'] is False,'ENGINE_SCOPE')
        os.mkdir(CONTROL,0o700);fsync_dir(ROOT);directory()
        retain_capture('before',values)
        for name,data in [('qualification.py',raw),('cron.before',original),('cron.qualification',replacement),('cycle.lock',b''),('guard.lock',b''),('cron.log',b''),('journal.json',canonical(dict(schema_version=1,last_cycle_slot=None,source=None))),('backend.json',canonical(backend))]:new(CONTROL/name,data)
        failure=None
        try:
            with lock(CONTROL/'guard.lock'):
                first=int(time.time())//60+2
                window=dict(first=first,last=first+2,boot=boot(),expires_monotonic_ns=time.monotonic_ns()+300_000_000_000)
                new(CONTROL/'window.json',canonical(window))
                new(CONFIG,settings);new(CONTROL/'activation.json',canonical(GATE))
                check=subprocess.run([SYSTEM,'-I','-B','-c',"import runpy; x=runpy.run_path("+repr(str(ROOT/'pi4/bin/hioc-pe75-recurring-cycle.py'))+"); x['verify_config']()"],capture_output=True,timeout=12)
                need(check.returncode==0,'PRIVATE_CONFIGURATION_VALIDATION')
                install_cron(original,replacement)
                public(dict(result='PE75_FINITE_NATURAL_CRON_WINDOW_ARMED',scheduled_slots=3,first_utc_slot=first,maximum_seconds=300,notifications=False))
            seen=0
            while time.monotonic_ns()<window['expires_monotonic_ns']+30_000_000_000:
                if os.path.lexists(CONTROL/'stop.json') or not os.path.lexists(CONTROL/'activation.json'):break
                count=sum(os.path.lexists(CONTROL/f'slot-{x}.json') for x in range(window['first'],window['last']+1))
                if count!=seen:seen=count;public(dict(result='PE75_NATURAL_CYCLE_OBSERVED',completed=count,required=3))
                time.sleep(2)
        except (Exception,KeyboardInterrupt) as e:failure=str(e) if isinstance(e,Stop) else type(e).__name__
        finally:
            with lock(CONTROL/'guard.lock'):
                rollback()
        after,values=capture(p,h,ev,fs,record);retain_capture('after',values)
        differences=p.compare(ev,before,after,None)
        for row in differences:row['allowed']=False
        rows=[]
        if os.path.lexists(CONTROL/'window.json'):
            window=obj(CONTROL/'window.json')
            rows=[obj(CONTROL/f'slot-{x}.json') for x in range(window['first'],window['last']+1) if os.path.lexists(CONTROL/f'slot-{x}.json')]
        if os.path.lexists(CONTROL/'stop.json'):failure=obj(CONTROL/'stop.json')['code']
        if failure is None:
            try:validate_series(rows,window)
            except Exception as e:failure=str(e) if isinstance(e,Stop) else type(e).__name__
        report=dict(result='PE75_THREE_NATURAL_CYCLES_PASS' if failure is None else 'STOP_PE75_WINDOW_REVIEW_REQUIRED',error=failure,completed_cycles=len(rows),rows=rows,cron_restored=sha(cron())==CRON_SHA,activation_disabled=not os.path.lexists(CONTROL/'activation.json'),engine_config_removed=not os.path.lexists(CONFIG),notifications=False,recurring_activation=False,automatic_retry=False,before_capture_sha256=before.digest,after_capture_sha256=after.digest,differences=differences,protection_disposition='INDEPENDENT_REVIEW_REQUIRED')
        receipt=canonical(report);new(CONTROL/'receipt.json',receipt)
        public({k:v for k,v in report.items() if k not in ('rows','differences')}|dict(receipt_sha256=sha(receipt),difference_count=len(differences),states=[r['states'] for r in rows],one_epoch=len({r['epoch'] for r in rows})==1))
        return 0 if failure is None else 1

def interrupted(*_):raise KeyboardInterrupt
if __name__=='__main__':
    try:
        need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'IDENTITY')
        if sys.argv[1:]==['tick']:raise SystemExit(tick())
        if sys.argv[1:]==['restore']:
            directory()
            with lock(CONTROL/'guard.lock'):rollback()
            public(dict(result='PE75_EXPLICIT_RESTORATION_VERIFIED',recurring_activation=False));raise SystemExit(0)
        need(len(sys.argv)==4 and sys.argv[1]=='qualify','ACTION')
        for sig in (signal.SIGTERM,signal.SIGHUP):signal.signal(sig,interrupted)
        raise SystemExit(qualify(sys.argv[2],sys.argv[3]))
    except (Exception,KeyboardInterrupt) as e:
        public(dict(result='STOP_PE75_QUALIFICATION_REVIEW_REQUIRED',error=str(e) if isinstance(e,Stop) else type(e).__name__,automatic_retry=False))
        raise SystemExit(1)
