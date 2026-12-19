"""PE-7.4 bounded PI3 ingress: existing mTLS/signed protocol, no new listener.

The opaque scope is the exact owner-accepted Phase 7B.1 mapping. This module
neither provisions credentials nor creates policies, schedules or incidents.
"""
from datetime import datetime, timedelta, timezone
import hmac
import http.client
import ssl
import uuid
from pathlib import Path

from .availability import validate_observation, validate_profile
from .availability_contract import (asset_id, canonical, digest, hex_digest, identifier,
                                    keys, require, strict_json, time_text, uuid4)
from .availability_network import SOURCE
from .availability_protocol import ObservationTrust, peer_public_key_sha256, sign
from .availability_server import private_file

MAPPING = '2cb41980d20af5ba33daf9104d8b31bf4f418e34ec9b525a7886844ad99a411e'
TARGET = '7ff417d97761bf022d39772bdf6fa61e65665acc560cf5787dec1651d73194e9'
PEER = '204d2173f0536afb0c6606e3a967dcad81ac98584e783cf612aee7e6c8b4fb49'
COHORT = frozenset((TARGET, PEER))
ROUTE = '/pe7/v1/observations'


def validate_scope(asset_ids, profile):
    require(len(asset_ids) == len(set(asset_ids)) == 2, 'FORBIDDEN')
    require({digest(asset_id(key)) for key in asset_ids} == COHORT, 'FORBIDDEN')
    validate_local_profile(profile)


def validate_local_profile(profile):
    validate_profile(profile)
    expected = dict(schema_version='1.0', profile_id='pi3_targeted_candidate_v1', revision=1,
        enabled_sources=[SOURCE], source_definitions={SOURCE:dict(source_id=SOURCE,kind='network',
        expected_report_seconds=60,allowed_jitter_seconds=15,max_age_seconds=90,
        positive_meanings=['MATCHING_ARP_OR_ICMP'],negative_meanings=['CONTROLLED_DUAL_NONRESPONSE'],
        physical_device_authority=True,mapping_revision=1,mapping_sha256=MAPPING)},
        evaluation_interval_seconds=60,negative_confirmations=3,recovery_confirmations=2,
        grace_seconds=120,reminder_interval_seconds=None)
    require(profile == expected, 'FORBIDDEN')
    return profile


def require_distinct(first, second):
    require(first['issuer'] != second['issuer'] and first['client_spki_sha256'] != second['client_spki_sha256'] and
            not hmac.compare_digest(Path(private_file(first['assertion_key_file'],secret=True)).read_bytes(),
                                    Path(private_file(second['assertion_key_file'],secret=True)).read_bytes()),'TRUST_INVALID')


def local_trust(configuration, issuer, key_id, profiles):
    """Resolve only a separately granted local service, re-reading private keys.

    The local grant cannot alias any HA operator or HA observation identity, key,
    or certificate. A disabled/missing/replaced grant cannot admit observations.
    """
    entry = configuration['local_observation_trust']
    keys(entry, ('issuer','key_id','assertion_key_file','client_spki_sha256','sources','enabled'))
    require(entry['enabled'] is True and uuid4(entry['issuer']) == issuer and
            identifier(entry['key_id']) == key_id, 'TRUST_INVALID')
    pin = hex_digest(entry['client_spki_sha256'])
    secret = Path(private_file(entry['assertion_key_file'], secret=True)).read_bytes()
    require(len(secret) == 32, 'TRUST_INVALID')
    sources = entry['sources']
    require(type(sources) is dict and len(sources) == 2 and
            all(value == [SOURCE] for value in sources.values()), 'FORBIDDEN')
    validate_scope(list(sources), profiles(next(iter(sources))))
    for key in sources:
        validate_local_profile(profiles(key))
    for other in configuration['issuer_trusts'] + configuration['observation_trusts']:
        require_distinct(entry,other)
    return ObservationTrust(issuer,key_id,secret,pin,{k:frozenset(v) for k,v in sources.items()},True)


def validate_batch(rows):
    # Both selected bindings, same actual assessment, no independent negative
    # authority for the device qualified only as a positive peer control.
    require(type(rows) is list and len(rows) == 2, 'FORBIDDEN')
    require({digest(asset_id(row['asset_id'])) for row in rows} == COHORT, 'FORBIDDEN')
    require(all(validate_observation(row)['source_id'] == SOURCE for row in rows), 'FORBIDDEN')
    require(all(len({row[field] for row in rows}) == 1 for field in
                ('source_epoch','observed_at','collected_at','source_sha256','authority_ref')),'FORBIDDEN')
    require(all(row['evidence_kind'] != 'NEGATIVE' or digest(row['asset_id']) == TARGET
                for row in rows),'FORBIDDEN')
    if any(row['evidence_kind'] == 'NEGATIVE' for row in rows):
        require(any(digest(row['asset_id']) == PEER and row['evidence_kind'] == 'POSITIVE'
                    for row in rows),'FORBIDDEN')


def send_round(address, port, context, server_pin, issuer, key_id, secret, rows, profile,
               *, clock=lambda: datetime.now(timezone.utc)):
    """One submission, no retry, after an exact-scope bounded assessment."""
    validate_scope([row['asset_id'] for row in rows],profile)
    validate_batch(rows)
    require(context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname and
            context.minimum_version >= ssl.TLSVersion.TLSv1_2,'TRUST_INVALID')
    require(type(port) is int and port == 18443,'FORBIDDEN')
    now = clock()
    payload = dict(observations=rows)
    assertion = dict(issuer=uuid4(issuer),key_id=identifier(key_id),audience='hioc.pe7.observation',
        request_id=uuid.uuid4().hex,issued_at=time_text(now),expires_at=time_text(now+timedelta(seconds=30)),
        method='POST',path=ROUTE,payload_sha256=digest(payload))
    raw = canonical(sign(assertion,payload,secret))
    connection = http.client.HTTPSConnection(address,port,context=context,timeout=5,source_address=(address,0))
    try:
        connection.connect()
        require(hmac.compare_digest(peer_public_key_sha256(connection.sock.getpeercert(binary_form=True)),
                                    hex_digest(server_pin)),'TRUST_INVALID')
        connection.request('POST',ROUTE,raw,{'Content-Type':'application/json'})
        response = connection.getresponse()
        receipt = strict_json(response.read(8193),limit=8192,depth=3)
        require(response.status == 200 and receipt == dict(schema_version='1.0',result='observations_received',
                observation_count=2),'SUBMISSION_NOT_CONFIRMED')
        return receipt
    finally:
        connection.close()
