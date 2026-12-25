#!/usr/bin/env python3
"""One scheduled PE-7.5 qualification cycle, explicitly activated only.

A whole-cycle mutex is distinct from the existing incident transaction lock.
Native delivery must seed the private journal and lock; missing is not empty.
No HA grant, notifications, credential creation or schedule edit here.
"""
from contextlib import contextmanager
import fcntl, hashlib, json, os, re, signal, stat, subprocess, sys, tempfile, time, uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
from hioc.availability_contract import canonical, hex_digest, integer, keys, require, strict_json, uuid4
from hioc.availability_recurrence import plan_round, complete_round, epoch_admissible
from hioc.availability_incidents import validate_state
from hioc.asset_policy import PolicyStore
from hioc.availability_server import private_file
from hioc.availability_local_source import validate_scope

HOME=Path('/home/jazofv1/hioc')
PREP=HOME/'hioc_pe74_targeted_v1'
CONTROL=HOME/'hioc_pe75_recurring_v1'
BACKEND_SHA='529162a5443341444c67ca5df42f84fe78cba998da22fbb67b0c5e754d2f1c85'
SOURCE_SHA='40d3e55f26586b6fda7f2fd2d76f200440e894102b00f38c0b61d969e1aba679'
ENGINE_SHA='e51a632f9b9e01283d0a8431b6b2e13d1dfeea6fb53c139e198127098571365e'
PYTHON='/usr/bin/python3'
TRUST_PY='/home/jazofv1/.hioc-pe73-provision-environment/venv/bin/python3'


def sha(raw):return hashlib.sha256(raw).hexdigest()

def private(path,limit=262144):
    return strict_json(PolicyStore(HOME).read_bytes(Path(private_file(path))),limit=limit,depth=16)


def prepared(path,expected):
    raw=PolicyStore(HOME).read_bytes(Path(private_file(path)))
    require(sha(raw)==expected,'FORBIDDEN')
    return strict_json(raw,limit=262144,depth=16)


def validate_journal(value):
    keys(value,('schema_version','last_cycle_slot','source'))
    require(value['schema_version']==1)
    if value['last_cycle_slot'] is not None:integer(value['last_cycle_slot'],0)
    row=value['source']
    if row is not None:
        # Validate exactly the admission record, never implicitly reinitialize.
        keys(row,('boot','slot','start_ns','epoch','outcome'))
        uuid4(row['boot']);uuid4(row['epoch']);integer(row['slot'],0)
        require(type(row['start_ns']) is int and 0<=row['start_ns']<2**63 and row['outcome'] in ('RESERVED','ACK','NO_SUBMISSION'))
        require(value['last_cycle_slot'] is not None and row['slot']<=value['last_cycle_slot'])
    return value


class Journal:
    def __init__(self,path):self.path=path;self.store=PolicyStore(path.parent)
    def raw(self):return self.store.read_bytes(Path(private_file(self.path)))
    def read(self):return validate_journal(strict_json(self.raw(),limit=4096,depth=4))
    def write(self,previous,value):
        validate_journal(value);require(self.read()==previous,'BUSY')
        data=canonical(value);temp=None
        try:
            fd,name=tempfile.mkstemp(prefix='.cycle-',dir=self.path.parent);temp=Path(name)
            with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
            require(self.read()==previous,'BUSY')
            os.replace(temp,self.path);temp=None
            fd=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
            require(self.raw()==data,'COMMIT_UNKNOWN')
        finally:
            if temp is not None:temp.unlink(missing_ok=True)


@contextmanager
def cycle_lock(path):
    fd=os.open(private_file(path),os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        a=os.fstat(fd);b=path.lstat()
        require(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),'FORBIDDEN')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:yield None;return
        yield fd
    finally:os.close(fd)


def execute_cycle(journal, *, boot, slot, tick, epoch_factory, admit, source, engine):
    """Reserve cycle before any work. Engine attempted once even if source stops.

    A child ACK is usable only after durable reservation completion. Unknown
    source result stays RESERVED; later slots can still run the legacy engine
    with unavailable PE-7 evidence, but cannot issue further observations.
    """
    receipt='UNAVAILABLE';decision='JOURNAL_UNAVAILABLE';reserved=None
    try:
        old=journal.read()
        if old['last_cycle_slot'] is not None and slot==old['last_cycle_slot']:
            return dict(result='SKIP_DUPLICATE_CYCLE',source='NOT_RUN',engine=None)
        require(old['last_cycle_slot'] is None or slot>old['last_cycle_slot'],'CLOCK_REVERSED')
        decision,reserved=plan_round(old['source'],boot=boot,slot=slot,monotonic_ns=tick,new_epoch=epoch_factory)
        if reserved is not None:
            try:admit(reserved['epoch'])
            except Exception:decision='EPOCH_NOT_ADMITTED';reserved=None
        current=dict(old,last_cycle_slot=slot,source=reserved if reserved is not None else old['source'])
        journal.write(old,current)
        if reserved is not None:
            decision='SOURCE_UNCERTAIN'
            result=source(reserved['epoch'])
            if result=={'result':'NO_SUBMISSION'}:
                journal.write(current,dict(current,source=complete_round(reserved,'NO_SUBMISSION')))
                decision='NO_SUBMISSION'
            elif type(result) is dict and result.get('result')=='ACK':
                keys(result,('result','epoch','batch_sha256','completed_requests'))
                require(result['epoch']==reserved['epoch'] and type(result['completed_requests']) is int and 0<=result['completed_requests']<=6)
                confirmed=hex_digest(result['batch_sha256'])
                journal.write(current,dict(current,source=complete_round(reserved,'ACK')))
                receipt=confirmed;decision='ACK'
    except Exception:
        # Never retry; preserve the durable reservation if there is one.
        receipt='UNAVAILABLE';decision='SOURCE_OR_JOURNAL_UNCONFIRMED'
    rc=engine(receipt)
    return dict(result='PE75_CYCLE_FINISHED' if rc==0 else 'PE75_ENGINE_UNCONFIRMED',source=decision,receipt_sha256=receipt if receipt!='UNAVAILABLE' else None,engine=rc)


def verify_config():
    gate=private(CONTROL/'activation.json',8192)
    require(gate=={'schema_version':1,'enabled':True,'scope':'PE75_TWO_ASSET_NO_NOTIFICATION_QUALIFICATION'},'FORBIDDEN')
    backend=prepared(PREP/'backend.bounded.json',BACKEND_SHA)
    require(backend['enabled'] is True and backend['local_observation_trust']['enabled'] is True and len(backend['issuer_trusts'])==1 and backend['observation_trusts']==[],'FORBIDDEN')
    backend['issuer_trusts'][0]['enabled']=False
    require(private(CONTROL/'backend.json')==backend,'FORBIDDEN')
    source=prepared(PREP/'source.bounded.json',SOURCE_SHA)
    require(source['enabled'] is True and backend['bind_address']==source['server_address'] and backend['port']==18443,'FORBIDDEN')
    settings=prepared(PREP/'engine.bounded.json',ENGINE_SHA)
    require(settings['enabled'] is True and settings['notifications_enabled'] is False and strict_json(PolicyStore(HOME).read_bytes(HOME/'config/pe7_availability.json'),limit=262144,depth=16)==settings,'FORBIDDEN')
    ids=list(settings['policy_profiles'])
    for profile in settings['policy_profiles'].values():validate_scope(ids,profile)
    require(private(Path(backend['profile_file']))==settings['policy_profiles'],'FORBIDDEN')
    return source['server_address']


def listening(proc,address):
    raw=subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=3)
    if not raw.strip():return False
    rows=raw.decode().splitlines();require(len(rows)==1 and address+':18443' in rows[0],'BUSY')
    ids=re.findall(r'pid=(\d+)',rows[0]);require(ids and all(os.getpgid(int(pid))==proc.pid for pid in ids),'BUSY')
    return True


def close_owned(proc):
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            require(os.getpgid(proc.pid)==proc.pid,'BUSY');os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)


def source_once(epoch,lock_fd,address):
    require(verify_config()==address,'FORBIDDEN')
    server=None;started=False
    try:
        require(not subprocess.check_output(['/usr/bin/ss','-H','-ltn','sport = :18443'],timeout=3).strip(),'BUSY')
        server=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=3s','52s',TRUST_PY,'-I','-B',str(HOME/'pi4/bin/hioc-availability-adapter.py'),'--home',str(HOME),'--configuration',str(CONTROL/'backend.json'),'--serve'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,pass_fds=(lock_fd,))
        end=time.monotonic()+8
        while time.monotonic()<end and server.poll() is None:
            if listening(server,address):break
            time.sleep(.2)
        require(server.poll() is None and listening(server,address),'BUSY')
        cmd=['/usr/bin/timeout','--signal=TERM','--kill-after=3s','43s','/usr/bin/sudo','-n','/usr/bin/setpriv','--reuid=1000','--regid=1000','--init-groups','--bounding-set=-all,+net_raw','--inh-caps=-all,+net_raw','--ambient-caps=-all,+net_raw','--no-new-privs',TRUST_PY,'-I','-B',str(HOME/'pi4/bin/hioc-pe75-collect-once.py'),'--collect-authorized-round',str(PREP/'source.bounded.json'),epoch]
        started=True
        child=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=49,start_new_session=True)
        result=strict_json(child.stdout,limit=4096,depth=3)
    except Exception:
        result={'result':'UNCERTAIN' if started else 'NO_SUBMISSION'}
    finally:
        if server is not None:close_owned(server)
    # Never admit an ACK if the exact private listener did not close.
    require(not subprocess.check_output(['/usr/bin/ss','-H','-ltn','sport = :18443'],timeout=3).strip(),'BUSY')
    return result


def legacy(lock_fd):
    # Original outer incident lock, never nested with the PE-7 entry point.
    return subprocess.run(['/usr/bin/flock','-n','/tmp/hioc-incident-engine.lock',PYTHON,'-I','-B',str(HOME/'pi4/bin/hioc-incident-engine-v2.py')],stdin=subprocess.DEVNULL,pass_fds=(lock_fd,)).returncode


def main():
    if sys.argv[1:]!=['--run-authorized-cycle']:
        print('PE75_RECURRING=DISABLED');return 2
    require(os.getuid()==os.geteuid()==1000,'FORBIDDEN')
    with cycle_lock(CONTROL/'cycle.lock') as fd:
        if fd is None:print('PE75_CYCLE=OVERLAP_SKIPPED');return 0
        try:address=verify_config()
        except Exception:
            # Do not let source/config drift disable the existing incident engine.
            print('PE75_CONFIGURATION_UNCONFIRMED_LEGACY_ONLY',flush=True);return legacy(fd)
        boot=uuid.UUID(Path('/proc/sys/kernel/random/boot_id').read_text().strip()).hex
        def admit(epoch):
            state=validate_state(strict_json(PolicyStore(HOME).read_bytes(HOME/'state/incidents/pe7.json'),limit=16777216,depth=24))
            epoch_admissible(state,epoch)
        def engine(receipt):
            try:verify_config()
            except Exception:return legacy(fd)
            return subprocess.run([PYTHON,'-I','-B',str(HOME/'pi4/bin/hioc-incident-engine-v2.py'),'--pe7-recurring-cycle',receipt],stdin=subprocess.DEVNULL,pass_fds=(fd,)).returncode
        value=execute_cycle(Journal(CONTROL/'journal.json'),boot=boot,slot=int(time.time())//60,tick=time.monotonic_ns(),epoch_factory=lambda:uuid.uuid4().hex,admit=admit,source=lambda e:source_once(e,fd,address),engine=engine)
        print(json.dumps(value,sort_keys=True),flush=True)
        return value['engine'] or 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:print('PE75_CYCLE=FAIL_CLOSED',file=sys.stderr);raise SystemExit(1)
