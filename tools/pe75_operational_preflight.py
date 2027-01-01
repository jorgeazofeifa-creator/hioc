#!/usr/bin/env python3
"""Current PE-7.5 engineering admission; read-only, no probes or service calls that mutate.
Outputs hashes/counts/flags only; never crontab commands, credentials, entity lists or IDs.
No result represents activation authority or acceptance.
"""
import hashlib, ipaddress, json, os, re, stat, subprocess, sys, time, types
from pathlib import Path

BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
PRIVATE=ROOT/'hioc_pe74_targeted_v1'
CONFIGS={'backend.bounded.json':'529162a5443341444c67ca5df42f84fe78cba998da22fbb67b0c5e754d2f1c85',
         'source.bounded.json':'40d3e55f26586b6fda7f2fd2d76f200440e894102b00f38c0b61d969e1aba679',
         'engine.bounded.json':'e51a632f9b9e01283d0a8431b6b2e13d1dfeea6fb53c139e198127098571365e'}
STATE={'state/inventory/assets.json':'3cda0989306aeb8ef4534b16abb72fee8940c17e5eaf41e16e2c2f6c1a41b6b0',
       'state/incidents/pe7.json':'2ffc04f201508213c15591f491827eed634a535c96d846f164e80f5f8b4aab13',
       'state/incidents/pe7/observations.json':'3dc320a68e31fcc737abcdc9c7b0a194172dc6911b48a51f996525b79b18f980'}
RUNTIME=('pi4/bin/hioc-incident-engine-v2.py','pi4/bin/hioc-submit-targeted-network.py','pi4/bin/hioc-availability-adapter.py',
         'pi4/lib/hioc/availability_network.py','pi4/lib/hioc/availability_local_source.py','pi4/lib/hioc/availability.py',
         'pi4/lib/hioc/availability_observation.py','pi4/lib/hioc/availability_protocol.py','pi4/lib/hioc/availability_server.py','pi4/lib/hioc/mqtt.py')
MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_CONFIG='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
HA_MODULE='34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7'
class Stop(ValueError):pass

def need(x,c):
    if not x:raise Stop(c)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def command(args,*,cwd=None):
    return subprocess.run(args,cwd=cwd,capture_output=True,timeout=15,check=True).stdout

def read(path,owner,limit=16777216,private=False):
    need(not any(p.is_symlink() for p in (path,*path.parents)),'UNSAFE_PATH')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==owner and not a.st_mode&0o022,'UNSAFE_FILE')
        if private:need(stat.S_IMODE(a.st_mode)==0o600,'PRIVATE_MODE')
        with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(limit+1)
        b=os.fstat(fd);c=path.lstat()
        fp=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode,x.st_uid,x.st_gid,x.st_nlink)
        need(len(raw)==a.st_size<=limit and fp(a)==fp(b)==fp(c),'UNSTABLE_FILE')
        return raw
    finally:os.close(fd)

def cron_projection(raw):
    lines=[x for x in raw.decode().splitlines() if x.strip() and not x.lstrip().startswith('#')]
    incident=[x for x in lines if 'hioc-incident-engine-v2.py' in x]
    rows=[]
    for x in incident:
        parts=x.split(None,5)
        rows.append(dict(line_sha256=sha(x.encode()),one_minute_schedule=parts[:5]==['*/1','*','*','*','*'] or parts[:5]==['*']*5,
                         external_flock='flock' in x,expected_lock='/tmp/hioc-incident-engine.lock' in x,
                         pe7_cycle='--pe7-cycle' in x,absolute_expected_engine=str(ROOT/'pi4/bin/hioc-incident-engine-v2.py') in x))
    return dict(crontab_sha256=sha(raw),incident_entries=rows,other_pe7_reference_count=sum(bool(re.search(r'pe7|availability-adapter|submit-targeted-network',x,re.I)) for x in lines if x not in incident))

def config_parse(raw):
    out={}
    for line in raw.decode(errors='ignore').splitlines():
        s=line.strip()
        if s and not s.startswith('#') and '=' in s:
            key,value=s.split('=',1);out[key.strip()]=value.strip().strip('"').strip("'")
    return out

def pi3():
    need(os.getuid()==os.geteuid()==1000,'PI3_IDENTITY')
    git=lambda *a:command(['/usr/bin/git',*a],cwd=SOURCE)
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_NOT_SYNCED')
    cron=cron_projection(command(['/usr/bin/crontab','-l']))
    cron_active=command(['/usr/bin/systemctl','is-active','cron']).strip()==b'active'
    runtime={name:sha(read(ROOT/name,1000))==sha(git('show',BASE+':'+name)) for name in RUNTIME}
    private={name:sha(read(PRIVATE/name,1000,private=True))==expected for name,expected in CONFIGS.items()}
    state={name:sha(read(ROOT/name,1000,private=True))==expected for name,expected in STATE.items()}
    engine=json.loads(read(ROOT/'state/incidents/pe7.json',1000,private=True))
    counts={}
    for item in engine['outbox'].values():
        key=item['state'];need(key in ('CANCELLED','PENDING_AUTHORIZATION','AUTHORIZED','IN_FLIGHT','EXPIRED','DELIVERY_UNKNOWN','TRANSPORT_ACCEPTED','DELIVERED','FAILED_NOT_SUBMITTED'),'OUTBOX_STATE')
        counts[key]=counts.get(key,0)+1
    source_active=os.path.lexists(ROOT/'config/pe7_availability.json')
    port_active=bool(command(['/usr/bin/ss','-H','-ltn','sport = :18443']).strip())
    config={'MQTT_HOST':'localhost','MQTT_PORT':'1883'}
    for p in (Path('/home/jazofv1/pi4-tools/config/toolkit.conf'),ROOT/'config/hioc.conf'):
        if p.exists():config.update(config_parse(read(p,1000)))
    try:addr=ipaddress.ip_address(config['MQTT_HOST']);numeric_private=addr.is_private and not addr.is_unspecified
    except ValueError:numeric_private=False
    status=json.loads(read(ROOT/'state/incident_engine_status.json',1000))
    return dict(result='PE75_PI3_CURRENT_BASELINE_OBSERVED',scheduler=cron,cron_active=cron_active,runtime_matches=runtime,
                prepared_config_matches=private,retained_state_matches=state,outbox_states=counts,
                pe7_active_configuration_present=source_active,pe7_port_listening=port_active,
                mqtt_numeric_private_host=numeric_private,mqtt_port_valid=config['MQTT_PORT'].isdigit() and 0<int(config['MQTT_PORT'])<=65535,
                legacy_incident_status_online=status.get('status')=='online',legacy_status_mtime_age_seconds=round(time.time()-(ROOT/'state/incident_engine_status.json').stat().st_mtime),
                production_mutated=False,probes=0,recurring_activation=False)

def pi5():
    need(os.getuid()==os.geteuid()==0,'PI5_IDENTITY')
    path=Path('/data/.hioc-pe73-completion-'+MANIFEST[:16])/'tools/pe73_completion.py'
    raw=read(path,0,1048576);need(sha(raw)==HA_RUNNER,'TOOLKIT_DRIFT')
    c=types.ModuleType('pe75_preflight_toolkit');c.__file__=str(path);sys.modules[c.__name__]=c
    exec(compile(raw,str(path),'exec'),c.__dict__);c.toolkit(MANIFEST)
    q,b=c.environment('pi5');_,_,_,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root in ('/config','/homeassistant'),'HA_ROOT_SCOPE')
    with fs._directory('') as parent:
        fd=os.open('configuration.yaml',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        try:
            a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and (a.st_uid,a.st_gid)==(0,0) and not a.st_mode&0o022,'HA_CONFIG_SECURITY')
            fs._acl(fd);cfg=fs._read_fd(fd)
            bstat=os.fstat(fd);cstat=os.stat('configuration.yaml',dir_fd=parent,follow_symlinks=False)
            fp=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_mode,x.st_uid,x.st_gid,x.st_nlink)
            need(len(cfg)==a.st_size and fp(a)==fp(bstat)==fp(cstat),'HA_CONFIG_DRIFT');fs._acl(fd)
        finally:os.close(fd)
    module_path=b.d.FILES['homeassistant/custom_components/hioc_operator/__init__.py']
    installed=sha(fs.read(module_path,0o644))==HA_MODULE
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True);proxy.deadline=time.monotonic()+35
        services=api.call({'type':'get_services'});config=api.call({'type':'get_config'})
        states=api._request('get_states',{})
    need(type(services) is dict and type(config.get('components')) is list and type(states) is list,'HA_READ_SHAPE')
    def state(key):
        rows=[x.get('state') for x in states if type(x) is dict and x.get('entity_id')==key]
        if not rows:return 'ABSENT'
        need(len(rows)==1,'DUPLICATE_ENTITY')
        return rows[0] if rows[0] in ('on','off','unknown','unavailable') else 'OTHER'
    return dict(result='PE75_PI5_NOTIFICATION_BASELINE_OBSERVED',configuration_sha256=sha(cfg),configuration_matches_restored=sha(cfg)==HA_CONFIG,
        installed_operator_matches=installed,core_running=str(config.get('state','')).upper()=='RUNNING',mqtt_component_loaded='mqtt' in config['components'],
        hioc_operator_loaded='hioc_operator' in config['components'],operator_service_count=len(services.get('hioc_operator',{})),
        intended_notify_service_present='mobile_app_pixel_9_pro_xl' in services.get('notify',{}),notification_helper_state=state('input_boolean.hioc_incident_notifications'),
        receiver_summary_entity_present=state('sensor.hioc_pe7_incident_summary')!='ABSENT',
        production_mutated=False,restart_attempted=False,notification_sent=False,recurring_activation=False)

if __name__=='__main__':
    try:
        need(sys.argv[1:] in (['pi3'],['pi5']),'ROLE')
        print(json.dumps((pi3 if sys.argv[1]=='pi3' else pi5)(),sort_keys=True,separators=(',',':')),flush=True)
    except Exception as e:
        print(json.dumps(dict(result='STOP_PE75_READ_ONLY_PREFLIGHT',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)),flush=True)
        raise SystemExit(1)
