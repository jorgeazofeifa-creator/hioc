#!/usr/bin/env python3
"""Explicit finite PE-7.4 source session; no policy edits, evaluator or schedule."""
import argparse
import json
from pathlib import Path
import signal
import ssl
import sys
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib'))
from hioc.availability_contract import digest, hex_digest, identifier, keys, require, strict_json, uuid4
from hioc.availability_local_source import TARGET, validate_scope, send_round
from hioc.availability_network import assessment, read_snapshot, ROUND_LIMIT
from hioc.availability_server import private_file


def timed_out(_signum,_frame):
    raise TimeoutError('SESSION_DEADLINE')


def run(config):
    keys(config,('enabled','inventory','leases','interface','gateway','target','peer',
                 'server_address','server_pin','ca_file','client_certificate','client_key',
                 'assertion_key_file','issuer','key_id'))
    require(config['enabled'] is True,'FORBIDDEN')
    require(all(Path(config[field]).is_absolute() for field in ('inventory','leases')))
    context=ssl.create_default_context(cafile=private_file(config['ca_file']))
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(private_file(config['client_certificate']),private_file(config['client_key'],secret=True))
    secret=Path(private_file(config['assertion_key_file'],secret=True)).read_bytes()
    require(len(secret)==32,'TRUST_INVALID'); uuid4(config['issuer']); identifier(config['key_id']); hex_digest(config['server_pin'])
    snapshot=lambda: read_snapshot(config['inventory'],config['leases'],(config['target'],config['peer']),config['interface'],config['gateway'])
    signal.alarm(ROUND_LIMIT)
    try: initial=snapshot()
    finally: signal.alarm(0)
    profile=initial.profile()
    validate_scope([item.key for item in initial.targets],profile)
    require(digest(initial.targets[0].key)==TARGET and initial.local_ip==config['server_address'],'FORBIDDEN')
    epoch=uuid.uuid4().hex
    print(json.dumps(dict(result='READY_BOUNDED_SOURCE_SESSION',maximum_rounds=6,maximum_requests=36,recurring=False)),flush=True)
    previous=None
    for count in range(1,7):
        choice=input('Type NEXT to authorize one assessment and submission, or STOP: ').strip()
        if choice!='NEXT':
            print('STOP_SOURCE_SESSION',flush=True);return 0
        if previous is not None:
            # Manual pauses are allowed; never issue bursts/catch-up requests.
            time.sleep(max(0,previous+60-time.monotonic()))
        previous=time.monotonic()
        signal.alarm(ROUND_LIMIT)
        try: current,rows,metrics=assessment(initial,snapshot,epoch)
        finally: signal.alarm(0)
        require(current==profile,'FORBIDDEN')
        # Submission has a separate finite deadline (TLS + response). No retry
        # even after uncertain acknowledgement; operator inspects persisted state.
        signal.alarm(15)
        try:
            send_round(initial.local_ip,18443,context,config['server_pin'],config['issuer'],config['key_id'],secret,rows,profile)
        finally: signal.alarm(0)
        print(json.dumps(dict(result='OBSERVATIONS_RECEIVED',round=count,completed_requests=metrics['completed_requests'],
            evidence=[row['evidence_kind'] for row in rows],sample_ids=[row['sample_id'] for row in rows],
            observed_at=rows[0]['observed_at'],receipt_sha256=digest(rows)),sort_keys=True),flush=True)
    print('STOP_SOURCE_SESSION_LIMIT',flush=True)
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration',required=True)
    parser.add_argument('--submit',action='store_true')
    args=parser.parse_args()
    if not args.submit:
        print('TARGETED_SOURCE=DISABLED');return 0
    signal.signal(signal.SIGALRM,timed_out)
    try:
        return run(strict_json(Path(private_file(args.configuration)).read_bytes(),limit=8192,depth=3))
    except (Exception,KeyboardInterrupt):
        print('STOP_SOURCE_SESSION_UNCONFIRMED_NO_RETRY; inspect state and restore any disconnected test target',flush=True);return 1
    finally: signal.alarm(0)


if __name__=='__main__': raise SystemExit(main())
