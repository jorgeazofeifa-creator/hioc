# PE-7.3 Frontend Transport and Complete Operator Inputs

> PE-7.3 CLOSED: COMPLETE/PASS. All Operations1–9 completed with OPERATOR_SUPPLIED
> PASS/exit0 evidence. These preparation and execution instructions are retained
> historical references, not commands to rerun. Existing trust, artifacts, sessions,
> backups, journals and leases must be preserved. PE-7.4 is NOT_AUTHORIZED.
> Current authority: [final acceptance and closure](PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION.md#pe-73-final-production-evidence-acceptance-and-governance-closure).
> No installation, cleanup, migration, certificate renewal or activation is authorized.


> CURRENT durable-PI5 successor: Operations1/2 have completed; do not repeat them.
> Their private configuration is established and retained on PI3. The prior live
> prompt/UNKNOWN-input text below is historical, not a request to enter it again.
> The sole current sequence and separate installation-authorization gate are in
> [PE73_PI5_DURABLE_PROVISIONING.md](PE73_PI5_DURABLE_PROVISIONING.md).
> PE73_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED; AUTOMATIC_RETRY=DISABLED.


CURRENT compatibility correction, not production acceptance. PE73_STATUS=IN_PROGRESS;
PE74_STATUS=NOT_AUTHORIZED; AUTOMATIC_RETRY=DISABLED. No production execution.

## Accepted transport boundary

OPERATOR_SUPPLIED: the existing HA browser frontend is
http://192.168.100.251:8123 and the operator is inside an incomplete prepare-backend
input procedure. No production inspection was performed by Codex.

The owner explicitly accepts this browser-to-HA HTTP transport and its confidentiality
risk. This changes only the frontend leg. HTTP lacks transport confidentiality and
integrity: interception can expose sessions or modify browser content. Numeric peer
and editor hash checks are not TLS authentication and cannot certify every later
browser fetch. No stronger production security claim is made.

The editor continues through authenticated same-origin HA callWS/services, not a
direct browser-to-backend request. Product HA-to-HIOC transport retains verified
HTTPS/mTLS, client certificate/SPKI, signed actor assertions with the exact32-byte
HMAC-SHA256 key, authenticated operator context, independent issuer/actor/operation/
Asset ACL and replay/revision checks. The separate finite paired observer retains
its existing verified HTTPS/mTLS and HMAC key-possession checks; those checks do not
substitute for product actor authorization. HA integration and backend transport
code are unchanged.
No CORS write route, trusted-network login, credential reuse or unauthenticated mode.

Only literal http://192.168.100.251:8123 (optional trailing slash) is accepted as the
plaintext frontend. No HTTP aliases, alternate addresses/ports/paths, credentials in
URLs, query/fragment, redirects or downgrade from failed HTTPS. Existing HTTPS still
requires system-trusted TLS>=1.2, hostname/CA checks and expected peer. HTTP resource
qualification sends no cookies/tokens/client certificate/HMAC: only the fixed public
/local/hioc-asset-editor.js GET, expected numeric peer AND port, status200, identity
encoding, bounded content, no Location and exact SHA256. Native binding admits the
real HTTPConnection only for this exact exception. The live Supervisor API remains
separate and authenticated as previously approved.

## Editor and immutable payload provenance

The old editor called secure-context-only crypto.randomUUID() after setting its
pending latch. Ordinary LAN HTTP does not provide that secure context. The bounded
successor uses cryptographic getRandomValues(16bytes), preserves UUIDv4 version and
variant bits and32-lowercase-hex protocol shape, and fails before pending/service
mutation if randomness is unavailable. There is no Math.random or weak fallback.
Source: [W3C WebCrypto interface](https://w3c.github.io/webcrypto/#crypto-interface).
Local Node fixtures use isSecureContext=false with randomUUID absent, missing and
throwing CSPRNG, no stuck pending, successful later explicit save and UUID format.
They do not establish actual native browser/HA acceptance or authorize PE-7.4 edits.

The original51398 HA release and20f7 PI3 release remain historical immutable Git
objects. Five HA blobs remain exact; only the editor has a new explicitly pinned
Git blob. The current HA release label is SHA256 of the canonical six-blob manifest,
NOT a Git commit. Manifestv2 distinguishes the unchanged PI3 payload_release from
ha_payload_release. New commands pinv2; legacy manifestv1 compatibility remains for
previous immutable packages. No checkout-head self-reference or arbitrary source
allowlist is introduced. Both SHA256 and Git blob verification remain mandatory.

## Immediate action for the currently running process

Publishing new source cannot hotpatch the existing interpreter. Do not enter the
HTTP URL, a new command or a new bootstrap into the old prompt. Do not retry,
clean up, inspect process memory or reuse partial trust material.

IF the public frontend-origin Python prompt is still active, clear any unsubmitted
text without Enter, then press Ctrl+D once on the empty input line. On the normal
Linux canonical terminal Ctrl+U clears that unsubmitted line. Ctrl+D is NOT to be
used at the SSH shell prompt. If the active prompt cannot be identified, do not
send EOF blindly; stop and report the actual visible state instead.

Expected at that input boundary: FAIL_STOP_PE73_COMPLETION, OPERATOR_INPUT_EOF,
failure_stage=ORIGIN_INPUT, persistent_mutation_attempted=false, and exit1. Report
the actual receipt/status, not these expected values as observations. The flag
concerns only this invocation and does not prove historical state absence.

The original generated block normally prints PE73_EXIT_STATUS automatically after
Python returns. Preserve that output. Do not recapture $? after its printf (that
would capture printf's status). ONLY if automatic capture was absent, immediately
upon returning to the shell, the next command is:

```bash
pe73_abort_status=$?
printf 'PE73_ABORT_EXIT_STATUS=%s\n' "$pe73_abort_status"
```

Then STOP and return the receipt/status for review. No assessment/bootstrap/new
preparation is authorized by this handoff. Ctrl+C can also interrupt but may reach
both parent and child and produce1 or130; preserve the actual result if used.
The corrected immutable assessment command remains prepared in the delivery document
for separately authorized execution after the interrupted attempt is adjudicated.

## ALL remaining operator inputs

This worksheet covers the entire remaining nine-operation sequence. It is not
authority to execute it. Some values may have been typed into the live process;
their values were not supplied to Codex. Retain approved local notes; never extract
them from process memory/environment or send secrets to chat. Do not invent defaults.

| Operation | Input/value | Established requirement and handling |
| --- | --- | --- |
|1|HA operator internal user ID, hidden|Already obtained from authenticated owner/admin frontend. Use the actual ID, not display name. Value remains private; admin alone does not grant backend permission.|
|1|Explicit operations, hidden|Established input: get,create,update,result,availability_status. No implicit grant or wildcard.|
|1|Backend product port|Actual approved local reservation,1024..65535. Value UNKNOWN to Codex; preserve operator's approved choice, verify conflict/admission gates.|
|1|Temporary finite observer port|Actual approved1024..65535, distinct from product port. UNKNOWN here.|
|1|Offline CA subject label|Approved1..64 printableASCII label; UNKNOWN here, no fabricated certificate identity.|
|1|Server subject label|Approved1..64 printableASCII label; UNKNOWN here. Server IP/SAN binding remains the existing design.|
|1|HA client subject label|Approved1..64 printableASCII label; UNKNOWN here.|
|1|Certificate validity days|Approved integer1..3650; UNKNOWN here. No new default or lifetime policy.|
|1|Frontend origin|KNOWN http://192.168.100.251:8123. Current completion runner binds this owner-supplied fact automatically; no HTTPS choice/prompt is needed.|
|2|Offline CA passphrase, hidden/local|New root-custody passphrase>=16bytes, never sent to chat/PI5/Windows. Root signing only.|
|2|sudo OS authentication|Only if the existing sudo policy asks; do not create or copy credentials.|
|3|Existing PI3 SSH port|Actual existing port1..65535; UNKNOWN here, do not assume22. Existing strict-host-key/noninteractive authentication is required; no credential provisioning.|
|4|Same offline CA passphrase, hidden/local|Use the same CA's passphrase, not a new CA. Existing sudo authentication only if requested.|
|5-9|No additional configuration input|Existing immutable contexts, packets, certificates, fresh native proofs and journals must validate automatically. Any failure/uncertainty stops.|

Private names, whole-process UUIDs, key IDs, cryptographic keys/CSRs, hashes, SPKI
pins, packet bindings and transaction references are generated/verified internally,
never typed as challenges. Fixed targets remain PI3 .252 and PI5 .251; HIOC Dashboard
v2, Inventory view, all six views and unrelated content remain preserved. No new
Home Assistant infrastructure, reverse proxy, TLS terminator, certificate installation,
Core change, reload, scheduler operation, migration or activation is required.

## Qualification and remaining gates

This HTTP-specific owner instruction authorizes focused validation; the previous
overnight TTY exception is not silently extended. Original C20 remains unchanged.
Existing accepted evidence is reused for unchanged product/runtime algorithms.
Final exact counts and package identities are in the associated transport record.
No native PI/browser evidence is claimed. After the abort receipt is reviewed,
separate operator authority and fresh retained-state admission remain required
before any new preparation attempt. PE-7.4 remains NOT_AUTHORIZED.
