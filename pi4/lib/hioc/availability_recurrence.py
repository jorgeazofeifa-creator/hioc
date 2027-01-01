"""PE-7.5 pure recurring admission and bounded assessment helpers.

No scheduler, file writer, process, socket, credential or implicit activation.
Caller owns durable reservation before collection and durable completion after ACK.
"""
from __future__ import annotations

from .availability_contract import digest, integer, keys, require, uuid4
from . import availability_local_source as local
from .availability_network import assessment

PERIOD = 60
JITTER = 15
# Nanoseconds, monotonic on the same boot; UTC slots prevent catch-up and duplicate work.
NS = 1_000_000_000


def plan_round(previous, *, boot, slot, monotonic_ns, new_epoch):
    """Plan exactly one current slot, never a missed slot or an uncertain retry.

    Journal state is an external prerequisite. A RESERVED record means uncertainty
    (including interruption before submission); it must be reviewed, not overwritten.
    A normal process exit is not a logical source restart. Boot change rotates the
    epoch only after a confirmed prior outcome; missed slots retain the epoch and
    contribute zero observations. No catch-up and no observation on clock reversal.
    """
    uuid4(boot); integer(slot, 0)
    require(type(monotonic_ns) is int and 0 <= monotonic_ns < 2**63)
    if previous is not None:
        keys(previous, ('boot','slot','start_ns','epoch','outcome'))
        uuid4(previous['boot']); uuid4(previous['epoch'])
        integer(previous['slot'], 0)
        require(type(previous['start_ns']) is int and 0 <= previous['start_ns'] < 2**63)
        require(previous['outcome'] in ('RESERVED','ACK','NO_SUBMISSION'))
        if previous['outcome'] == 'RESERVED':
            return 'STOP_UNCERTAIN', None
        if slot < previous['slot']:
            return 'STOP_CLOCK_REVERSED', None
        if slot == previous['slot']:
            return 'SKIP_SLOT', None
        if previous['boot'] == boot:
            elapsed = monotonic_ns - previous['start_ns']
            if elapsed < 0:
                return 'STOP_CLOCK_REVERSED', None
            if elapsed < (PERIOD-JITTER)*NS:
                return 'SKIP_TOO_EARLY', None
            epoch = previous['epoch']
        else:
            epoch = uuid4(new_epoch())
            require(epoch != previous['epoch'])
    else:
        epoch = uuid4(new_epoch())
    return 'RESERVE', dict(boot=boot,slot=slot,start_ns=monotonic_ns,epoch=epoch,outcome='RESERVED')


def complete_round(reservation, outcome):
    """Only an exact ACK or a proven pre-submission stop can close reservation."""
    require(reservation['outcome']=='RESERVED')
    require(outcome in ('ACK','NO_SUBMISSION'))
    return dict(reservation,outcome=outcome)


def qualified_batch(profile, rows):
    """Never upgrade evidence. The positive-only peer's negative is UNKNOWN.

    Preserve the original trace digest and sample identity; only narrow the
    admitted meaning. The ingress's strict cohort and target-negative control
    checks remain mandatory and unchanged.
    """
    local.validate_scope([r['asset_id'] for r in rows],profile)
    narrowed = [dict(r) for r in rows]
    for row in narrowed:
        if digest(row['asset_id']) == local.PEER and row['evidence_kind'] == 'NEGATIVE':
            row.update(evidence_kind='UNKNOWN',reason_code='MISSING_APPLICABLE_CONTROL')
    local.validate_batch(narrowed)
    return narrowed


def collect_one(initial, snapshot, epoch, *, collector=assessment):
    """One accepted six-request assessment, no submit or retry in this helper."""
    profile = initial.profile()
    local.validate_scope([r.key for r in initial.targets],profile)
    require(digest(initial.targets[0].key)==local.TARGET,'FORBIDDEN')
    actual, rows, metrics = collector(initial,snapshot,uuid4(epoch))
    require(actual == profile,'FORBIDDEN')
    require(type(metrics['completed_requests']) is int and 0 <= metrics['completed_requests'] <= 6)
    require(all(r['source_epoch']==epoch for r in rows),'FORBIDDEN')
    return profile, qualified_batch(profile,rows), metrics


def batch_digest(rows):
    """Canonical binding to the actual observation snapshot, independent of row order."""
    local.validate_batch(rows)
    return digest(sorted(rows,key=lambda r:r['asset_id']))


def acknowledged_rows(snapshot, receipt):
    """Only use the batch whose ACK was obtained in *this* cycle."""
    from .availability_contract import hex_digest
    keys(snapshot,('schema_version','observations'))
    require(snapshot['schema_version']=='1.0')
    rows=snapshot['observations']
    require(batch_digest(rows)==hex_digest(receipt),'SUBMISSION_NOT_CONFIRMED')
    return rows


def epoch_admissible(state, epoch):
    """Do not exhaust the existing bounded retired-epoch set by probing first."""
    from .availability_network import SOURCE
    uuid4(epoch)
    for item in state['evaluations'].values():
        source=item['machine']['sources'].get(SOURCE)
        if source is not None:
            require(epoch not in source['retired_epochs'],'RETIRED_SOURCE_EPOCH')
            require(epoch==source['source_epoch'] or len(source['retired_epochs'])<16,'BUSY')
