#!/usr/bin/env python3
"""Disabled PE75 payload only. No configuration, capabilities, cron or HA changes."""
import hashlib,json,os,subprocess,sys,types
from pathlib import Path,PurePosixPath

BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
CANDIDATE='86dcc06d9eed6ad0d6d70cbc174c46ac7d8089d7'
PREFLIGHT='9bdbddb183eb65a66b8c7830e1d72ea5f3d91ec3'
SOURCE=Path('/home/jazofv1/hioc-release-source')
ROOT=Path('/home/jazofv1/hioc')
TX='backups/pe75-recurring-delivery-v1'
CRON='3f56b904fc1dd40ccbfa3fdd61cb910c4d215e9ac28a9bf2dcdf3721c73b62a9'
FILES={
 'pi4/lib/hioc/availability_recurrence.py':(0o600,None,'eb1aeaad70de260e0aeb288e7e0b5e4aedd57967de5ab1a98e14898f75a49dac'),
 'pi4/bin/hioc-pe75-collect-once.py':(0o700,None,'beee4019e0c08d371a0a1f7d2459e420d627e219015fca8dce5988897e6aebd0'),
 'pi4/bin/hioc-pe75-recurring-cycle.py':(0o700,None,'0527297ddb0c8a823a5aa0d65adb245599e8eb3365b89ea0615571a79eab9f9a'),
 'pi4/bin/hioc-incident-engine-v2.py':(0o755,'ac6c9cb4b58c618a0b2ab1113ca595a3990ee2ab26dead7ee75643dbd597fc49','b28b5ce968570617b359e9996830b4de96220da856873b014e30ff71238b2007'),
}
class Stop(ValueError):pass
def need(ok,reason):
    if not ok:raise Stop(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=30)
def load(ref,path,expected):
    raw=git('show',ref+':'+path);need(sha(raw)==expected,'TOOL_IDENTITY')
    m=types.ModuleType(path.replace('/','_'));m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,path,'exec'),m.__dict__)
    return m

def name(kind,p):return TX+'/'+kind+'-'+p.replace('/','_')

def main(action):
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_BASELINE')
    git('merge-base','--is-ancestor',BASE,CANDIDATE)
    p=load(PREFLIGHT,'tools/pe75_operational_preflight.py','1ab7020a891735da4a9fa0bc900408789ed1bd7a3b6cec81b5bb617e9b3e2cd0')
    fsmod=load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    prior=load(BASE,'tools/pe74_source_delivery.py','2c22ddfbb2d2d75223fe0e8151b62664cddc849d71cac40b62c930596ed52178')
    locks=load(BASE,'tools/pe74_resume_delivery.py','34ea54b01cdd3b8eb48698784635409958f007f92a30c16a44086e2ad2448fae')
    fsmod.TX=TX;fs=fsmod.NativeFS(ROOT)
    payload={k:git('show',CANDIDATE+':'+k) for k in FILES}
    for k,v in payload.items():need(sha(v)==FILES[k][2],'PAYLOAD_DRIFT');compile(v,k,'exec')
    dependencies=set(p.RUNTIME)-set(FILES)
    dependencies.update(('pi4/lib/hioc/asset_policy.py','pi4/lib/hioc/assets.py','pi4/lib/hioc/availability_contract.py','pi4/lib/hioc/availability_incidents.py','pi4/lib/hioc/__init__.py','pi4/lib/hioc/home_assistant_association.py','pi4/lib/hioc/service_association.py'))
    exact={k:sha(git('show',BASE+':'+k)) for k in dependencies}
    exact['pi4/lib/hioc/inventory.py']='df1dc4e2de7d8d77b54acdcb3f340281ead6cc03d74a73ad59b2864b03564503'
    def invariant():
        need(prior.disabled()==CRON and not os.path.lexists(ROOT/'hioc_pe75_recurring_v1'),'ACTIVATION_OR_CRON_DRIFT')
        state={k:fs.snapshot(k) for k in set(p.STATE)|{'state/inventory/assets_status.json','state/inventory/assets_transaction_status.json','config/pe7_availability.json'}}
        need(all(state[k].get('sha256')==h for k,h in p.STATE.items()) and not state['config/pe7_availability.json']['exists'],'STATE_DRIFT')
        need(all(state[k]['exists'] for k in ('state/inventory/assets_status.json','state/inventory/assets_transaction_status.json')),'STATUS_MISSING')
        need(all(sha(p.read(p.PRIVATE/k,1000,private=True))==h for k,h in p.CONFIGS.items()),'CONFIG_DRIFT')
        dep={k:fs.snapshot(k) for k in exact}
        need(all(dep[k].get('sha256')==h for k,h in exact.items()),'DEPENDENCY_DRIFT')
        return dict(state=state,dependencies=dep)
    def snapshot():return {k:fs.snapshot(k,mode if old is not None else None) for k,(mode,old,new) in FILES.items()}
    def verify():
        j=json.loads(fs.read(TX+'/journal.json'))
        need(j['candidate']==CANDIDATE and j['status']=='DELIVERED_DISABLED' and j['pending'] is None and set(j['installed'])==set(FILES),'TRANSACTION_UNCONFIRMED')
        need(snapshot()==j['installed'] and invariant()==j['protected'],'READBACK_DRIFT')
        for k,(mode,old,new) in FILES.items():
            need(sha(fs.read(k,mode))==new and sha(fs.read(name('staged',k)))==new,'FINAL_PAYLOAD_DRIFT')
            if old:need(sha(fs.read(name('original',k)))==old,'BACKUP_DRIFT')
        return dict(result='PE75_DELIVERED_DISABLED',candidate=CANDIDATE,installed=len(FILES),journal_sha256=sha(fs.read(TX+'/journal.json')),protected_state_unchanged=True,cron_unchanged=True,recurring_activation=False,notifications=False,ha_restart=False,automatic_retry=False)
    if action=='deliver':
        r=p.pi3()
        need(all(r['runtime_matches'].values()) and all(r['retained_state_matches'].values()) and all(r['prepared_config_matches'].values()) and r['outbox_states']=={'CANCELLED':4} and r['cron_active'] and r['legacy_incident_status_online'] and r['mqtt_numeric_private_host'] and r['mqtt_port_valid'] and not r['pe7_active_configuration_present'] and not r['pe7_port_listening'],'NATIVE_BASELINE_DRIFT')
    with prior.common_mutex(fs),locks.state_locks() as verify_locks:
        if action=='verify':return verify()
        need(not fs.transaction_present(),'TRANSACTION_EXISTS_NO_RETRY')
        before=snapshot();protected=invariant()
        for k,(mode,old,new) in FILES.items():
            need((before[k].get('sha256')==old if old else not before[k]['exists']),'DESTINATION_DRIFT')
            path=PurePosixPath(k);need(not fs.snapshot(str(path.parent/('.pe73-delivery-'+path.name)))['exists'],'STAGING_COLLISION')
        fs.mkdir_tx()
        j=dict(candidate=CANDIDATE,status='PREPARING',before=before,protected=protected,installed={},pending=None)
        fs.journal(j)
        for k,(mode,old,new) in FILES.items():
            if old:fs.write_new(name('original',k),fs.read(k,mode));need(sha(fs.read(name('original',k)))==old,'BACKUP_DRIFT')
            fs.write_new(name('staged',k),payload[k])
        j['status']='INSTALLING';fs.journal(j)
        for k,(mode,old,new) in FILES.items():
            verify_locks();need(snapshot()=={**before,**j['installed']} and invariant()==protected,'TRANSACTION_DRIFT')
            raw=fs.read(name('staged',k));need(sha(raw)==new,'STAGED_DRIFT')
            j['pending']=k;fs.journal(j)
            j['installed'][k]=fs.publish(k,raw,before[k],mode)
            j['pending']=None;fs.journal(j)
        verify_locks();need(snapshot()==j['installed'] and invariant()==protected,'FINAL_DRIFT')
        j['status']='DELIVERED_DISABLED';fs.journal(j)
        return verify()

if __name__=='__main__':
    try:
        need(sys.argv[1:] in (['deliver'],['verify']),'ACTION')
        print(json.dumps(main(sys.argv[1]),sort_keys=True),flush=True)
    except (Exception,KeyboardInterrupt) as error:
        print(json.dumps(dict(result='STOP_PE75_DISABLED_DELIVERY_REVIEW_REQUIRED',error=str(error) if isinstance(error,Stop) else type(error).__name__,transaction=TX,automatic_retry=False,recurring_activation=False)),flush=True)
        raise SystemExit(1)
