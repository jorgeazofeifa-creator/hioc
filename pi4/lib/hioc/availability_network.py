"""Finite Phase 7B.1 candidate; no production writer, scheduler or policy mutation."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import time
import uuid

from .availability import validate_observation, validate_profile
from .availability_contract import PolicyError, asset_id, digest, require, strict_json, time_text, timestamp, uuid4

SOURCE = 'pi3_targeted_network_v1'
PER_REQUEST = 3
ROUND_LIMIT = 25
MAC = re.compile(r'^[0-9a-f]{2}(:[0-9a-f]{2}){5}$')
STATUSES = {'REPLY', 'NO_REPLY', 'CONFLICT', 'ERROR'}


def mac_bytes(value):
    require(type(value) is str and MAC.fullmatch(value) is not None)
    result = bytes.fromhex(value.replace(':', ''))
    require(result != bytes(6) and not result[0] & 1)
    return result


def ip_bytes(value):
    parsed = ipaddress.IPv4Address(value)
    require(str(parsed) == value and not (parsed.is_multicast or parsed.is_unspecified or parsed.is_loopback))
    return parsed.packed


@dataclass(frozen=True)
class Binding:
    ip: str
    mac: str
    key: str | None

    def __post_init__(self):
        ip_bytes(self.ip)
        mac_bytes(self.mac)
        if self.key is not None:
            asset_id(self.key)
            require(self.key == 'dev_' + hashlib.sha1(self.mac.encode()).hexdigest()[:16])


def resolve_targets(inventory, leases, addresses, instant):
    """Do not deduplicate competing DHCP rows or accept retained IP-only identity."""
    require(len(addresses) == len(set(addresses)) == 2)
    for ip in addresses:
        ip_bytes(ip)
    require(type(inventory) is dict and type(inventory.get('devices')) is list)
    devices = inventory['devices']
    require(len(devices) <= 8192 and all(type(row) is dict for row in devices))
    active = []
    for line in leases.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        require(3 <= len(parts) <= 5 and parts[0].isascii() and parts[0].isdigit())
        expiry = int(parts[0])
        mac, ip = parts[1].lower(), parts[2]
        # A malformed lease file cannot establish unique ownership.
        mac_bytes(mac); ip_bytes(ip)
        if expiry == 0 or expiry > instant:
            active.append((ip, mac))
    out = []
    for ip in addresses:
        owners = [row for row in active if row[0] == ip]
        require(len(owners) == 1)
        mac = owners[0][1]
        require(sum(row[1] == mac for row in active) == 1)
        found = [r for r in devices if r.get('ip') == ip or
                 str(r.get('mac', '')).lower() == mac]
        require(len(found) == 1 and found[0].get('ip') == ip and found[0].get('mac', '').lower() == mac)
        key = found[0].get('id')
        asset_id(key)
        require(sum(r.get('id') == key for r in devices) == 1)
        out.append(Binding(ip, mac, key))
    require(len({x.key for x in out}) == len({x.mac for x in out}) == 2)
    return tuple(out)


@dataclass(frozen=True)
class Snapshot:
    boot: str
    interface: str
    local_ip: str
    local_mac: str
    gateway: Binding
    targets: tuple[Binding, Binding]

    def __post_init__(self):
        uuid4(self.boot)
        ip_bytes(self.local_ip); mac_bytes(self.local_mac)
        require(re.fullmatch(r'[A-Za-z0-9_-]{1,15}', self.interface) is not None)
        require(self.gateway.key is None and len(self.targets) == 2 and all(x.key for x in self.targets))
        items = (self.gateway, *self.targets)
        require(len({x.ip for x in items} | {self.local_ip}) == 4)
        require(len({x.mac for x in items} | {self.local_mac}) == 4)

    def profile(self):
        mapping = digest([SOURCE, self.interface, self.gateway.__dict__, [x.__dict__ for x in self.targets]])
        return validate_profile(dict(schema_version='1.0', profile_id='pi3_targeted_candidate_v1', revision=1,
            enabled_sources=[SOURCE], source_definitions={SOURCE: dict(source_id=SOURCE, kind='network',
            expected_report_seconds=60, allowed_jitter_seconds=15, max_age_seconds=90,
            positive_meanings=['MATCHING_ARP_OR_ICMP'], negative_meanings=['CONTROLLED_DUAL_NONRESPONSE'],
            physical_device_authority=True, mapping_revision=1, mapping_sha256=mapping)},
            evaluation_interval_seconds=60, negative_confirmations=3, recovery_confirmations=2,
            grace_seconds=120, reminder_interval_seconds=None))



def validate_ingress(row, definition, now):
    """Exact candidate source semantics at the existing signed ingestion boundary."""
    require(row['source_id'] == SOURCE and row['source_kind'] == 'network' and row['scope'] == 'DEVICE')
    require(definition['physical_device_authority'] is True and
            definition['positive_meanings'] == ['MATCHING_ARP_OR_ICMP'] and
            definition['negative_meanings'] == ['CONTROLLED_DUAL_NONRESPONSE'])
    observed, collected, valid = (timestamp(row[k]) for k in ('observed_at','collected_at','valid_until'))
    require(observed <= collected <= now < valid and
            (collected-observed).total_seconds() <= ROUND_LIMIT and
            valid == observed+timedelta(seconds=definition['max_age_seconds']))
    if row['evidence_kind'] == 'UNKNOWN':
        require(row['reason_code'] in ('COLLECTION_FAILED_OR_BINDING_CHANGED','COLLECTION_FAILED',
                                       'CLOCK_OR_DEADLINE','IDENTITY_CONFLICT','MISSING_APPLICABLE_CONTROL'))
    else:
        require(row['collection_status'] == 'SUCCESS' and row['completeness'] == 'COMPLETE')
        require(row['reason_code'] == ('MATCHING_ARP_OR_ICMP' if row['evidence_kind'] == 'POSITIVE'
                                       else 'CONTROLLED_DUAL_NONRESPONSE'))


def advance_snapshot(previous, incoming):
    """Under the existing writer lock, never replace new evidence with older evidence."""
    if previous is None or previous == incoming:
        return
    require(timestamp(incoming['observed_at']) > timestamp(previous['observed_at']) and
            timestamp(incoming['collected_at']) >= timestamp(previous['collected_at']) and
            incoming['sample_id'] != previous['sample_id'], 'REPLAY_CONFLICT')


def bounded_read(path, limit):
    with Path(path).open('rb') as handle:
        data = handle.read(limit + 1)
    require(len(data) <= limit)
    return data


@contextmanager
def snapshot_stage(code):
    """Expose fixed diagnostic stages without private paths, values or exception text."""
    try:
        yield
    except PolicyError as error:
        if error.code != 'VALIDATION_FAILED':
            raise
        raise PolicyError(code) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, subprocess.SubprocessError):
        raise PolicyError(code) from None


def read_snapshot(inventory_path, lease_path, addresses, interface, gateway_ip):
    with snapshot_stage('INTERFACE_UNQUALIFIED'):
        require(re.fullmatch(r'[A-Za-z0-9_-]{1,15}', interface) is not None)
        ip_bytes(gateway_ip)
        # IPv4-filtered iproute2 JSON can omit link-layer fields. Obtain the
        # actual MAC independently from sysfs; never infer it from an IP.
        result = subprocess.run(['/usr/sbin/ip', '-j', '-4', 'address', 'show', 'dev', interface],
                                capture_output=True, timeout=1, check=True)
        iface = json.loads(result.stdout)
        require(type(iface) is list and len(iface) == 1 and 'UP' in iface[0]['flags'] and 'LOWER_UP' in iface[0]['flags'])
        require(iface[0].get('ifname', interface) == interface)
        local = [a for a in iface[0]['addr_info'] if a.get('family') == 'inet' and a.get('scope') == 'global']
        require(len(local) == 1)
        local_ip = local[0]['local']
        local_mac = bounded_read('/sys/class/net/'+interface+'/address', 128).decode('ascii').strip().lower()
        mac_bytes(local_mac)
        if 'address' in iface[0]:
            require(type(iface[0]['address']) is str and iface[0]['address'].lower() == local_mac,
                    'INTERFACE_MAC_CONFLICT')
        subnet = ipaddress.IPv4Interface(f"{local_ip}/{local[0]['prefixlen']}").network
        for ip in (*addresses, gateway_ip):
            require(ipaddress.IPv4Address(ip) in subnet and ipaddress.IPv4Address(ip) not in
                    (subnet.network_address, subnet.broadcast_address))
    with snapshot_stage('ROUTE_UNQUALIFIED'):
        routes = bounded_read('/proc/net/route', 65536).decode('ascii').splitlines()[1:]
        defaults = [r.split() for r in routes if r.split()[1] == '00000000' and int(r.split()[3], 16) & 1]
        require(len(defaults) == 1 and defaults[0][0] == interface and int(defaults[0][3],16) & 2)
        require(socket.inet_ntoa(bytes.fromhex(defaults[0][2])[::-1]) == gateway_ip)
    with snapshot_stage('GATEWAY_IDENTITY_UNQUALIFIED'):
        # Cache only pins the gateway identity; it never counts as a live control.
        arps = bounded_read('/proc/net/arp', 65536).decode('ascii').splitlines()[1:]
        gateway = [r.split() for r in arps if r.split()[0] == gateway_ip and r.split()[-1] == interface]
        require(len(gateway) == 1 and int(gateway[0][2],16) & 2)
        control = Binding(gateway_ip, gateway[0][3].lower(), None)
    with snapshot_stage('INVENTORY_UNQUALIFIED'):
        # Reuse accepted PE-4 age/schema and PE-5 strong-attachment validation.
        from .home_assistant_association import validate_inventory, Failure
        from .service_association import _owners, _owner_reason
        raw = bounded_read(inventory_path, 16777216)
        instant = datetime.now(timezone.utc)
        try:
            validate_inventory(raw, instant)
        except Failure:
            require(False, 'INVENTORY_UNQUALIFIED')
        inventory = strict_json(raw, limit=16777216, depth=32)
        updated = datetime.fromisoformat(inventory['updated'].replace('Z','+00:00'))
        require(updated.tzinfo is not None and updated <= instant)
        owners, macs = _owners(inventory['devices'])
    with snapshot_stage('DHCP_BINDING_UNQUALIFIED'):
        leases = bounded_read(lease_path, 1048576).decode('utf-8', 'strict')
        targets = resolve_targets(inventory, leases, addresses, time.time())
        require(all(_owner_reason(b.key, owners, macs) is None for b in targets))
    with snapshot_stage('BOOT_UNQUALIFIED'):
        boot = uuid.UUID(bounded_read('/proc/sys/kernel/random/boot_id', 128).decode('ascii').strip()).hex
    with snapshot_stage('SNAPSHOT_IDENTITY_UNQUALIFIED'):
        return Snapshot(boot, interface, local_ip, local_mac, control, targets)


def checksum(data):
    if len(data) % 2:
        data += b'\0'
    total = sum(struct.unpack(f'!{len(data)//2}H', data))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff


def request_frame(method, snap, binding, token):
    own_mac, dest_mac = mac_bytes(snap.local_mac), mac_bytes(binding.mac)
    own_ip, dest_ip = ip_bytes(snap.local_ip), ip_bytes(binding.ip)
    if method == 'ARP':
        return b'\xff'*6 + own_mac + b'\x08\x06' + struct.pack('!HHBBH', 1, 0x0800, 6, 4, 1) + own_mac + own_ip + bytes(6) + dest_ip
    require(method == 'ICMP' and len(token) == 20)
    echo = b'\x08\x00\x00\x00' + token
    echo = echo[:2] + struct.pack('!H', checksum(echo)) + echo[4:]
    header = struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(echo), int.from_bytes(token[:2],'big'), 0, 64, 1, 0, own_ip, dest_ip)
    header = header[:10] + struct.pack('!H', checksum(header)) + header[12:]
    return dest_mac + own_mac + b'\x08\x00' + header + echo


def response_status(frame, method, snap, binding, token):
    """Only addressed and correlated replies count; a mismatched identity is conflict."""
    own_mac, dest_mac = mac_bytes(snap.local_mac), mac_bytes(binding.mac)
    own_ip, dest_ip = ip_bytes(snap.local_ip), ip_bytes(binding.ip)
    if len(frame) < 14 or frame[:6] != own_mac:
        return None
    if method == 'ARP':
        if frame[12:14] != b'\x08\x06' or len(frame) < 42:
            return None
        p = frame[14:42]
        if p[14:18] != dest_ip or p[18:28] != own_mac+own_ip:
            return None
        return 'REPLY' if (p[:8] == struct.pack('!HHBBH', 1, 0x0800, 6, 4, 2) and
                           p[8:14] == frame[6:12] == dest_mac) else 'CONFLICT'
    if frame[12:14] != b'\x08\x00' or len(frame) < 42:
        return None
    p = frame[14:]
    ihl = (p[0] & 15)*4
    total = int.from_bytes(p[2:4], 'big')
    if (p[0] >> 4 != 4 or ihl < 20 or total != ihl+4+len(token) or total > len(p) or
            p[9] != 1 or p[12:20] != dest_ip+own_ip):
        return None
    echo = p[ihl:total]
    if echo[4:] != token:
        return None
    return 'REPLY' if (frame[6:12] == dest_mac and echo[:2] == b'\x00\x00' and
                       checksum(echo) == 0 and checksum(p[:ihl]) == 0 and
                       not int.from_bytes(p[6:8],'big') & 0xbfff) else 'CONFLICT'


def probe(snap, binding, method, deadline):
    token = os.urandom(20)
    started = datetime.now(timezone.utc)
    statuses = set()
    # One raw Ethernet request. No kernel neighbor resolution or ping retries.
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as sock:
        sock.bind((snap.interface, 0))
        end = time.monotonic()+PER_REQUEST
        require(end <= deadline)
        sock.settimeout(max(0.001, end-time.monotonic()))
        frame = request_frame(method, snap, binding, token)
        require(sock.send(frame) == len(frame))
        while time.monotonic() < end:
            sock.settimeout(max(0.001, end-time.monotonic()))
            try:
                packet, addr = sock.recvfrom(65536)
            except socket.timeout:
                break
            if addr[2] == socket.PACKET_OUTGOING:
                continue
            status = response_status(packet, method, snap, binding, token)
            if status:
                statuses.add(status)
        # Keep the whole response window open to catch competing replies.
    finished = datetime.now(timezone.utc)
    return dict(method=method, status='CONFLICT' if 'CONFLICT' in statuses else
                'REPLY' if 'REPLY' in statuses else 'NO_REPLY',
                started=time_text(started), finished=time_text(finished), request=digest(token.hex()))


def assessment(initial, snapshot, epoch, *, probe_fn=probe, clock=lambda: datetime.now(timezone.utc),
               monotonic=time.monotonic):
    """Collect one six-request maximum assessment, returning existing PE-7 rows only.

    All output remains caller memory; no sink, credentials, locks or writes.
    A profile is a candidate fixture, not an installed production configuration.
    """
    uuid4(epoch)
    start, tick = clock(), monotonic()
    deadline = tick + ROUND_LIMIT
    records = {}
    previous_finish = start
    failure = None
    diagnostic = None
    try:
        require(snapshot() == initial, 'BINDING_CHANGED')
        for binding in (initial.gateway, *initial.targets):
            for method in ('ARP', 'ICMP'):
                require(monotonic() + PER_REQUEST <= deadline)
                row = probe_fn(initial, binding, method, deadline)
                require(row['method'] == method and row['status'] in STATUSES)
                opened, closed = timestamp(row['started']), timestamp(row['finished'])
                require(previous_finish <= opened <= closed <= clock())
                require((closed-opened).total_seconds() <= PER_REQUEST+1)
                previous_finish = closed
                records[(binding.ip, method)] = row
        require(snapshot() == initial, 'BINDING_CHANGED')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        failure = 'COLLECTION_FAILED_OR_BINDING_CHANGED'
        diagnostic = error.code if isinstance(error, PolicyError) else type(error).__name__
    collected = clock()
    elapsed = monotonic()-tick
    if elapsed > ROUND_LIMIT or elapsed < 0 or abs((collected-start).total_seconds()-elapsed) > 1:
        failure = 'CLOCK_OR_DEADLINE'
        diagnostic = 'CLOCK_OR_DEADLINE'
    if collected < start or collected < previous_finish:
        # Do not manufacture a valid timestamp after clock reversal.
        raise ValueError('CLOCK_REVERSED')
    profile = initial.profile()
    definition = profile['source_definitions'][SOURCE]
    authority = digest([SOURCE, definition['mapping_revision'], definition['mapping_sha256']])

    def statuses(binding):
        return [records.get((binding.ip, method), {}).get('status', 'ERROR') for method in ('ARP','ICMP')]

    def positive(binding):
        kinds = statuses(binding)
        return 'REPLY' in kinds and all(x in ('REPLY','NO_REPLY') for x in kinds)

    output = []
    for binding, peer in (initial.targets, initial.targets[::-1]):
        kinds = statuses(binding)
        complete = failure is None and 'ERROR' not in kinds
        if not complete:
            evidence, reason = 'UNKNOWN', failure or 'COLLECTION_FAILED'
        elif 'CONFLICT' in kinds:
            evidence, reason = 'UNKNOWN', 'IDENTITY_CONFLICT'
        elif positive(binding):
            evidence, reason = 'POSITIVE', 'MATCHING_ARP_OR_ICMP'
        elif kinds == ['NO_REPLY', 'NO_REPLY'] and positive(initial.gateway) and positive(peer):
            evidence, reason = 'NEGATIVE', 'CONTROLLED_DUAL_NONRESPONSE'
        else:
            evidence, reason = 'UNKNOWN', 'MISSING_APPLICABLE_CONTROL'
        # Opening timestamp is conservative: it never renews older control evidence.
        trace = [dict(binding=digest(ip), **row) for (ip, _), row in records.items()]
        source_sha = digest([authority, epoch, time_text(start), time_text(collected), trace, failure])
        output.append(validate_observation(dict(schema_version='1.0', source_id=SOURCE, source_kind='network',
            asset_id=binding.key, device_id=binding.key, source_epoch=epoch,
            sample_id=digest([epoch, binding.key, source_sha]), observed_at=time_text(start),
            collected_at=time_text(collected), collection_status='SUCCESS' if complete else 'FAILED',
            completeness='COMPLETE' if complete else 'INCOMPLETE', evidence_kind=evidence,
            scope='DEVICE', authority_ref=authority, valid_until=time_text(start+timedelta(seconds=90)),
            reason_code=reason, source_sha256=source_sha)))
    return profile, output, dict(completed_requests=len(records), duration_seconds=round(elapsed,3),
                                diagnostic=diagnostic,
                                gateway=statuses(initial.gateway), target_methods=[statuses(b) for b in initial.targets])
