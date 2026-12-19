#!/usr/bin/env python3
"""Operator-only, finite Phase 7B.1 qualification. Never touches production state."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from hioc.availability import evaluate
from hioc.availability_contract import digest, require, time_text
from hioc.availability_network import assessment, read_snapshot, ROUND_LIMIT


def timed_out(_signum, _frame):
    raise TimeoutError('ASSESSMENT_DEADLINE')


def run(args):
    addresses = (args.target, args.peer)
    snapshot = lambda: read_snapshot(args.inventory, args.leases, addresses, args.interface, args.gateway)
    initial = snapshot()
    require(initial.targets[0].mac == args.target_mac.lower(), 'TARGET_IDENTITY_MISMATCH')
    # This deliberately local, ephemeral policy exercises the existing evaluator.
    # It does not read, create or enable Asset policy.
    epoch, store_epoch = uuid.uuid4().hex, uuid.uuid4().hex
    policies = [dict(asset_id=b.key, store_epoch=store_epoch, revision=1,
                     expected_availability=True, infrastructure_device=None, infrastructure_type=None)
                for b in initial.targets]
    prior = [None, None]
    history = []
    previous_start = None

    def round_(stage, expected, case_open=False, spaced=False):
        nonlocal previous_start
        if spaced:
            target = previous_start + 61
            time.sleep(max(0, target-time.monotonic()))
            require(60 <= time.monotonic()-previous_start <= 75, 'CADENCE_MISSED')
        previous_start = time.monotonic()
        signal.alarm(ROUND_LIMIT)
        try:
            profile, rows, metrics = assessment(initial, snapshot, epoch)
        finally:
            signal.alarm(0)
        now = time_text(datetime.now(timezone.utc))
        states = []
        for i, row in enumerate(rows):
            result = evaluate(policies[i], 'strong', profile, [row], prior[i], now, case_open=case_open and i == 0)
            prior[i] = result['state']
            states.append(result['availability_state'])
        receipt = dict(stage=stage, observed_at=rows[0]['observed_at'], collected_at=rows[0]['collected_at'],
                       evaluated_at=now, samples=[r['sample_id'] for r in rows],
                       source_sha256=[r['source_sha256'] for r in rows],
                       evidence=[r['evidence_kind'] for r in rows], reasons=[r['reason_code'] for r in rows],
                       states=states, counts=[dict(negative=s['negative_count'], positive=s['positive_count']) for s in prior],
                       **metrics)
        history.append(receipt)
        print(json.dumps(receipt, sort_keys=True), flush=True)
        require(states == expected and 'REPLY' in metrics['gateway'] and
                metrics['completed_requests'] == 6 and metrics['duration_seconds'] <= ROUND_LIMIT, 'NATIVE_EXPECTATION_NOT_MET')

    print(json.dumps(dict(qualification='PE7_PHASE7B1_CANDIDATE', mapping_sha256=initial.profile()
                          ['source_definitions']['pi3_targeted_network_v1']['mapping_sha256'],
                          target_ref=digest(initial.targets[0].key), peer_ref=digest(initial.targets[1].key),
                          production_mutated=False, maximum_rounds=6 if args.controlled else 1, maximum_requests=36 if args.controlled else 6)), flush=True)
    round_('BASELINE',['AVAILABLE','AVAILABLE'])
    if not args.controlled:
        print('BASELINE_PASS_ONLY; NEGATIVE_AND_RECOVERY_NOT_QUALIFIED', flush=True)
        return
    print('Disconnect ONLY the selected test target safely; keep PI3, gateway and peer connected.', flush=True)
    disconnected = True
    try:
        require(input('Press Enter after disconnecting, or type STOP: ').strip() == '', 'OPERATOR_STOP')
        round_('NEGATIVE_1',['DEGRADED','AVAILABLE'])
        round_('NEGATIVE_2',['DEGRADED','AVAILABLE'], spaced=True)
        round_('NEGATIVE_3',['OFFLINE','AVAILABLE'], spaced=True)
        print('Restore the selected target to its original powered/connected condition.', flush=True)
        require(input('Press Enter when the device has had its normal reconnect time, or type STOP: ').strip() == '', 'OPERATOR_STOP')
        disconnected = False
        round_('RECOVERY_1',['RECOVERING','AVAILABLE'], case_open=True)
        round_('RECOVERY_2',['AVAILABLE','AVAILABLE'], case_open=True, spaced=True)
    finally:
        if disconnected:
            print('STOP: restore the selected test target to its original condition.', flush=True)
    print(json.dumps(dict(result='NATIVE_CANDIDATE_PASS', rounds=len(history),
                          evidence_sha256=digest(history), production_mutated=False,
                          recurring_activation=False, policy_installed=False)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', required=True)
    parser.add_argument('--leases', required=True)
    parser.add_argument('--interface', required=True)
    parser.add_argument('--gateway', required=True)
    parser.add_argument('--target', required=True)
    parser.add_argument('--target-mac', required=True)
    parser.add_argument('--peer', required=True)
    parser.add_argument('--controlled', action='store_true',
                        help='Opt into explicit six-round disconnect/recovery qualification')
    args = parser.parse_args()
    signal.signal(signal.SIGALRM, timed_out)
    try:
        signal.alarm(ROUND_LIMIT)
        run(args)
    except (Exception, KeyboardInterrupt) as error:
        # Fixed error labels; never dump private inventory or raw packet content.
        print(json.dumps(dict(result='STOP_NOT_QUALIFIED', error=getattr(error, 'code', type(error).__name__),
                              production_mutated=False)), flush=True)
        return 1
    finally:
        signal.alarm(0)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
