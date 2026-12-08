# PE-7.3 Durable PI5 Provisioning and Completed-Operation Continuity

> PE-7.3 CLOSED: COMPLETE/PASS. All Operations1–9 completed with OPERATOR_SUPPLIED
> PASS/exit0 evidence. These preparation and execution instructions are retained
> historical references, not commands to rerun. Existing trust, artifacts, sessions,
> backups, journals and leases must be preserved. PE-7.4 is NOT_AUTHORIZED.
> Current authority: [final acceptance and closure](PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION.md#pe-73-final-production-evidence-acceptance-and-governance-closure).
> No installation, cleanup, migration, certificate renewal or activation is authorized.


CURRENT PI5-only correction. PE73_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED;
AUTOMATIC_RETRY=DISABLED. No Codex production access or execution.

## Accepted evidence and scope

Operations1 and2 completed successfully, as OPERATOR_SUPPLIED receipts. Operation3
failed before the missing venv could run. The current native storage receipt establishes
/root as overlay and /data as a writable ext4 bind mount with root0755 ownership.
Terminal is a0d7b954-ssh, Python3.14.10/aarch64; historical disappearance cause remains
UNKNOWN. The earlier crypto PASS is historical, not current environment availability.
No loss event, add-on update, deletion or previous execution context is fabricated.

## Persistent path and lifecycle review

| PI5 object | Durable location and policy |
| --- | --- |
| Provisioning dependencies, wheels, immutable historical helper inventory, ready seal | /data/.hioc-pe73-provision-environment-py<full.patch>-<full-source-python-sha256>; private0700 root0:0. One new tree only; no existing/partial adoption. |
| Current public execution package | /data/.hioc-pe73-completion-<exact-new-manifest-prefix>; files0600/private directories0700. All SHA256/Git objects verified. |
| Private completion session/context | session child of that exact /data toolkit; fsync and exclusive creation unchanged. Keep the package fixed through Operations3–9. |
| Client key, CSR, approved plan, signed trust packet, completion receipt | Qualified shared HA configuration's private hioc_pe73_* child; Core sees /config. Existing descriptor/owner/mode/ACL and shared-filesystem proof remain mandatory. No private key transfer to PI3/Windows. |
| Delivery journal and exact backups | Qualified shared HA configuration's backups/pe73-ha-attempt-<original-reference> namespace. No direct .storage editing; uncertainty stops. |
| Temporary downloads/venv scratch | Inside the new private /data environment; no credential files there. |
| Existing SSH authentication/known-host policy | Existing add-on facilities only; strict host keys and noninteractive SSH retained. No credentials read/provisioned/moved by installation. |
| Root home | No new HIOC dependency, session, trust material or journal relies on /root. Historical toolkit there is preserved without cleanup. |

The approved original installer is loaded from exact513d511 source, not changed.
cryptography50.0.2/cffi2.0.0/pycparser2.23 and pip25.3 wheel pins, tags, isolation,
source inventory and fingerprint remain exact. stdlib venv is created at its final
absolute path. No copying, unvalidated links, global packages, Core execution or
Core environment changes. Original no-follow ancestry/ACL checks combine with an
actual dedicated /data ext4/rw mount and stable device/inode. The public toolkit's
PI5 mount proof occurs before extraction, too.

A Python patch or executable change derives a different environment path. Launch
never creates it: it stops. Even when a path exists, the exact source/version/file
fingerprint seal and crypto APIs are revalidated. A change during installation fails
without recovery. A future supported3.14 patch may get a separately authorized new
installation/qualification; a different ABI/unsupported wheel stops. Old trees/seals
are retained. No automatic rebuilding, migration, resealing, restart hook or cleanup.
Storage persistence does not establish future interpreter or native-loader compatibility.
/data is add-on-private persistent storage, not a promise of survival after uninstall,
manual deletion, filesystem loss or unqualified backup restoration.

## Exact completed-PI3 compatibility

PI3 release/toolkit is the completed package at0de881438007b39660fd3e730c0aa66961e1aae7:
manifest96cdbf4f64328b9f48bc0f9a53d9fda321fe7c526424b86b406f2a0fdeea5da5;
runner12900d8cdfb32f4a699aba4d6abce511cf4e1cdfd294d42d95a5f1f78100d070.
All plan/request/bundle transfers pin that exact runner, manifest and toolkit path.
The new PI5 package is not installed on PI3. Existing helper bytes and the private
plan hash are unchanged; no CA/server key/certificate/CSR/HMAC regeneration or plan
rewrite. PI3 signer/import/completion/guard commands remain pinned to the old package.
Only the public client CSR travels during later Operation3; client key stays on PI5.

All established actor grants, ports, labels, validity and HTTP frontend are consumed
from the retained private plan, never re-entered or published here. The established
SSH listener is supplied by the complete local execution command; there is no port
prompt, default or discovery and no production port is published in the package.
Only genuine CA passphrase and existing sudo authentication remain local secret
inputs in later signing, using the existing custody mechanism.

## Next single operator action

PREPARED ONLY. Production installation requires separate explicit operator
authorization. After that authorization, on PI5 HA Terminal as root, use this whole
block once. It installs and smoke-tests only the durable provisioning environment.
It does not execute Operation3, generate a production CA/client key/CSR/certificate/
HMAC, contact PI3, deploy, change services or activate PE-7. Expected source verified
from immutable Git blob; no branch/latest, extra dependency or manual substitution.

```bash
/usr/bin/python3 -I -S -B - <<'PE73_DURABLE'
BLOB='f998d84009682431f9152612431239a4cfe4917d'
SHA='724a172950d2a7ce9167cd6acf21c78e72fe3278d04e175afa38a8db66f1c7cc'
SIZE=4497
import base64,hashlib,json,os,sys,urllib.request
try:
    if not (sys.platform=='linux' and os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0):raise ValueError()
    url='https://api.github.com/repos/jorgeazofeifa-creator/hioc/git/blobs/'+BLOB
    request=urllib.request.Request(url,headers={'User-Agent':'HIOC-PE73-Durable-PI5-Setup','Accept':'application/vnd.github+json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=30) as response:
        if response.geturl()!=url:raise ValueError()
        value=json.loads(response.read(1000001))
    if value['sha']!=BLOB or value['encoding']!='base64':raise ValueError()
    raw=base64.b64decode(value['content'].replace('\n',''),validate=True)
    if len(raw)!=SIZE or hashlib.sha256(raw).hexdigest()!=SHA or hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=BLOB:raise ValueError()
    exec(compile(raw,'immutable-pe73-pi5-durable-profile','exec'),{'__name__':'__main__','__file__':'immutable-pe73-pi5-durable-profile'})
except Exception:
    print('{"RESULT":"BLOCKED_PI5_DURABLE_SOURCE_VERIFICATION","automatic_retry":false,"STOP_REQUIRED":true}')
    raise SystemExit(1)
PE73_DURABLE
pe73_status=$?
printf "PE73_EXIT_STATUS=%s\n" "$pe73_status"
```

Expected RESULT=PASS_PI5_DURABLE_PROVISIONING_ENVIRONMENT, native_smoke=PASS,
versions cryptography50.0.2/cffi2.0.0/pycparser2.23, Python[3,14,10],
prior_PI3_operations_repeated=false and PE73_EXIT_STATUS=0. Actual environment path
and full source hash are computed/printed automatically. These are expected values,
not observed production results. Any BLOCKED/nonzero/uncertain outcome stops,
retains the exact partial tree and prohibits automatic retry/delete/reseal.
Return the actual receipt before dependent Operation3.

## Subsequent operations and private local configuration

Do not rerun completed Operations1/2. After the separately authorized installation
receipt is accepted, provide the complete private local Operation3 command with the
already-established SSH port filled automatically; the operator never edits values
or re-enters them. The published generator requires that explicit local parameter
and has no default, discovery or prompt. It is accepted only for ha-request, then
stored in the private /data session for later transfers. Do not publish actual
operator identity, ports or other private configuration in package/docs/Git.
All remaining approved values come from the original private PI3 plan. Preserve
its hashes, server certificate and original transaction reference. The unchanged
PI3/CA commands stay pinned to their original immutable package. Listing future
operations grants no installation/credential/deployment/activation authority.
Operations3–9 require their existing prerequisites and fail-closed native gates;
no automatic progression, retry, rollback or release on uncertainty.

## Qualification evidence and limits

121 focused native Windows tests passed with zero failures/errors/skips; source
review ACCEPT and23 exact immutable archive members verified. Original installer,
PI3 profile/environment, custody/provisioner/production transport and all runtime
payload source remain unchanged. Native3.14.10 loader/venv/wheel smoke is still an
operator installation gate. No historical/disappearance claim, production health,
current trust/readiness, service change or PE-7.3 completion is inferred.

Storage authority: [Home Assistant add-on private data](https://contributors.home-assistant.io/apps/reference/configuration/#folders).
Python authority: [venv paths and non-portability](https://docs.python.org/3.14/library/venv.html).
