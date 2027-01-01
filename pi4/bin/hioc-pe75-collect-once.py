#!/usr/bin/env python3
"""One explicit bounded source child. No scheduler, policy or engine mutation."""
import json, os, signal, ssl, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
from hioc.availability_contract import digest, hex_digest, identifier, keys, require, strict_json, uuid4
from hioc.availability_network import read_snapshot, ROUND_LIMIT
from hioc.availability_local_source import send_round, TARGET
from hioc.availability_recurrence import collect_one, batch_digest
from hioc.availability_server import private_file


def check_capability():
    require(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'FORBIDDEN')
    status=dict(line.strip().split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
    require(all(int(status[k].strip(),16)==1<<13 for k in ('CapEff','CapPrm','CapAmb','CapBnd')) and status['NoNewPrivs'].strip()=='1','FORBIDDEN')


def alarm(_a,_b):raise TimeoutError('DEADLINE')


def collect_and_submit(config,epoch,before_submit):
    keys(config,('enabled','inventory','leases','interface','gateway','target','peer','server_address','server_pin','ca_file','client_certificate','client_key','assertion_key_file','issuer','key_id'))
    require(config['enabled'] is True and all(Path(config[k]).is_absolute() for k in ('inventory','leases')),'FORBIDDEN')
    context=ssl.create_default_context(cafile=private_file(config['ca_file']))
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(private_file(config['client_certificate']),private_file(config['client_key'],secret=True))
    secret=Path(private_file(config['assertion_key_file'],secret=True)).read_bytes()
    require(len(secret)==32,'TRUST_INVALID');uuid4(config['issuer']);identifier(config['key_id']);hex_digest(config['server_pin'])
    snapshot=lambda:read_snapshot(config['inventory'],config['leases'],(config['target'],config['peer']),config['interface'],config['gateway'])
    signal.alarm(ROUND_LIMIT+3)
    try:
        initial=snapshot();require(initial.local_ip==config['server_address'] and digest(initial.targets[0].key)==TARGET,'FORBIDDEN')
        profile,rows,metrics=collect_one(initial,snapshot,epoch)
    finally:signal.alarm(0)
    # Submission uncertainty is distinguishable from a known pre-submission failure.
    before_submit()
    signal.alarm(12)
    try:
        send_round(initial.local_ip,18443,context,config['server_pin'],config['issuer'],config['key_id'],secret,rows,profile)
        return dict(result='ACK',epoch=epoch,batch_sha256=batch_digest(rows),completed_requests=metrics['completed_requests'])
    except Exception:
        return dict(result='UNCERTAIN')
    finally:signal.alarm(0)


def main():
    if len(sys.argv)!=4 or sys.argv[1]!='--collect-authorized-round':
        print('PE75_COLLECTOR=DISABLED');return 2
    signal.signal(signal.SIGALRM,alarm)
    entered=[False]
    try:
        check_capability();cfg=strict_json(Path(private_file(sys.argv[2])).read_bytes(),limit=8192,depth=3)
        result=collect_and_submit(cfg,uuid4(sys.argv[3]),lambda:entered.__setitem__(0,True))
    except Exception:
        # Exceptions outside the submission boundary prove no submission attempt.
        result=dict(result='UNCERTAIN' if entered[0] else 'NO_SUBMISSION')
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
