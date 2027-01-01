# HIOC Engineering Readiness Worksheets

Status: PREPARATION ONLY. Engineering-development authority is distinct from
integration readiness, production delivery, functional activation and formal
acceptance. This document changes none of those lifecycle states. In particular,
PE73_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED;
PRODUCTION_EXECUTION=NOT_AUTHORIZED; AUTOMATIC_RETRY=DISABLED.

The original instructions in the supplemental overnight and parallel engineering
authorizations remain authoritative and are not replaced by these worksheets.
No production values, operating credentials, approved Assets, profiles, recipients,
thresholds, schema changes or interfaces are approved by preparing this document.

## Authority and evidence interpretation

Baseline source references below are exact locations at
5b8b8f91e432d8720a23396dc1b9a92bfed5477c. Later additions can change line numbers;
the named source sections and immutable baseline still identify the authority.

- docs/PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION_CONTRACT.md:927–1049:
  exact transitions, C01–C24 acceptance matrix and checkpoint sequence.
- docs/PE7_FULL_INVENTORY_AUTHORIZATION_AMENDMENT.md:1–78:
  accepted operation-specific population grants, explicit actors, strong creation,
  writer-guard reauthorization and unchanged trust requirements.
- docs/HIOC_MASTER_PLAN.md:2594–2654: PE-7 through PE-10 and preserved work.
- docs/HIOC_MASTER_PLAN.md:5850–5909: status vocabulary, deferred hardening and
  dependency relationships; no future item becomes current merely by being listed.
- docs/PE73_REMAINING_DELIVERY.md:223–525: existing nine delivery operations.

REPOSITORY_FACT means a fact read from source or retained committed evidence.
OPERATOR_SUPPLIED remains the classification of production observations.
PROPOSED means a design/worksheet recommendation awaiting the applicable decision.
UNKNOWN means a material production or policy fact has not been established.
Local fixtures are not production acceptance and public hashes are not permission.

## 1. PE-7.3 remaining-delivery acceptance checklist

Use the existing generated operator commands from PE73_REMAINING_DELIVERY.md;
this checklist is not another deployment framework or authority to run them.
Before any future preparation attempt, review the actual failure receipt and
retained-state admission evidence under the corrected immutable package. No
absence-of-session inference alone establishes safety. No instruction here repeats
the completed PI3 13-artifact delivery or changes its promoted baseline/scheduler.

| Operation | Target and boundary | Existing expected success evidence | Persistent state and stop rule |
| --- | --- | --- | --- |
| 1 prepare-backend | PI3 jazofv1, UID/GID1000; no sudo | PASS_PI3_TRUST_REQUEST_PREPARATION, exit0, correct immutable package/environment and validated explicit inputs | New private runtime plan/server key/CSR/assertion material and session only. No CA issuance. Any existing/partial/uncertain state stops; never retry automatically. |
| 2 sign-server/import-server | PI3 manual root signing, separate UID1000 import | Both pipeline statuses0; PASS_PUBLIC_CERTIFICATE_IMPORTED; public response bound to exact plan/CSR/chain | Root-only encrypted offline CA and server issuance; importer gets public material only. Existing or uncertain issuance/import stops, no blind repeat. |
| 3 ha-request | PI5 Terminal root using its existing isolated environment | PASS_PI5_LOCAL_CLIENT_KEY_REQUEST, exit0; exact authenticated PI3 source/plan transfer | Client key remains local to PI5; only public CSR transferred. Any lost acknowledgement or partial state stops. |
| 4 sign-client/import-client | PI3 manual root signing and UID1000 importer | Both pipeline statuses0; PASS_PUBLIC_CERTIFICATE_IMPORTED; same plan/CA and exact stored client CSR | No client private key transfer. No repeat after uncertain signing/import. |
| 5 complete-backend | PI3 jazofv1 | PASS_RUNTIME_DISABLED_TRUST_COMPLETION, exit0; matching public chains, pins and independent scope | Inactive backend packet/transfer bundle only; no product service activation or runtime payload replacement. |
| 6 ha-complete | PI5 Terminal root | PASS_HA_DISABLED_TRUST_PROVISIONING, exit0; local key matches received chain and accepted scope | Inactive local trust packet; no configuration.yaml edit, integration reload or restart. |
| 7 guard-backend | PI3 jazofv1, finite foreground observer | WAITING_FOR_ONE_AUTHENTICATED_PI5_SESSION is readiness only; eventual PASS_FINITE_PE73_TRUST_GUARD and exit0 after authenticated finish | Fresh current-baseline/scheduler/process/trust checks and private observer lease. Never interpret readiness as delivery PASS, nor automatically delete lease/release consumers. |
| 8 deliver-ha | PI5 Terminal root while the finite PI3 observer is ready | PASS_PE73_HA_DELIVERED_DISABLED, exit0; exact installed files, served editor, own resource and additive Inventory card, exports/backups | Four pinned artifacts only plus necessary private transaction records. HIOC Dashboard v2 and all six views/unrelated resources preserved. Any uncertainty stops without retry or rollback. |
| 9 verify-ha | Separate PI5 read-only process | PASS_PE73_HA_INDEPENDENT_INSTALLATION_VERIFICATION, exit0; exact terminal journal/trust/context, installed identities/modes, exports/backups, served resource and inactive integration | Creates no lease or publication; cannot turn an incomplete journal into acceptance. Return original sanitized receipt/exit status for independent review. |

All nine rows require the established source/role/filesystem/security and
transaction checks; old PASS evidence cannot replace fresh mutation-time checks.
Privileged CA operations cannot use the UID1000 environment. No secret values,
private ACL contents, raw Dashboard exports or exception text belong in receipts.
Operations7/8 are the existing coordinated pair, not recurring activation.

The current exact non-secret configuration checklist is: existing frontend origin,
backend product port, temporary observer port, certificate subject labels/validity,
PI3 SSH port, and an explicitly approved HA actor/operation grant. Existing evidence
determines only values actually observed or accepted; unresolved choices remain
UNKNOWN and are entered/approved locally before dependent mutation, not invented.

## 2. PE-7.4 bounded acceptance worksheet

This is preparation for the existing P matrix, not authorization to migrate, edit,
evaluate, activate or collect production evidence. PE-7.3 must first be independently
accepted, and PE-7.4 needs separate scope/authorization. The already accepted
repository implementation is reused; do not rebuild it or repeat historical
qualification without a concrete source/risk reason.

### Original contractual criteria (verbatim)

R is the existing repository qualification/independent acceptance obligation;
P is the separately authorized PE-7.4 bounded operator validation and independent
review; A is PE-7.5 activation/natural evidence. The source matrix follows unchanged.

| ID | Criterion / validation method | Owner |
| --- | --- | --- |
| C01 | Four toggle combinations; exact labels; null vs explicit OFF; discovery/classification cannot set intent. Schema/evaluator/UI fixtures and actual UI saves. | R + P |
| C02 | Six type identifiers+null, conditional selector, invalid enum, inactive retention/restoration, manufacturer separate. | R + P |
| C03 | Strong creation, weak/duplicate/ambiguous/orphan, explicit create, no rendering writes/merges; IP/rediscovery persistence. | R + P |
| C04 | Exact 1.0/2.0 dispatch, policy-only records, text metadata preservation, PE-6 compatibility projection/provenance, unsupported-version refusal. | R + P |
| C05 | Migration/backup/hash/modes/owner, pre/post-replace interruption, fsync/status uncertainty, explicit rollback after edits and epoch ABA replay. | R + P |
| C06 | Reload/backend/integration restart; no queued writes, initialization or migration; unavailable/loading never saved OFF. | R + P |
| C07 | HA context identity+active/admin+allowlist, null/system/deactivated/forged user rejected; real connection-context behavior on installed HA. | R + P |
| C08 | Wrong/revoked TLS cert/key/audience/issuer/signature/actor ACL rejected; no fallback or token leakage. | R + P |
| C09 | Closed bodies/responses, duplicate/extra fields, size/depth/type limits, forbidden shell/path/profile/private-field operations. | R + P |
| C10 | Revision conflicts, idempotent same request, changed-payload replay, expiry, quota/capacity, restart and COMMIT_UNKNOWN reconciliation; one application. | R + P |
| C11 | Origin/CSRF-equivalent and unauthorized/cross-origin denial; no direct browser write/CORS or shared-service-credential-as-person. | R + P |
| C12 | T01..T14 verify persisted fields, E state, incident/N effects, source gates and truthful UI. | R + P |
| C13 | Strict observations/profiles; freshness and grace boundary; future/backward clocks; duplicates/same snapshot/out-of-order/source epoch reset. | R + P + A |
| C14 | Source failure/incomplete/missing/stale, lease expiry and passive absence never create physical outage; conflict explicit. | R + P |
| C15 | Strong HA mapping/entity membership, state scope, missing/denied/stale HA, minimal capture and no private state leakage. | R + P |
| C16 | Qualified negative count AND grace; distinct positives for recovery; stale/no-candidate freeze; intentionally intermittent OFF. | R + P + A |
| C17 | Multiple concurrent Assets, stable episode/dedup, flapping, suppression/re-enable not recovery, legacy incidents/history preserved. | R + P |
| C18 | Warning mapping/no infrastructure escalation; start/recovery gating, durable event IDs/receiver dedup, OFF race and actual recipient delivery. | R + P + A |
| C19 | Backend ACK vs draft/conflict/error, applied revision separate; no unrelated private fields in shared HA state; layout/theme/resource and storage-mode delivery. | R + P |
| C20 | Asset/inventory/PE-4/PE-5/PE-6/cross-phase/privacy/schema/incident/notification/Dashboard/release regression plus full established native suite for source implementation. | R |
| C21 | Complete eight-category captures, same-observation owner/group/mode/type/device/inode/link/size/time and required ancestors; no omissions/truncation. | P + A |
| C22 | Exact source/job/lock/schedule identities; overlap, missed cycle, expiry/restart; >=3 consecutive natural cycles and output/notification identities. | R + A |
| C23 | Old records/receipts immutable; no public inventory/MQTT drift, unauthorized producer/port/service/projection/write. | R + P + A |
| C24 | Original receipt byte hash, release/tool/dependency identity, authorization, primary/protected outcomes and exact allowed differences; independent ACCEPT before closure. | P + A + PE-7.6 |

### Practical evidence allocation (worksheet, not new criteria)

| Rows | Evidence to prepare before separately authorized execution | Work remaining outside PE-7.4 |
| --- | --- | --- |
| C01–C04 | Approved bounded Asset/device identities; exact schema/epoch/store/record revisions; actual Dashboard saved values and provenance; explicit creation and compatibility evidence | No implicit bulk enrollment, identity merging or migration authority. |
| C05–C06 | Exact pre-migration backup/status identities, permitted writes, interruption/uncertainty disposition and explicit restore boundary; restart scope that preserves unrelated HA | Fault/restart actions need their own approved safe scope; a fixture is not a native result. |
| C07–C11 | Real HA actor/context and independent grants, refusal cases, revision/replay receipts and origin controls; sanitized records only | Do not expose or handle production secrets in repository evidence; do not weaken trust for testability. |
| C12 | One line per T01–T14 using the form below, including expected persisted, evaluation, incident and notification effects | No blanket approval for all Assets or out-of-scope writes. |
| C13–C17 | Approved source/mapping/profile revisions and numeric qualification bounds, actual source-quality/time evidence, per-Asset episode continuity and exact write permissions | Natural recurring behavior belongs to A where specified; no inference of outage from missing/stale evidence. |
| C18–C19 | UI ACK/draft/conflict behavior, applied revision and existing shared notification path; exact authorization for any outbox/delivery observation | Actual notification activation/delivery remains within its approved P/A scope; no unsolicited production messages. |
| C20 | References to applicable accepted repository evidence and precise change/risk analysis | The focused exception for the bounded PE-7.3 correction is not a blanket exception for future product changes. Any future validation-policy conflict must be resolved explicitly. |
| C21 | Eight-category before/after capture plan with same-observation security/ancestors, completeness and independent outcomes | No later unbound inspection can manufacture missing historical evidence. |
| C22 | Existing exact schedule/lock/source identity and overlap/missed-cycle/restart fixture references | PE-7.5 owns the required natural-cycle operational evidence. No activation now. |
| C23–C24 | Historical artifact protection; original receipt bytes/digest, release/tool identities, permission bindings and independent adjudication | Final PE-7.6 closure follows accepted evidence; no historical receipt rewrite. |

### Original contractual transitions (verbatim)

## 11. Exact operator transitions

P = persisted policy/revision; E = evaluation; I = incident; N = notification.
Each row includes saved-state UI and applicable evidence; all writes require section 5/6.

| ID | Transition | Persistent/effective state | Incident/notification effect | Evidence and Dashboard response |
| --- | --- | --- | --- | --- |
| T01 | Unconfigured -> Expected ON | true, revision+1; new E baseline | No instant outage/N | Strong attachment/profile and new samples; show ON, pending evaluation. |
| T02 | Unconfigured -> explicit OFF | false, revision+1; NOT_MONITORED | No new case/N | Authorized save; show saved OFF distinct from unset. |
| T03 | OFF -> ON with fresh positive | true; AVAILABLE if no open case | Open case RECOVERING until required positives; no instant resolved | Qualified positive; show evidence scope and application revision. |
| T04 | OFF -> ON stale/missing | true; STALE/UNKNOWN | No new outage/recovery/N | Show ON and specific missing/stale evidence reason. |
| T05 | ON -> OFF healthy | false; NOT_MONITORED | Policy event only, N none | Show OFF, never device recovered. |
| T06 | ON -> OFF open case | false; freeze I, OPERATOR_DISABLED | Keep episode/history; cancel unsent PE-7 N | Show OFF plus retained suspended case, not reconnected. |
| T07 | OFF -> ON suspended case | true; reset qualification baseline | Resume same episode; no duplicate start/reopen | New samples required; show resumed/pending. |
| T08 | Infrastructure OFF/null -> ON | true, retained type/null; expected unchanged | No case/severity/N change | Show selector and explicit Unassigned if null. |
| T09 | Infrastructure ON -> OFF | false, type retained inactive; expected unchanged | No case/N change | Hide selector, no effective infrastructure designation. |
| T10 | Type changed while ON | enum/null, toggles unchanged | No case/severity/N change | Backend-confirmed saved type, operator provenance. |
| T11 | Infrastructure re-enabled | true, retained type restored | No expected-policy/case/N change | Show restored type visibly. |
| T12 | IP changes, same ID | Policy unchanged; refresh address evidence | Same key/history, no duplicate | Strong binding recheck; settings unchanged. |
| T13 | Identity ambiguous/rotated | Preserve old Asset; UNKNOWN_IDENTITY | Freeze qualification; no recovery/new outage/N | Block unsafe ON/create; allow existing OFF; no migration. |
| T14 | Two sessions conflict | First matching revision commits; second 409 | Committed policy applied once | Conflict + last confirmed value; reload/reapply explicitly. |



### Per-transition record form

For each T01–T14, prepare an UNEXECUTED row recording: exact criterion/transition;
approved Asset/device and source/profile/mapping references; authority and allowed
writes; before/after schema/epoch/store/record revisions; actual saved UI state;
evaluation/incident/notification expectation from the original row; actual result
and process exit; original sanitized receipt identity; protected captures/security/
differences and independent disposition. Private values stay in their authorized
private evidence location. An empty field remains UNKNOWN, not PASS.

These are evidence-recording labels, not a new runtime schema or new acceptance
gate. Known primary failure is FAIL; missing mandatory evidence is
INSUFFICIENT_EVIDENCE. Preserve independent primary/protected failures separately.
Existing independently authorized PE-5 writes require exact adjudication if they
change protected state; there is no automatic producer exemption or scheduler stop.

No production case/authorization/profile/Asset selection is prefilled here.

### Phase 7B.2 / PE-7.4 source integration candidate — 2026-12-18

Repository engineering preparation under the approved roadmap, NOT authorization
for installation, trust provisioning, migration, UI writes, evaluation, or any
recurring activation. Based on `eb53456f0a2b7f57436e9f820d04b767cffda032`.
PE-7.3 PI3 runtime package binding is `0de881438007b39660fd3e730c0aa66961e1aae7`;
PI5 accepted package binding is `904de6b99c6ba03fc4e2a9fd3666cd927dcafb3d`.
Source checkout synchronization is not runtime installation. GitHub comparison
shows the qualified source/normalizer, protocol and snapshot changes following the
accepted delivery; no subsequent HA application payload change is required by
this candidate. Reuse the PE-7.3 delivery and its accepted trust artifacts.

- Use the existing PI3 private adapter port 18443, existing CA/server identity and
  existing signed observation envelope and atomic store. Local PI3 source route
  is explicit opt-in, same exact bind address, observation-only. The PI5 operator
  route stays unchanged; no extra listener/port, no operator/HA observation
  credential reuse, no application or remote shell endpoint. A dedicated local
  source identity requires separately authorized private client key/certificate
  and 32-byte assertion key; no CA regeneration. Verify separation also on remote
  trust resolution. Exact approved opaque mapping and two source references,
  original numeric profile, exact coherent two-row batch; negative authority for
  the tested Regleta only, with positive peer control. Any peer-negative batch
  is denied (not converted to false absence). No extension to other Assets.
- Source CLI is disabled by default. One explicitly requested assessment/submission
  at a time, maximum six per process/36 requests, at least 60 seconds apart, one
  process epoch, no automatic retry, no scheduler/evaluation/policy writes. Separate
  25-second assessment and 15-second submission limits. Manual pauses are not
  evidence of recurring cadence. TLS CA, hostname and server SPKI checks precede
  signed submission. Uncertain ACK halts; reconcile observation snapshot rather
  than retrying. Native controlled operations require scoped authorization and
  restore the selected test device at stop.
- Proposed runtime file delta (against PE-7.3 accepted manifest): replace
  `pi4/bin/hioc-availability-adapter.py`, `pi4/lib/hioc/availability_server.py`,
  `pi4/lib/hioc/availability_protocol.py`, `pi4/lib/hioc/availability_observation.py`;
  add `pi4/lib/hioc/availability_network.py`, `pi4/lib/hioc/availability_local_source.py`,
  `pi4/bin/hioc-submit-targeted-network.py`. Confirm actual runtime baseline,
  ownership/modes, package identities and absence of proposed new paths before
  constructing guarded delivery/rollback scope. No generic install overwrite,
  no replacement of accepted HA files, no changes to scheduler. Delivery and
  actual runtime execution are separately authorized. Controller/profile
  configuration, source key/cert copies at their distinct owners, exact approved
  migration backup and policy revisions, observation state, engine state, actual
  UI/HA context and bounded evaluation/notification effects still need exact
  scope and native evidence. Existing C15 HA mapping/observation evidence must
  be addressed within the P matrix; this local network source is not its substitute.
- Affected-scope isolated tests: `PYTHONPATH=pi4/lib:tests python -B -m unittest
  test_pe74_local_source test_pe7_network test_pe7_evaluation test_pe7_security
  test_pe7_ha -q`: 60 PASS (54 preserved affected tests plus six targeted tests,
  including real loopback mTLS route separation, signed actual temporary snapshot,
  key/grant/profile denial, peer control, client pin/ack failure with no retry).
  Disabled defaults of both executables checked under system Python isolated mode;
  exact unchanged dependency/test blobs compared to the base commit. This is
  engineering evidence only; no native packet or production validation, nor
  independent P acceptance, is claimed.

Next concrete admission evidence: one read-only PI3 runtime delta observation,
using the already synchronized source and existing successor manifest for the
13 payload identities; inspect the actual Asset store schema/count/revision,
disabled engine configuration and PE-7 port/scheduler/process status without
publishing private credentials or device IDs. Current runtime state is not
inferred from historical receipts. Then prepare the exact guarded delivery and
one bounded production authorization scope using the existing worksheet and
contract, not an additional checkpoint. No recurring schedule (PE-7.5).

### Disabled runtime delta delivery preparation — 2026-12-18

The operator-supplied read-only PI3 assessment at source main
`eb53456f0a2b7f57436e9f820d04b767cffda032` reported all 13 installed PE-7.3
payload hashes MATCH and expected 1000:1000 ownership/modes; all three proposed
new paths ABSENT; Asset schema 1.0, zero records, no store revision; availability
configuration ABSENT_OR_UNSAFE (not proof of safe absence); zero references in
user scheduler and observed process arguments; backend port 18443 NOT LISTENING.
No native credential inspection or installation and no recurring activation.
These observations do not establish exhaustive exclusion of other launchers.

Candidate `57b4819c0982f3e7508e0f48cc94e584120d73f5` pins precisely four
replacements and three new files from the previous subsection. The existing
PE-7.3 filesystem code at Git object identity
`2e485c1cb1f40735a3645f84b45b272b683a97b2` is imported from the immutable
base after SHA-256 verification, not rewritten. The new finite delivery entry
`tools/pe74_source_delivery.py` checks exact current source root/main/origin,
immutable payload hashes/blobs, 13 old file identities, absent new paths and
staging names, exact required inventory/association module bytes, safe empty
schema-1.0 Asset store, absent PE-7 engine/config, unchanged protected file
identities, current user schedule/no PE-7 process/port, and existing common
delivery mutex. It preserves other payloads, source dependency files, Asset
store/status/transaction marker, disabled engine/config and scheduler. It does
not stop legacy tasks, modify schedules or claim protection of all concurrent
legacy producers. Operator must exclude concurrent manual PE-7 launches and
other deliveries during the short bounded operation; no additional privileged
access, new listener, credential generation or source collection is needed.

Exact permitted writes, subject to separate explicit operator approval:
`backups/pe74-source-delivery-v1` (private journal, four original backups,
seven staged objects), seven specified runtime paths in prior subsection through
the accepted atomic staging primitive (temporary names `.pe73-delivery-<basename>`
in their existing parent directories, refused if already present). Reuse
existing mutex only. Existing nine runtime payloads unchanged. No migration,
profile/config creation, certificate issuance, HA writes, evaluation, notification
or schedule activation. No automatic retries; a pending journal retains
uncertainty and requires separate review. Read-only verify repeats exact checks;
explicit rollback under separate authority only from a known published prefix
with no pending write and unchanged protected identities, never after migration.
This is a disabled artifact delivery inside PE-7.4, not re-opening PE-7.3 or
replacing original P-matrix or production authorization requirements.

Affected-scope test result: 66/66 PASS (prior 60 + six delivery fixtures covering
authorization, baseline/dependency/collision refusal, backups and exact
rollback, shared mutex, protected drift, interrupted publication, unsupported ACL
refusal). Real temporary-file transaction primitives on the engineering host
with absent ACL response simulated where host filesystem reports EOPNOTSUPP;
the production primitive is unchanged and fails closed on EOPNOTSUPP. No native
PI3 test or independent production acceptance claimed. The precise next operator
action is the separately authorized disabled runtime delivery and independent
read-only verification, with exact pinned source candidate and entrypoint.
Existing C01-C24/T01-T14 obligations and separately bounded native execution
remain unchanged; current engineering preparation is not P completion.

### Disabled-delivery dependency admission correction — 2026-12-18

The operator supplied the preflight refusal at delivery tooling commit
`32396ff8bff98acc9cb66f224bede9255b252e59`:
`SOURCE_DEPENDENCY_DRIFT`, `STOP_NO_AUTOMATIC_RETRY`, no approval prompt,
no delivery execution or production activation. The preflight is read-only;
the transaction-absence check was reached and passed before the dependency
gate. Preserve this evidence; do not retry the superseded tooling.

[PE-6.3's accepted dependency evidence](PE6_CLASSIFICATION_IMPLEMENTATION.md#explicit-inventorypy-discrepancy-and-compatibility-limit)
and the Master Plan explicitly record that the installed inventory module was
intentionally preserved at SHA-256
`df1dc4e2de7d8d77b54acdcb3f340281ead6cc03d74a73ad59b2864b03564503`,
while current repository source is
`4dad543d46c62a3335776d239f983082574361979200379990cf6c2ddfa3fb7e`.
The delivery admission incorrectly omitted the known historical binding. The
prior refusal did not identify which module differed, so the historical inventory
variant is the evidence-supported likely cause, not a new native observation.

Independently reconstructed the historical bytes by removing exactly the
documented compatibility import and compatibility-output assignment from the
exact source; calculated SHA-256 matches the recorded historical identity.
AST comparison established identical MAC_RE, normalize_mac and stable_device_id
definitions used by PE-5 owner resolution; the latter is additionally necessary
for the new targeted source. Ran all 60 targeted-source/evaluator/security/HA
tests with this exact reconstructed historical inventory module actually imported
from an isolated package overlay: 60 PASS. Ran the corrected full affected
engineering suite against current source: 68 PASS (66 prior + two identity/
historical-variant preservation and unknown-drift refusal tests). As before,
temporary filesystem transaction fixtures simulate only absent ACL responses
where the engineering host reports unsupported ACL; the accepted native
filesystem guard is unchanged. Neither test run establishes broad inventory
runtime compatibility or new production acceptance.

Corrected tooling admits only the exact repository identity or the one exact
documented compatible inventory identity; every other dependency must still
match its originally pinned source hash, and every observed dependency
snapshot is preserved unchanged through delivery/verification/rollback. A
mismatch now reports the fixed dependency paths, safe observed hashes (or
absent/unsafe), and admission dispositions for all four rather than a generic
refusal. No change to payload commit `57b4819c0982f3e7508e0f48cc94e584120d73f5`,
seven-file write scope, approvals, or disabled-production boundaries. No
inventory replacement, historical evidence rewrite, scope expansion or
automatic retry. The corrected guarded preflight and single explicit operator
approval can be executed in the same bounded command; any new mismatch stops
before mutation for exact review.

### Native disabled delivery receipt and next bounded trust preparation — 2026-12-19

Operator-supplied native PI3 delivery and independent read-only verification at
tooling commit `1e35820f3e6875c081ad16444ba52cb1867d9a82` both returned
`DELIVERED_DISABLED`, seven installed, zero restored, pending=false, payload
`57b4819c0982f3e7508e0f48cc94e584120d73f5`, journal SHA-256
`b0547f4f537f7119247fd531c9c108d8cf1ff4bc22b84e202ac7e248aae1f3b4`.
The exact historical inventory dependency was admitted as
PE63_PRESERVED_INVENTORY_EXACT; the other three were SOURCE_EXACT. The source
main remained clean at `eb53456f0a2b7f57436e9f820d04b767cffda032`.
Production activation, recurring activation, migration and automatic retry were
false. This is delivery evidence, not source-session, P-matrix or PE-7.4 closure.

Next approved-roadmap work is bounded trust/profile preparation with the existing
PE-7.3 offline CA, not another source qualification experiment. New
`tools/pe74_source_trust.py` reuses the exact historical, sealed completion toolkit
and the verified PI3 delivery journal; its read-only admission checks actual
approved mapping, available lease access, disabled runtime, existing CA and
operator packet. It does not probe devices. Use only the exact pair and profile,
with no peer-negative scope expansion. Separate local issuer, P256 private key
and 32-byte assertion key are generated by UID1000 in a new 0700 parent
`/home/jazofv1/hioc/hioc_pe74_targeted_v1`; all files 0600. Root merely reads
the public CSR/request and existing public CA plan, using the already sealed
root signing toolkit and existing offline passphrase. Root verifies the exact
new runner bytes before executing, signs the fixed CN HIOC PI3 Targeted Network
Source with clientAuth only and PI3 SAN; lifetime capped by the original
365-day approval and CA expiry. The one new root-vault public receipt
`pe74-targeted-client-issuance.json` prevents automatic repeated issuance.
No original CA/key/certificate/packet changes. Only public issuance data passes
back to UID1000. The UID1000 runner verifies matching CSR/key/CA, distinct
operator identity, exact profile, and writes two explicitly disabled configuration
files, not the operative engine config. Independent read-only verification
checks all bindings again. Partial outputs retain uncertainty; no automatic
retry, deletion or repair. The preflight must pass before authorizing any
writes; operator must exclude concurrent PE-7 manual launches and deliveries.

Affected engineering suite: 72/72 PASS (68 preserved + four isolated credential/
scope tests). Native CA issuance, ongoing access to the leases as UID1000,
raw-socket capability under a finite least-privilege invocation, actual
migration, active adapter/HA operator and separately scoped HA observation
trust, P-matrix and subsequent PE-7.5 cadence are not yet evidenced by this
work. Proposed finite native collector execution later uses UID1000 and only
CAP_NET_RAW via setpriv (no persistent privilege changes), subject to a native
capability check and separate execution authorization. Existing operator ACL
is preserved and disabled here; future finite activation must create an exact
cohort ACL, not enable the old full-population grant.

### Native trust receipt and bounded migration/functional preparation — 2026-12-19

At tooling commit `e28fb26befbd43c232135a1c3b2713c4f429bc35`, operator-supplied
PI3 readiness returned READY_DISABLED_TARGETED_TRUST (two profiles, exact approved
mapping, UID1000 leases readable, setpriv available) and READY_EXISTING_CA_CUSTODY.
After explicit approval, SOURCE_REQUEST_PREPARED_DISABLED with request digest
`228edaf03b98582ae465374ec42ee9158eb7cc529e1d8d03b69a22b2a124328a`.
Both provisioning and independent read-only verification returned
TARGETED_TRUST_PREPARED_DISABLED with identical hashes:

- Backend disabled configuration: `2ef34c3ba82f4434362b08e9e46aa8d5ceac627b159ff6373ac9ed0ea5908347`.
- Source disabled configuration: `93c0cd95f37bb9f7bb812941d03253ddeba9c14a8ea786ef8334e41c530da5ce`.
- Public certificate chain: `7e71179c82dd400bdceb36fa09b30aa0ee622324cb7f33aed83946ed7aa1c1e0`.
- Mapping: `2cb41980d20af5ba33daf9104d8b31bf4f418e34ec9b525a7886844ad99a411e`.

CA reuse and operator trust preservation true; HA observation trust, asset migration,
production and recurring activation false. Source checkout clean at the accepted
main. No further issuance is needed. This supersedes the previous trust-preparation
pending description without reopening the accepted delivery/source gates.

The next actual PE-7.4 operation is one separately approved empty Asset store
migration and finite-session preparation (`tools/pe74_bounded_prepare.py`). Reuse
the native PolicyService.migrate and EngineState initialization methods (actual
schema, backup, durability witness, owner/lock/mode, engine verification), exact
two approved profile bindings, original disabled trust hashes and delivery receipt.
No Asset is created implicitly: actual Create Asset and operator saves are later
P-matrix UI actions. Retain original schema-1.0 Asset bytes, optional original
status/transaction marker, and all old disabled trust. Prepare three private
finite-session configurations with the original accepted operator identity but
only the exact two cohort IDs for its existing operations, explicit local source
grant, no HA observation grant yet, and notifications disabled. Do not install the
operative engine configuration or start any process. A separate finite session
requires exact authorization. The optional read-only capability check opens and
closes an unbound AF_PACKET socket as UID1000 with only CAP_NET_RAW and no new
privileges; no packets are sent/received and no persistent permission changes.

Exact permitted writes after approval: the legacy Asset writer's
`state/inventory/assets.json`, `assets_status.json`,
`assets_transaction_status.json`, one original-byte backup under
`backups/assets` (create its existing-design parent only if absent), existing
two Asset/incident lock files (same UID1000 inode; existing mode 0600 or 0644 may
be tightened to 0600 by the accepted lock owner, or created as 0600), initialized
`state/incidents/pe7.json` and private empty `state/incidents/pe7/`, existing parent
directory metadata only as attributable to those exact writes, private
`backend.bounded.json`, `source.bounded.json`, `engine.bounded.json` in the already
prepared targeted-source directory, and private `bounded-preparation/` evidence
there. Existing transaction temp files from the accepted atomic writers are not
additional persistent output. No legacy Incident/MQTT/public inventory/HA/scheduler
write, no evaluation, probing, notification, listener, recurring activation.
Operator must exclude concurrent manual PE7/Asset writers and other deliveries;
no stoppage of independent legacy scheduled work. No automatic retry or rollback.

C21 evidence uses the exact accepted PE-6 protected metadata/capture primitives,
SHA-256 `a71842ce745590e3dac11ca0b0e60367f6c40d1d89b89b0b30518bb0a12d8c61` and
`7155d0f490ebffdc4c94cf2974bda7b9ae4a3e01cb94c3571ae01921a6bb9c4d`.
The eight-category capture includes all verified PE7 runtime/dependency bytes,
private configuration metadata, existing producer state and historical journal
metadata, root, locks, system schedule and user crontab. A PE6-specific classifier
prohibition is not inherited; schedule bytes are captured with bounded, no-follow
same-observation fingerprints. Before/after private captures are retained in
bounded complete parts; exact own outputs and permitted security metadata changes
are adjudicated; all other differences halt for review (including independent
producer changes, with no blanket exemption). The evidence directory is explicitly
excluded from self-observation. Separate read-only verification recomputes capture
hashes/differences and actual output integrity. This operation's endpoint evidence
cannot replace the later full P matrix or independent acceptance.

Engineering qualification: 88/88 affected tests PASS under POSIX private fixture
umask 077 (the existing Windows-oriented Asset fixture initially used default
0644 on this Linux host; no product or historical test modification was needed).
Includes the prior 72 tests, existing 11 Asset tests and five new tests: exact
operator scope/non-expansion, protected difference and existing-object refusal,
complete multipart capture retention, and a real isolated empty-store migration,
backup, durability witness and engine initialization with no operative config/
observations. Native migration, capability check, actual installed UI/HA
observation, functional P evaluation and approved notification effects remain
unexecuted at this engineering checkpoint.

### Bounded preparation interrupted at incident lock; narrow continuation — 2026-12-19

Operator-supplied PI3 receipt at `ca381d08b6b8147daed0611a965e76933c88bb7b`
first returned READY_BOUNDED_MIGRATION_AND_PREPARATION and
PASS_BOUNDED_RAW_SOCKET_CAPABILITY (UID1000, zero packets sent, no persistent
privilege change). The owner approved the exact bounded operation. It then
returned STOP_NO_AUTOMATIC_RETRY, stage ENGINE_INITIALIZATION, error
AssetLockTimeout, listener_started=false, recurring_activation=false, retained
private evidence. The immutable predecessor's stage is set only after the
existing migration method returns, its empty schema-2.0 revision-1 durability
pair is verified, and exactly one new backup is checked byte-for-byte. Thus the
receipt/source control flow supports completion of that primary migration step;
actual retained bytes/marker must be independently reconciled before any
conclusion or further mutation. The stage does not itself prove the exact lock
holder or an engine write; the expected lock failure precedes the engine
transaction body. Do not repeat migration, rotate the epoch, retry trust or the
capability probe, remove a lock, terminate an existing process, stop/modify cron,
or infer successful complete preparation from this partial result.

The original runner retained the private canonical before-capture bytes and
prior store/status/marker, but did not persist the capture's original time
bounds before the timeout. Preserve this real limitation: original migration
P-capture status INSUFFICIENT_EVIDENCE_REVIEW_REQUIRED, not PASS. A later
snapshot cannot reconstruct that historical interval or authorize changes by
independent producers. The previously captured immutable raw bytes can be
compared to the current endpoint, with noncritical elapsed producer/lock
differences explicitly unadjudicated, never assumed or waived; critical
configuration, code, schedule, historical journal/root or security differences
stop for actual review. The new separate continuation's capture interval and
outcomes are independent of the earlier partial attempt.

Next one native operator command uses `tools/pe74_bounded_continue.py`:
read-only verify the accepted delivery runtime/dependencies/scheduler, exact
disabled trust hashes, current profile and strong attachments; reconcile original
schema-1.0 bytes against the accepted prior delivery journal and complete private
capture, exact migration transformation preserving metadata, durable schema-2.0
revision-1 with zero Assets/requests, status/marker, one original-byte backup,
and absence of any engine, observation directory, finite configuration and
operative config. Observe current kernel lock identity/holder classification
read-only where available (no printed private command lines, no stale-lock
inference). Only after separate explicit continuation approval, acquire the
same existing incident lock once using the same AssetLock API with bounded
120-second acquisition wait in the isolated runner. Do not change product
runtime timeout or execute initialization multiple times. Hold the lock across
fresh before/after captures and short engine initialization/config preparation
to avoid concurrent legacy incident writes; the existing scheduler is not
disabled, but a normal nonblocking invocation could skip while the shared
lock is held. No new Asset write/migration; reverify the migrated hashes and
backup before/after. An existing lock's normal mode tightening is the only
potential lock metadata change under the prior exact scope. Other independent
producer changes during the fresh interval halt for review.

Exact remaining permitted writes: initialize the still-absent
`state/incidents/pe7.json`, create empty private `state/incidents/pe7/` and
its attributable parent metadata, three already-planned private bounded
configuration files, and new `continuation-*` evidence alongside but never
overwriting the retained original evidence. No operative config, listener,
collection, evaluation, notifications, HA change, scheduling, recurring
activation or automatic retry/rollback. Separate read-only verification
recomputes original/continuation captures, exact difference dispositions and
actual migrated and prepared bytes. A successful continuation does not itself
resolve C21's earlier incomplete P-capture or the remaining P acceptance rows.

Engineering: 94/94 affected tests PASS under POSIX fixture umask 077 (88 prior +
six new), including actual isolated exact migration/backup reconciliation
without epoch rotation, elapsed unadjudicated versus critical drift, fresh
continuation rejection of any Asset write, real same-lock delayed acquisition
then one engine initialization, and timeout without file unlink or engine
mutation. Real PI3 reconciliation and continuation remain unexecuted.

### Bounded preparation written; protected-evidence review — 2026-12-19

PI3 native approved continuation at `cdc4eacbde2a0f0094fcff762b16ed758888d035`:
assessment READY_CONTINUE_WITHOUT_REMIGRATION, no critical historical drift,
empty lock-holder report; exact v2 revision-1 zero-Asset migration and
durability confirmation; original-byte backup
`assets-20261219T142504729670Z-446e79120411.json` (SHA-256
`446e791204110894aad20a6af089b0a6ab090c913f1a11c83e3884e4d4291ad9`).
Migrated store `a8605d0cd7d4ccb92174ec99aa40bde5f6f69a1439d55ae9f0f173bb231ba6b3`.

The operator approved only the continuation. Native result
STOP_CONTINUATION_PROTECTED_DIFFERENCES; nine fresh differences (six admitted,
three unadjudicated); original receipt SHA-256
`a35b571c74d5bafcdff860fecefa8fa74c991407927f0fc6cd88d9372857942c`.
Fresh before/after digests:
`a4d678b54d74783230a385a217bd9d29da4fe95351c12f215980599d2ce441cd` and
`f632843c4df53db62fa7c580ed2825abdd6f4f1ade72c583d2b6965e68bccdb3`,
14:35:11.641614–14:35:19.165991 UTC; 18,380/18,385 objects. Engine SHA-256
`a29f256804990d61c6cda72b5604bbfe89ada96a137d2530139e70a83520eb9e`.
Three private configurations written:
- backend.bounded.json: `529162a5443341444c67ca5df42f84fe78cba998da22fbb67b0c5e754d2f1c85`
- engine.bounded.json: `e51a632f9b9e01283d0a8431b6b2e13d1dfeea6fb53c139e198127098571365e`
- source.bounded.json: `40d3e55f26586b6fda7f2fd2d76f200440e894102b00f38c0b61d969e1aba679`

Source investigation identifies the exact three fresh JSON object bindings:
forecast.json `d9dcca69a432ce6d607e3b2615d439a6f66397d4e72ed120954b8db1292e6005`;
statistics.json `ea16d4d7828c09a27b332044f21f76293cb59ea2f54cf51a5a53e45118c7d0de`;
history_status.json `3c818a1eb2792df1df54cc873f88fcb54ebd3750aefbefce84e45007270b3924`.
All are direct sequential outputs in `pi4/bin/hioc-history-engine.py`,
source SHA-256 `fccc6dda133d4d1bd545906bb25e3aac83b6c4232768d5f21afcb62802f80b23`,
documented five-minute cron. Exact pathname/schedule agreement alone does not
prove the writer. The new read-only review checks actual private receipt,
saved captures, migration, empty engine, finite configs and history output
fingerprints; verifies current writer bytes and crontab against retained
capture, and seeks an exact native cron journal invocation. It does not infer
exclusive writer coverage, alter the original STOP, or grant P acceptance.
The remaining four previously opaque historical IDs match legacy incident
status/active/history/summary outputs; the other 18 elapsed differences are
known PE5, events, inventory and platform artifacts. All 25 remain unadjudicated.
Original migration protected capture has no retained interval; no retroactive
C21 PASS. No remigration, evaluation, notifications, listener or recurring
activation. 98/98 affected tests passed; native review remains pending.

### Independent primary preparation PASS; bounded UI readiness — 2026-12-23

Operator-supplied PI3 independent review at
`ce07505f0b9af3b0aa2a83dd27a647d806c13134` returned
PRIMARY_PREPARATION_READ_ONLY_PASS. Migration proof matches the retained
schema-2.0 store/status/marker and exact backup; engine and all three bounded
config hashes match the approved continuation receipt
`a35b571c74d5bafcdff860fecefa8fa74c991407927f0fc6cd88d9372857942c`.
Source checkout clean on original accepted main
`eb53456f0a2b7f57436e9f820d04b767cffda032`. Listener started false,
recurring activation false, production mutated false, original STOP preserved.

Fresh capture review corroborates exact installed History Engine bytes
`fccc6dda133d4d1bd545906bb25e3aac83b6c4232768d5f21afcb62802f80b23`,
captured user crontab identity and command SHA
`59cc15f0404d6d832f36558fe41920de60a8360cff5b033d4fb46b405c86ec2c`,
same safe regular file owner/group/inode/mode (0644) and ordered write
timestamps: prior 1797690611638094054 ns for all three, new forecast/statistics
1797690912470390056 ns and status 1797690912474390060 ns. Difference between
successive forecast timestamps about 300.832 seconds, final write 4 ms later
and within the saved capture interval. Native launch matching returned none:
HISTORY_NATIVE_LAUNCH_NOT_CORROBORATED; attribution INCOMPLETE,
exclusive_writer_proven=false. This is strong corroboration of expected natural
producer activity, not an authorized difference, direct exclusive writer proof,
or protected PASS. Original interval remains unrecoverable from available
evidence; 25 historical plus 3 fresh differences remain unadjudicated. C21/C23/C24
and final independent acceptance remain OPEN. Do not repeat or undo the valid
migration merely to manufacture a historical interval.

Next engineering action is an actual PI5 activation-readiness baseline (not
a repetition of the historical PE73 delivery). Verify existing durable PI5
toolkit manifest `42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97`,
runner `6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4`,
current local trust, four payloads, current live card/resource and absence of
operator services/components; inspect anchored configuration.yaml hash, mode,
owner and lexical include/operator count without exposing file contents.
Lexical observations are not an HA YAML semantic check. No root home fallback,
install, reseal, credential issue, configuration edit, restart or listener.
Also perform one final non-mutating supplementary PI3 read of the original
History Engine's retained network/host CSV timestamps near the two exact
recorded writes (bounded tail if necessary, no metric disclosure). It may
corroborate both scheduled samples, not exclusive writer or a native journal
launch. No further historical log chasing or repetition implied by missing
data. All prior receipts remain immutable.

Prospective bounded session scope to prepare after these readbacks: use the
already prepared two-Asset operator ACL, foreground finite PI3 backend,
explicit HA operator-only configuration with existing local trust, controlled
Core configuration check/restart and exact restoration boundary. UI operator
identity and native ACL checks precede any explicit Asset creation/save.
Separate HA observation authority, actual source batches, evaluation and
notification delivery retain their original scoped authorization and P rows.
The eight categories must be observed prospectively, and exact authorized
independent producer activity adjudicated from evidence, never a blanket
exception. Preserve the historical evidence gap for explicit independent
disposition prior to closure. No recurring activation. Engineering: 101/101
affected tests passed.

### Finite actual operator UI session — 2026-12-23

Operator-supplied native readiness at `7927616b17d811d48148a88cfe037ced21a4d2d7`:
PI3 TWO_CONSECUTIVE_RETAINED_HISTORY_SAMPLES_CORROBORATED; paired network/host
samples 2026-12-19T14:30:01+00:00 and 14:35:02+00:00, no errors, native launch
journal still not corroborated, exclusive_writer_proven=false and original
migration capture insufficient. Supporting evidence complete within the bounded
read scope; not retrospective C21 PASS. No further historical replay or log
chasing. PI5 HA_BOUNDED_UI_ACTIVATION_BASELINE_OBSERVED: four installed payloads,
one card and resource, Dashboard SHA
`a9504b3ef9e5c71f97ca1dd29558967a7649e67f0db2e3a629a0b617c68a5568`
matches delivery, verified local trust, no operator component/services loaded;
configuration.yaml 1098 bytes, root:root 0644 SHA
`8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1`,
five lexical include lines, zero literal operator mentions. No mutation, no
restart, no recurring activation, no HA observation grant.

Prepared separately authorized first real operator session:
`tools/pe74_operator_session.py`, approval string
PE74_OPERATOR_ONLY_TWO_CREATIONS_APPROVED on each native host. Stock PI3
adapter, existing prepared operator trust/key, exact two approved fixture asset
IDs; scope get, create, result, availability_status only. No update or any
observation trust/endpoint. Independent durable intent, fresh eight-category
PI3 capture before starting and after closing; foreground stock listener at
192.168.100.252:18443 under hard 2400-second GNU timeout, no daemon/service
installation, no cron/fence/legacy process stop. Existing delivery mutex only;
owner excludes other manual Asset/PE7 work. Existing prepared and migration
receipt/engine bytes independently checked. No remigration or initialization.
The only application writes admitted are two explicit human HA Asset creations
through the real installed UI: Wyze Regleta (target) Expected ON and Office Main
Light 1 (peer) Expected OFF, both Infrastructure explicitly OFF, type null.
The UI unchecked/unconfigured distinction matters: set false by toggling ON
then OFF before saving, not by leaving an unset draft. No update/metadata edits,
no arbitrary asset, no CLI creation. Persisted record provenance, exact request
digest, exact native backup chain and durable store revision checked after
listener closes, including prior receipt retained in the next commit's backup
if its request TTL elapsed. Create ACL restricts device IDs and route, not
individual draft field values; wrong fields fail independent primary review
rather than being silently rewritten. Primary session result is not the full
P matrix; no inferred source/evaluation/incident/notification evidence.

PI5 exact durable accepted package/trust, four installed files, dashboard and
disabled service baseline rechecked; mTLS handshake to finite PI3 endpoint
using existing HA credential only, not a forged user operation. Approval covers
two HA Core restarts (brief interruptions to automations/UI), exact original
configuration backup and immutable intent in root-only /data/.hioc-pe74-operator-session-v1,
one private operator-only include in the accepted HA private namespace,
atomic replacement only if exact expected bytes/identity, native HA config
check and restart, service presence readback. No other YAML, Dashboard, trigger,
integration or trust changes. Up to 900 seconds for the genuine human UI;
DONE/STOP/timeout initiates planned exact original-byte restoration, validation
and restart when activation restart was attempted; verify operator absent.
No overwrite of intervening configuration changes. If hard interruption prevents
restoration, retained backup/intent plus distinct explicit pi5-restore entry;
no activation retry; PI3 hard deadline still prevents ongoing backend service.
Backup evidence and unused private include are retained, not recursively deleted.
HA service schema may expose update, but PI3 ACL denies it. No HA observation
or notification grants. Native HA config check is the actual YAML authority.

Prospective C21 captures retain exact changed-object identities and nominate
own application differences only when independently reviewed; unrelated
legacy producer differences are never blanket exempted. The existing original
migration gap and outstanding P rows remain open. 106/106 affected engineering
tests passed, including real isolated two-create backup/receipt chain with
negative scope checks, exact config derivation and descriptor/atomic replace
fixture (fixture owner and ACL seam only; native root/ACL checks are mandatory;
ACL-unknown refusal tested independently). At preparation the finite native session was
unexecuted; actual later outcome follows. No PE-7.4 closure inferred.

### Finite operator session outcome — 2026-12-23

Operator-supplied PI3 and PI5 results for session release
`2f1fe0b84818af828670619b2922812478e95666` (UTC date 2026-12-24).
Both native approvals recorded. PI3 listener ready, no observation or update;
PI5 operator service state not confirmed after activation restart. PI5 original
configuration restored and disabled state verified by its runner; no automatic
retry, no recurring activation, no notification or observation grant.

- PI5 result HA_SESSION_RESTORED_DISABLED; activation_confirmed=false,
  reason=NOT_STARTED, error=HA_SERVICE_STATE_NOT_CONFIRMED,
  configuration_restored=true, restoration_error=null; configuration SHA
  `8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1`.
- PI3 result BOUNDED_CREATION_INCOMPLETE; stop_reason=DONE, listener_ready=true,
  listener_active=false, error=null, verification_error=null, creation_receipts=[],
  asset_count=0, store_revision=1, store SHA
  `a8605d0cd7d4ccb92174ec99aa40bde5f6f69a1439d55ae9f0f173bb231ba6b3`.
- PI3 before capture 04:53:21.899077Z–04:53:29.506382Z SHA
  `0bb50b569319dfdb43932acdf021c0b5da4f0d1094cc99623cae90d29339a82d`;
  after capture 05:00:30.762494Z–05:00:36.996653Z SHA
  `d04552a02b64080414a780be999a90383e5d1571cd98218671653cc758dc74ed`;
  receipt SHA
  `7c9fd4411a88d23934f2c83a59703aa8d9cc44a6e2d7cf77d6fd00cda27637f7`.
  Protection disposition INDEPENDENT_REVIEW_REQUIRED, 21 differences and
  one session candidate; no blanket exemptions, no C21 acceptance. Earlier
  25 historical and three fresh unadjudicated differences and original
  migration capture gap remain preserved.

Additional operator report: once Home Assistant returned after the restoration
restart, all Tuya devices/the whole Tuya integration were not working; the
operator manually reloaded the integration so the instances would show up.
No independent Tuya log or failure timestamp is available in this report.
Preserve the original restoration receipt (configuration and operator-service
state only); do not infer complete HA functional recovery, an enduring Tuya
fault, a HIOC-caused Tuya fault or a common cause with the operator activation
failure. Before any next authorized HA Core restart, include bounded Tuya and
HA service-readiness verification across activation/restoration and explicitly
surface unrelated integration recovery issues. No additional restart or
integration reload authorized by this report. The already published HIOC
read-only diagnosis remains the immediate action unchanged.

Root cause not established by timeout. The original wait_ha collapsed all
polling exceptions into one error; ha_cli did not retain individual check/restart
messages. Next bounded read-only runner `tools/pe74_operator_diagnosis.py`
validates retained receipt/intent, exact original config and absent operator
services; classifies only HIOC startup log categories in the bounded original
interval (04:53:20Z–05:00:40Z; optional local log tails may include adjacent
boots), and tests the exact installed integration imports, retained include
with actual HA YAML loader, credential path checks and local TLS client
constructor in the qualified Core namespace. It checks whether the installed
integration and actual Core config processor expose YAML schema mechanisms;
the absence of a schema alone is not an established failure. No live service
registration, network requests to the backend, credentials exported, restart,
retry or production data mutation. The existing restored disabled state remains
required; failure of the diagnostic itself is not proof of activation cause.
110/110 affected engineering tests passed, including four diagnostic unit tests;
real Core results pending. Retain prior attempt immutably; no repeated migration,
trust provisioning, original session or changes to later roadmap phases.

### Native activation diagnosis and YAML setup candidate — 2026-12-23

Native diagnostic at `a2f8c21fd9a8b30b302683c1d595328861a92c02` returned
PE74_RETAINED_ACTIVATION_DIAGNOSIS, production_mutated=false,
restart_attempted=false, operator_loaded=false, operator_services_present=false.
Retained receipt SHA
`2d4eaf6ca8d73e01a4088911496416f31bcd14fba6fab34684f4cccc2b6ea7e0`,
intent SHA
`63e79921813edb609f04a44e2520a3590cea44c46e2b567467c3fe9d5fe02718`,
retained operator include SHA
`e6f06e550b029dcf6770858435a53b006902166a6e10ca350546d294a45b70e4`,
restored configuration SHA
`8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1`.
Nine Core stages PASS: real YAML loader, exact service imports, installed
operator module, four private credential path checks, real Client construction,
real YAML contract. Actual Core config processor SHA
`25bf491ebcaf39d8f22d86ff58430684d51ea9197c669b5d46ee3fb33aa69c93`;
references CONFIG_SCHEMA and async_validate_config; installed integration
has no CONFIG_SCHEMA or PLATFORM_SCHEMA. Bounded Docker log two discovery
mentions only, no classified setup failure/completion; local log absent and .1
zero domain mentions. No live registration attempted. Do not infer definitive
activation cause from log absence or loader value equality.

Source review identified a specific silent-skip branch at async_setup:
annotated YAML mappings can be dict subclasses retained by HA configuration
processing; exact type check skips nested role handling and finds no root
enabled key. Existing generic Python fixture and prior native value-equality
check missed this behavior. Source references:
https://github.com/home-assistant/core/blob/dev/homeassistant/config.py
and https://annotatedyaml.readthedocs.io/en/stable/annotatedyaml.html .
Upstream code is explanatory; actual local Core version/behavior will be the
authority. The candidate adds a recursive, JSON-compatible local YAML
normalizer only, preserving strict request payload/actor/response verification,
backend authorization and all existing disabled switches. Old SHA
`ebf4d61bdc2bdd1d5757d420c0fd520c08101ff665976d8128c105eb8ad2547d`,
new SHA
`34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7`.
114/114 affected engineering tests passed, including original annotated
silent skip, corrected exact five operator registration intents, disabled
candidate no registration, strict malformed config/wire rejection and
conditional delivery proof gate.

`tools/pe74_ha_yaml_fix.py`: one actual native differential against the pinned
retained operator YAML, exact installed source, exact Core config processor
and modified candidate bytes. In a separate Core Python process, actual YAML
loader and config processor are exercised with a closed integration fixture
and an isolated in-memory service registrar, not a real HA instance. Actual
Client constructor permitted; no service handlers, network, file mutation or
subprocess in the isolated comparison (audit guard); explicit enabled and
disabled controls. Only if original annotated config reproduces zero
registration and corrected config produces five with matching client count,
and disabled produces zero, can next explicit approval
PE74_DISABLED_HA_YAML_FIX_APPROVED permit a one-file disabled replacement.
Root-only /data/.hioc-pe74-ha-yaml-fix-v1 transaction, original byte backup,
prior receipt and config hashes, durable intent, exact target metadata,
atomic replace and separate fresh Core/destination verification and receipt.
No HA Core restart, YAML mutation, service activation, credential changes,
Asset writes, new observation/notification grants or recurring activation. No
automatic retries or rollback on unexpected post-intent drift; review retained
transaction if STOP. Prior session remains immutable, old PE73 delivery
manifest untouched. The approval is limited to this disabled file replacement,
not any future activation. Native comparison and any actual delivery pending.
Tuya recovery and live UI remain required at the next separately authorized
finite activation; P matrix and protection reviews still outstanding.

### Native differential harness correction — 2026-12-23

First native comparison at `7d1e7150f5afb93691542344800e4a7e67c04db2`
returned ISOLATED_NATIVE_SETUP_COMPARISON. Original, corrected enabled and
corrected disabled each reported loader_mapping_subclass=true, result=FAILED,
exception=AttributeError, failure_stage=HA_CONFIG_PROCESSOR. All three stopped
before isolated setup. blocked_side_effect_attempted=false, network_attempted=false,
production_mutated=false, live_services_registered=false; final STOP_NO_FIX_DELIVERY_NATIVE_CAUSE_NOT_PROVEN,
automatic_retry=false, restart_attempted=false. No file delivery/authorization
or transaction occurred. Preserve the first outcome, do not count it as proof
that corrected HIOC passed or failed. Actual HA loader representation is now
confirmed.

Review found actual HA config processor expects Integration.platforms_exists
before probing the optional config platform. The isolated fixture omitted this
method; add a closed config-only method, verify native integration directory
has no config module/directory, supply correct pkg_path and ModuleNotFoundError
name if the processor probes it, and return only safe fixture/API attribute
names on AttributeError. The product patch and all conditional delivery checks
are unchanged. 115/115 affected tests passed (additional native fixture
contract test). Distinct manually executed corrected runner, no automatic
retry of old run: same native proof threshold and same one-file disabled
delivery authorization only after native success. No restart, prior
receipt/evidence preserved; full P acceptance and Tuya recovery verification
remain required. No scope change or roadmap movement.

### Native fix delivered and second finite operator session — 2026-12-23

Native comparison at `1adacee427f304fb2d95f8e1d13792f2cf913d8c`:
all three actual Core comparison cases COMPLETED/returned_true=true;
loader_mapping_subclass=true, processed_mapping_subclass=true,
processed_operator_mapping_subclass=true. Original configured_enabled=true,
zero client constructions and zero service registrations. Corrected enabled,
one real local TLS Client and exactly the five expected isolated registrar
entries: create_asset_policy, get_availability_status, get_operation_result,
get_policy, update_asset_policy. Corrected disabled, zero client construction
and zero registrations. No blocked side effect, network, live service
registration or mutation during proof. Defect reproduction and correction
confirmed in actual installed HA YAML/processor runtime, not yet live setup.

Operator then authorized PE74_DISABLED_HA_YAML_FIX_APPROVED. Successful
NATIVE_YAML_DEFECT_REPRODUCED_FIX_DELIVERED_DISABLED. Exact old source and
backup SHA `ebf4d61bdc2bdd1d5757d420c0fd520c08101ff665976d8128c105eb8ad2547d`;
new source SHA `34aa993c496e17bf313d36ebd44cbc6b2721f4293227f0b20018a0866bc3f9a7`;
configuration SHA `8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1`;
native proof SHA `c550989a799c8641a82cc7671bb078b541195af25ef7344ff9dae35034f43526`;
receipt SHA `13e6592a8e4f9ee688f0518982c3e8e0e7069d1bb24c0b6c48b412143ff3e35b`.
Production mutation strictly the approved disabled one-file successor plus
backup and durable transaction evidence; no HA restart, active services,
recurring activation or retry. Preserve original accepted PE73 manifest and
all prior receipts. This does not close PE-7.4.

Prepared distinct v2 finite session `tools/pe74_operator_session_v2.py`, both
hosts separately authorize PE74_V2_OPERATOR_ONLY_TWO_CREATIONS_APPROVED.
PI3 verifies v1 stopped/empty receipt and existing exact migrated store,
prepared runtime and trust; new v2 evidence prefix, no repeat of v1, no
remigration. Same two-device ACL without update/observation, same 2400s hard
foreground listener, exact human creates and backup/request verification,
new independent protected intervals, no P or C21 acceptance inferred. PI5
verifies exact fix receipt, previous HA receipt, original source backup,
fix intent/native proof, source SHA and all other accepted HA files and trust.
Reuse the exact private v1 include without rewriting it; exact config backup and
distinct /data/.hioc-pe74-operator-session-v2 durable intent; two explicitly
authorized Core restarts, no other writes except the temporary configuration
and evidence; no automatic retry. Strictly no observer, scheduler, notification
or policy-update grant.

Tuya operational protection: before authorization and immediately before
activation, verify disabled HIOC, Core readiness (reported RUNNING when
available), Tuya component and nonempty available Tuya cohort using actual
read-only config/entity_registry/list_for_display and get_states. These fixed
reads use existing Supervisor-authenticated local transport; registry and
state data transient in memory, only hashed Tuya entity IDs and availability
classes retained in private intent, only counts/digests exported, no raw
entity data/other integrations retained or HIOC evidence ingestion. Require all
baseline enabled registered, present and available Tuya entity identities
respectively remain registered, present and available after each restart;
ignore normal on/off changes and do not require initially unavailable entities
to become available. Maximum 300-second/20-observation startup polling on
each restart, stage-specific sanitized error codes and counts; exact HIOC
service state separately checked. UI starts only when activation and Tuya
recovery ready; maximum 900s, explicit DONE or STOP. Always restore exact
original config if safe; report config restoration separately from operator
absence and Tuya recovery. No automatic Tuya reload; if Tuya recovery fails
after restoration, preserve distinct warning and operator can review/reload
manually, never automatically restart a disabled healthy HA again. Explicit
interruption recovery entry only if actual disabled state not established.
No claims about universal HA integration health or Tuya physical-device
availability. Native read-only health API shape and actual v2 session remain
to be observed; tests 122/122 (seven new focused receipt, projection,
read scope, readiness and v2 namespace tests). This is the next existing
checkpoint, not a new phase. All historic and fresh protection/P gaps remain.

### Third finite operator session: actual UI creation result — 2026-12-24

Owner-supplied v3 actual browser and production receipts at `19b2e72b21fd0bbba34a27494e37a93a6ac0b5a1` (Costa Rica 2026-12-24): corrected selector stays open and looks better; exact IDs used because inventory labels are not the HA friendly names. Both actual UI saves succeeded. PI3 TWO_EXPLICIT_HA_CREATIONS_VERIFIED, two Assets each revision 1, store revisions 2 and 3, final store SHA `ae6d4cd2005941fe6fee80544841d6dc8ecbd9f707a5c54a2a347e56aa12cdcc`, receipt `4409955990324edffdad59beec9bb776d3ab7a31450365d52f12ea18d7d9a895`. Wyze Regleta Expected ON (receipt `0015ebfc041083c5552fed2e73d6cef8e64dbd49ee855cac3d940601b6da98a0`), Office Main Light 1 Expected OFF (receipt `834e4703185a0fc64b1b37bc2d57089fa3480939244c41bc2bb10dce12e312fb`), both explicit Infrastructure OFF/type null; checked actual revision, operator provenance, immutable native backup chain and exact request digest. Listener stopped, no errors, no update grant, no observations/evaluation/notifications/recurring activation. Before capture `f2342c2b122b4d80d8c6edf2bf9ee86f67eddae5817709d9d1b42c7114ef3e39` and after `2442b33d27889485c8e0eff32228ef3fa01aa33289dcfe5f15501df7c3145828`, 18 differences, seven nominated session candidates, none yet independently adjudicated by the session runner.

PI5 HA_SESSION_RESTORED_DISABLED; actual five operator services during activation, original configuration restored SHA `8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1`, no operator services after restoration, error/restoration_error null. Tuya 97/97 present, all 86 baseline-available recovered, 11 pre-existing unavailable/unknown; no reload/retry of the two planned restarts. Canonical owner-supplied HA receipt SHA `5443fd3ee9b07c50f6f4f06d89aa2cc38027aec675c6616848fb5460f79203f5` (native retained receipt not yet independently reread). UI creation and explicit ON/OFF persistence primary evidence now established; evaluated state, incident/notification effects and remaining P-matrix transitions are not established.

Next: single PI3 read-only review of retained v1/v2/v3 protection captures and actual two-create native backup/receipt chain (`tools/pe74_operator_evidence_review.py`), with exact current disabled runtime, store, prepared profile/config, engine and empty observation state bound. No fresh expensive capture, no historical log chasing, no repeat migration, no HA restart, no further policy creates, no approval prompt. Reproduce exact 21/9/18 change rows from retained data; assess seven v3 creation-owned candidates only against actual native store/backup and fingerprint evidence. Retain all other differences with declared artifacts, never infer writer authority from metadata alone. Original missing pre/post interval and existing historical P differences remain explicitly open. Four isolated reviewer checks passed; native review pending. Then proceed within existing approved two-Asset scope to bounded actual source ingress and application/evaluation on the real stored policies, including positive baseline and controlled negative/recovery evidence, excluded peer behavior, incident/outbox and truthful UI status; validate remaining applicable P rows using accepted R evidence where appropriate, no invented native results, no recurring activation until PE-7.5. Human-friendly naming remains separate from this exact identity-based acceptance.

T01/T02 P persistence sub-evidence PASS; C01/C03/C07/C19 actual strong-create/authenticated-operator/ACK aspects proven by the retained creation chain. T01 evaluation new baseline, T02 NOT_MONITORED evaluation and all other unexecuted mandatory native transition aspects remain open. Not a complete P matrix PASS.

### Native creation review and bounded source/evaluation session preparation — 2026-12-24

Owner-supplied native PI3 review at `54189afe6ecee19110ffe3621f40b80ad474cc86`: OPERATOR_CREATIONS_AND_PROTECTION_REVIEWED, canonical supplied report SHA `58f40265965f4249c730dc40fda594dad8552edacf203988b36ebcab79581a52`; exact revision-3 two-Asset store, both creation receipts, seven v3 owned change candidates verified, retained v1/v2/v3 differences reproduced 21/9/18. All other 41 findings UNADJUDICATED_METADATA_COMPATIBLE, consisting of existing producer/lock metadata changes (including PE5 publication and legacy incident/history/inventory); no inference of exact writer or independent protected acceptance. Original migration interval gap and earlier P gaps retained. No production mutation, listener, observation or evaluation executed by the review.

Next single native operation: `tools/pe74_source_evaluation_session.py` on PI3. Use retained exact two-Asset store and profiles, dedicated source-only mTLS/HMAC scope with all HA operator grants disabled, no remote observation grants; exact installed source and adapter, least-privilege uid/gid 1000 NET_RAW-only subprocess with no persistent capabilities, finite foreground hard 1200-second child windows; no new HA restart, no policy writes, no operational config or schedule. Existing engine's exact `run_availability_cycle` function invoked with real persisted observations, notification transport and publication absent, no legacy engine invocation; do not claim the full operational wrapper or actual notification delivery. Bind actual source acknowledgement to stored sample IDs/digest. One healthy baseline, three controlled negative rounds, two positive recovery rounds, 67-second minimum time between collection launches within approved 60+15 cadence for consecutive negative/recovery rounds. Maximum six rounds, 36 application requests, stop on unexpected evidence, drift, or missed bounds; no automatic retry. Owner must safely disconnect ONLY the existing Regleta target and restore its original condition, after actual baseline and third negative respectively; pressing Enter marks only physical action completion, not authorization. Peer remains powered/connected. Expected target AVAILABLE, DEGRADED, DEGRADED, OFFLINE, RECOVERING, AVAILABLE, peer NOT_MONITORED throughout, exact applied revision 1 on each, one warning episode detected/active/recovering/resolved, only two pending test events, no authorization/transport. No synthetic network results or inference of root cause. Retain exact prospective before/after capture and per-round private receipt; status checked from actual engine reader, not live HA UI. Test outbox must be adjudicated before any recurring/notification activation; preserve all test evidence. Three targeted fixture tests PASS; actual source/application test pending. Additional native P transitions and protection disposition remain required; no PE-7.5 activation inferred.

## 3. PE-8 functional-impact interface proposal

PROPOSED ONLY; no runtime schema, source permission, relationship type, endpoint,
collector or production claim is adopted. Approved roadmap requirement:
docs/HIOC_MASTER_PLAN.md:2606–2609 maps HA automations/scripts/scenes/triggers/entities/
Assets to operator-visible functional impact. PE-8 owns functional relationships;
it does not assert the technical failure cause owned by PE-9.

### Candidate component boundaries

| Component | Proposed input/output responsibility | Existing reuse and blocked decisions |
| --- | --- | --- |
| Source adapter | Accept an immutable, bounded, capability-qualified export from an approved HA interface; return source identity, observation scope and completeness without secrets | PE-4 registry evidence does not itself authorize automation-config access. Exact supported interface/permission/data minimization needs design/observed capability. No production discovery is prepared here. |
| Identity resolver | Resolve source-owned references only against accepted Asset/device/entity associations; return a confirmed reference or an explicit unresolved/ambiguous result | Reuse stable IDs and accepted associations; no heuristic physical merging, invented ID or public-inventory write. Reference/version contract needs acceptance. |
| Functional relation builder | Construct only source-supported functional relations and retain provenance; preserve unresolved dynamic/template references | Exact relation vocabulary/direction, handling of indirect/dynamic references, dedup and stable relation identity remain design decisions. Mere presence of an automation is not proof of a working function. |
| Impact query | Explain which functions depend on a selected accepted reference, with evidence scope, incompleteness and unresolved relations visible | Reuse shared incidents/notification/Dashboard models; do not create another graph/UI/incident engine or select severity policy. |

Proposed pure evaluation seam: validated immutable source snapshot plus accepted
identity bindings in; bounded source-supported relations and explicit unresolved
results out. This seam is an implementation proposal, not an approved signature or
schema. It must not acquire credentials, call HA, write Assets, infer availability,
or mutate public projections. Existing delivery uses only HIOC Dashboard v2.

### Implementation/fixture plan once the unresolved contract is approved

1. Pin source schema/capability, identity/version references and relationship
   semantics before naming runtime files or serialized fields.
2. Build the smallest pure resolver/builder candidate in an isolated branch if the
   conditional engineering criteria and explicit phase-entry contract permit it.
3. Use synthetic direct trigger/action references; scripts/scenes; nested calls;
   missing entities; ambiguous bindings; templated/dynamic references; cyclic
   relations; duplicate snapshots; malformed/oversized input and secret fields.
4. Require deterministic, non-mutating results; complete provenance and explicit
   unknowns; no fabricated causal/operational conclusion; no private-output leakage.
5. Review integration with existing source, graph, Asset and Dashboard contracts.
   Deployment/acceptance and lifecycle remain in their approved sequence.

Not ready to implement a complete PE-8 adapter or serialized relation model until
the listed decisions are settled. The proposed fixture inventory can be prepared
independently without claiming the sources or interfaces exist in production.

## 4. PE-9 technical dependency interface proposal

PROPOSED ONLY. Approved scope: docs/HIOC_MASTER_PLAN.md:2610–2616 and2752–2775;
technical services, dependency/cause, failure propagation and infrastructure topology.
It consumes/relates to PE-8 functional impact rather than replacing it. Surveillance
must later consume shared camera/WAN/cloud/HA/MQTT/recorder/storage dependencies,
not a separate graph or one incident for every downstream camera.

Existing inventory.py:1485 build_topology(), :1512 build_dependencies() and :1529
enrich_services() already produce inventory projection relationships. These must
be inspected and reused at an accepted integration seam, not duplicated or modified
under an isolated future candidate without the necessary authority. Their existence
does not establish a complete technical-causality contract.

| Proposed component | Exact proposed boundary | Required decisions/evidence before implementation |
| --- | --- | --- |
| Relationship evidence adapter | Read approved immutable service/inventory/config observations with source/time/quality; no active scanning or runtime changes | Accepted sources, permission/capability contract and freshness/completeness semantics. |
| Dependency resolver | Produce only evidence-supported technical dependency candidates, preserving confirmed/operator-managed versus inferred authority | Edge vocabulary/direction, stable node/relation identity, conflict precedence, cycles and operator approval. |
| Propagation/impact evaluator | Given accepted graph and source-quality-qualified fault evidence, identify reachable affected domains/functions and uncertainty | AND/OR/redundancy/alternative-route semantics, evidence qualification, source failure vs service failure and multi-fault behavior. |
| Shared presentation/handoff | Explain root-cause candidates and affected functions through existing incident/notification/Dashboard patterns | Dedup/correlation authority, severity and integration/storage policy; no automatic recovery. |

Potential isolated pure seam after contract approval: accepted graph plus qualified
input evidence in; explained affected nodes/paths and bounded uncertainty out.
Do not interpret simple reachability as proof of causal failure, invent redundancy
semantics or turn missing graph edges into evidence of independence.

Fixture inventory: linear chain, shared dependency, duplicate relation, cycle,
disconnected node, conflicting evidence, stale/unavailable source, explicitly modeled
alternative paths, multiple simultaneous failures and source-limited unknowns.
No fixture can decide unresolved policy. It must preserve Asset identity, public
inventory, MQTT, current incident behavior and original production components.

No complete PE-9 implementation is ready before the listed semantics/source contract
is accepted. Preparing fixture descriptions and integration seams does not advance
the phase or create a new architecture.

## 5. Retention/archive decision worksheet

Status: PROPOSAL/UNRESOLVED. Authority: MasterPlan:2448–2457,2631–2634,
5865–5907; PASSIVE_ENRICHMENT_ARCHITECTURE.md:403–453. Asset policy must precede
aggressive archival; stale age alone is insufficient. No deletion/expiry threshold,
new schema/lifecycle state, historian rewrite or scheduler is selected here.

| Decision | Facts required | Safe boundary pending decision |
| --- | --- | --- |
| Retention population and ownership | Which observations, enrichment, Assets, projections, incidents/history and backups are governed by each policy; authoritative writers/readers | Do not conflate disposable observation projections with operator intent or immutable history. |
| Active/retired/archived policy | Accepted lifecycle vocabulary, operator authority and protections for monitored/infrastructure/intentional-offline Assets | Do not infer retirement/deletion from passive absence, lease expiry or stale enrichment. |
| Historical identity continuity | Whether historical weak IDs stay immutable, resolve through approved aliases/promotions, or migrate; explicit ambiguous/randomized-MAC linkage policy | No heuristic physical merging, implicit alias table or loss of evidence references. |
| Eligibility and timing | Approved age/source-quality/usefulness conditions, exclusions, clock semantics and bounded operator review | No chosen age threshold or automatic eligibility decision in this worksheet. |
| Archive format, privacy and access | Storage schema/location, owner/mode/ACL, versioning, encryption/secret boundaries, export readers and data minimization | No new private/public field, credential copy or off-device destination is approved. |
| Restore and transaction behavior | Stable identity/revisions, concurrent-writer guards, durable intent/backup, interrupted-state handling, exact readback and rollback disposition | No cleanup, automatic recovery, history rewrite or duplicate Asset creation. |
| Backup/DR and capacity | Approved retained backup coverage, off-device custody/restore evidence, capacity limits and safe failure behavior | Archive existence is not backup or disaster-recovery proof. No production cleanup to make space. |
| Acceptance and operational cadence | Bounded fixture/production scope, protection captures, authorization, independent review and any later recurring schedule | No native action, scheduler or retention activation by preparing this document. |

Implementation-ready sequence after decisions: inventory existing readers/writers
and schemas; approve a closed policy/transaction contract; create an isolated pure
eligibility evaluator and transaction fixtures where permitted; qualify historical
references/privacy/restore; separately authorize bounded native delivery/evidence;
activate only after the owning acceptance gate. No speculative archive engine is
needed before policy approval.

### Current proposed retention and archival policy — 2026-12-31

**Status: READY_FOR_OWNER_POLICY_DECISION / NOT_APPROVED / NOT_IMPLEMENTED.** PE-7.6 is complete at the published and synchronized release `7a7aa5b5deb2b62b6ddfa776ea767e2dccfa153f`. This is the existing post-PE-7.6 Asset Evolution/Retention checkpoint, not another phase. This proposal selects policy defaults for owner approval as one package; no production mutation, new source, job, schema, broad discovery, backup transfer, or deletion is authorized by the design. Implementation, actual capacity admission, and historical identity migration remain subject to their existing dependent gates.

#### 5A. Authoritative baseline and policy boundaries

- Canonical inventory is a producer-owned technical record; the current merge retains previous devices and distinguishes observed positive evidence from DHCP assignment. Code defaults for staleness/offline (`900/3600` seconds in `pi4/lib/hioc/inventory.py`) do not define retirement/retention, and effective live overrides are unknown. A source absence, lease expiry, rotating MAC, failed/partial collection, address reassignment, stale enrichment or HA state is not physical nonexistence or authorization to retire.
- Accepted PE-2 preserves private versioned Asset metadata and orphaned records; pre-mutation backups in `backups/assets` are protected. PE-7 adds separate expected availability, infrastructure and revision-based applied state. Lifecycle fields/alias schema are not asserted to exist. Existing policy and grants remain intact.
- `state/incidents/pe7.json` is authoritative incident/evaluation/outbox state; its validator bounds cases/evaluations at 4096 and outbox at 8192. The legacy incident engine has code defaults of 100 history entries and event retention 500 (effective settings not inferred). Current projections/current evidence, closure reports, completed histories and send-dedup records are distinct. No limit relaxation, replay or routine removal of live case/outbox entries.
- December 17 disk exhaustion and 33 large historical backup archives establish a material capacity risk. The existing essential Pi-hole/host backup arrangement (two verified recovery points locally and two independent PI5 copies) excludes HIOC runtime and is not a HIOC archival/restore guarantee. Pi-hole query/network retention (15/91 days) and DHCP lease duration (24 hours) remain separate, unchanged. No assumption of present free space from historical 12 GiB observed in December.
- Source facts: `PASSIVE_ENRICHMENT_ARCHITECTURE.md`, `PE2_ASSET_FOUNDATION_SPEC.md`, `PE2_ASSET_IMPLEMENTATION_DESIGN.md`, `PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION_CONTRACT.md`, `PE7_TARGETED_OBSERVATION_AND_ROADMAP_AMENDMENT.md`, `PI3_INFRASTRUCTURE_RECOVERY_2026-12-17.md`, and reviewed runtime source on the synchronized PE-7.6 tree. Preserve existing producer contracts until a separately accepted successor.

#### 5B. Asset-aware lifecycle and retention matrix (recommended defaults)

All periods are elapsed UTC time, not lease duration, calendar-day labels or an offline timer. Defaults configurable per approved data class, never bypass hard protections. Age makes a record a candidate, not eligible by itself.

| Population | Hot/display and archival rule | Destructive disposition |
| --- | --- | --- |
| Infrastructure, operator-managed/named Assets, expected-online IoT, intentional-off devices, degraded/offline/unknown managed Assets, Assets with any relationship, unresolved incident, authorization or referenced evidence | Keep authoritative Asset and resolvable identity for its full life; no age-based retirement. Explicit operator retirement only after dependency/incident/policy review; archived Asset remains accessible to history and read-only lookup. | No automatic deletion; individually authorized after applicable continuity/privacy/restore gates. |
| Unmanaged positively classified transient client, no Asset/known infrastructure/monitoring or dependency/reference | Mark stale only under existing status rules; after 30 days since last qualified positive observation, eligible for inactive-view grouping, not a fabricated health change. After 90 days, candidate for non-destructive archive. Require exclusion checks and healthy relevant source evidence as below. | After 365 days in verified archive, candidate for explicit reviewed batch deletion only if no references, obligations or hold and restore proven; preserve needed immutable reference/continuity records. No automatic expiry mutation. |
| Unclassified, weak or conflicting identities, randomized-MAC ambiguities, orphaned Asset/evidence, missing or uncertain timestamps | Separate review/quarantine, no destructive action or inferred identity merge. Do not promote classification suggestion to approved transient status. | Retain until reviewed. |
| Fresh observations / latest enrichment and current projections | Keep latest accepted current snapshot and required last-known-good/freshness/identity/correlation metadata; replacement only through existing authoritative writer. Snapshot is not an archive. Preserve exact freshness/receipt semantics. | Only superseded, unreferenced, reproducible copies may be pruned by future producer-approved policy; never delete failed-source LKG solely on age. |
| Historical routine raw telemetry (if/when supported) | 7 days raw; hourly aggregates 90 days; daily aggregates 24 months; monthly aggregates 5 years, then review; proposed upper retention for future high-frequency history, not mandated creation of raw logs. | Expire only verified nonessential raw/aggregate partitions after coverage, quality and reference checks; if data not aggregated or evidence referenced, hold. Do not change existing history limits under this design. |
| Incident and recovery evidence, operator policy/revision history, notification outcomes and dedup/replay evidence, approval and audit receipts | Keep full closed incident record in hot history for 90 days where feasible; then verified private archive with durable stable index. Keep protected incident/approval/revision history and minimal non-replay identifiers indefinitely subject to capacity/explicit privacy review. Active/pending/uncertain cases and grants never archive by age. | No automatic deletion of authoritative event/case IDs, dedup identifiers, acceptance receipts or referenced evidence. Terminal payload compaction only via future schema/reader migration with exact proof of no replay or duplicate episode. |
| Routine operational logs and scratch/debug output (not evidence/receipts) | 14 days hot; optional compressed 30-day maximum for sanitized routine diagnostics; use existing logging ownership and configured bounded rotation where available. | Future owner-approved producer rotation only; hold unresolved incident and acceptance evidence. Never classify arbitrary files by directory/age alone. |
| HIOC versioned recovery points (not PI-hole backups) | Propose retain all validated pre-mutation Asset backups for 30 days, plus latest two usable points, all unresolved transaction/hold/acceptance anchors, one verified weekly point for 12 weeks and one monthly point for 12 months. Keep immutable exact audit/revision evidence independent of rotation. No existing backup removed until backup lineage, each required restore point and off-device recovery have been qualified; no new backup cadence/remote destination implied. | Only verified superseded backups outside this coverage with explicit batch disposition after restore proof. Existing legacy archives and PE-7 evidence preserved. |

#### 5C. Exact eligibility, identity and conflict rules

Future archival eligibility is a conjunction: (1) explicit approved transient classification, not only inferred suggestion; (2) no persisted Asset even with policy OFF/null, no known infrastructure/expected-availability binding, active alert or case, current service/automation/association/dependency reference, outstanding authorization, unresolved observation/replay references, or hold; (3) valid qualified last-positive timestamp and elapsed threshold; (4) at least two normal complete healthy relevant source cycles separated by at least 24 h, no new positive evidence, no lease/association indicating a currently relevant client and no missing/reduced source coverage; this supports safe archival, not negative/offline authority; (5) stable identity, no ambiguity/weak promotion or conflicting record; (6) current generation and reference checks repeated under accepted writer guards. An unsupported or missing input blocks eligibility. No new probes or caches of raw private registry data to qualify.

A read-only candidate list presents reason, class, age, hold, reference counts, latest verified source freshness and projected storage savings, without secrets. Manual approved batch can cover many eligible records in one action; no separate prompt per item. Initially archive/restore requires one bounded explicit operation approval; no unattended archival or deletion schedule at this checkpoint. New positive observation, source failure, identity conflict or a new reference invalidates an outstanding candidate and aborts affected transaction. Retired managed Assets keep operator intent, policy history, identity and archival reason; retirement is not OFFLINE or a recovery event. On return of an archived same verified identity, resolve to original stable ID and evidence index; no duplicate Asset, automatic reenabling monitoring, timestamp reset or arbitrary merging. Ambiguous return is review-only. Immutable past IDs are not rewritten; future alias/promotion/rotated-MAC linkage may resolve through approved identity continuity, never heuristic merge. An unresolved historical identity migration is a blocking dependency for any operation that would break references. No automatic resurrection of revoked policies, grants or events.

#### 5D. Archive/privacy/export/restore and storage design

Authoritative writer remains owner of each domain; no generic filesystem sweeper or second writer. Proposed logical private archive rooted under existing HIOC state/backups governance (exact versioned paths, schema and owner bound before implementation), directories 0700, files 0600, existing service UID, no symlink/traversal/hardlink substitution, no public MQTT raw projection, Git, HA dashboard disclosure or external transfer by default. Closed versioned envelope: domain, stable record ID, original schema/revision, archive UTC, policy/reason, source provenance, relevant immutable references, exact source content digest, archive digest/size, transaction identity and index; preserve original bytes where required. Redacted export only with explicit purpose and allowlisted fields; raw backup, IDs and credentials remain private; encryption at rest for off-device copies, keys separate, authorized transport and least-privilege restore. Existing PI5 essential backup path not automatically repurposed.

Copy/verify before any live removal. Stage unique same-filesystem private temp, validate schema/identity/reference map and exact digest, fsync content+directory, commit archive/index with durable intent and before/after digest, confirm readback/restore, then remove only exact authorized live record under owning writer lock and CAS generation. This is a future transaction contract, not an assumption of atomic multi-file replacement. No nested lock acquisition or deleting lock files. Interrupt before archival readback: original remains authoritative. Interrupt after archival commit/before removal: retained both, transaction pending, no duplicate publication, inspect digest/intent and require explicit recovery. Unknown commit, corruption, lock timeout, insufficient space, permission, unresolved refs or failed restore: stop, preserve valid original and archive, no automatic destructive retry. Restore uses closed schema/path/digest and owner authority; restore to same stable identity only after reference, revision, current positive evidence, policy and incident/outbox checks, produce new valid revision where required, never roll back revisions or replay events. Verify exact scope and third-party reader compatibility; rollback is scoped not state-wide restoration. No full filesystem backup execution proposed on PI3.

#### 5E. Capacity and admission (proposed initial safety margins)

Use filesystem usage including allocated bytes and separate storage domains, not sum of logical JSON alone; verify current free bytes, disk/inode capacity, per-domain record counts/allocated size, approximate daily growth via existing metrics or passive measurements. No filesystem scan of unrelated private paths or new collector permitted by design. Warn at >=70% used or >=70% of an existing validated record limit. Block new optional archive/backup work and broader discovery admission at >=80% used or projected post-operation free space below max(2 GiB, 10% of filesystem capacity), or >=90% of a hard record/inode limit; critical at >=90% filesystem/record/inode use or loss of reserve. These thresholds do not stop essential DNS/DHCP/incident producers or change existing limits; issue local status and existing approved alert path (mobile delivery not guaranteed). Do not launch bulk cleanup, automatic deletion, aggressive discovery, large SQLite copies or competing jobs to make room. Before archive or backup require free space for simultaneous source, new archive, staging and required backup with safety reserve, no unexpected write/IO pressure, validated exact byte/candidate cap and bounded duration. Future initial batch cap <=25 eligible records, <=16 MiB new archive bytes, <=30 s work per invocation; tighten based on measured resources, do not force a timed-out retry. For PE-7 cases/outbox and replay dedup cap, never truncate/drop live evidence; evaluate terminal compaction with replay-safe durable index before larger populations. Threshold alerts are a forecast signal, not permission to prune.

#### 5F. Acceptance and ordered handoff

Owner adoption of this design is the only policy decision currently requested. Existing implementation authority remains separate: inventory actual enrolled producers/retention and reader paths, native capacity and current references without content disclosure, identify exact scope/guard/schema and all unresolved migration/identity gates; test pure classification and allowed/denied matrix, references/new evidence races, partial source/clock, capacity boundaries, transaction crashes, privacy/export and restore/replay. Validate affected code/reader/security scope only per approved risk-based C20, no unrelated full-suite rerun. Then separate bounded native non-destructive archive/restore qualification and independently reviewed protection captures, exact backup/restore; any destructive pruning requires its own exact approved batch and proof. No continuous activation or broad discovery until applicable capacity/archival controls are implemented and proven. PE-8 may follow the approved design gate per roadmap, while mandatory implementation remains tracked in the existing retention implementation gate before dependent Phase7B.3 scale and every destructive mutation. PE-9 and PE-10 remain ordered. No alteration of PE-7 acceptance limitations, legacy backup policy, HA source authority, friendly-name roadmap or scheduled monitoring.

## 6. Integration and effort assumptions

This worksheet preparation is independent of the current PE-7.3 input blocker.
Implementation, integration, production delivery and acceptance are not equivalent.
No candidate branch or executable component is created by this document.

The consolidated effort ranges and assumptions appear in the complete frontier
below. They describe further contract/evidence preparation after this initial
worksheet, not work already implemented or a delivery commitment. Actual runtime
implementation estimates require approved schemas, sources and semantics first;
native waiting, operator availability and unknown production behavior are excluded.

The next operational action remains the corrected, immutable-source-bound
PE-7.3 command under separate operator authorization, not any future-phase action.
After delivery/independent acceptance: PE-7.4 bounded P evidence, PE-7.5 A evidence,
PE-7.6 final closure, then the ordered later roadmap. Parallel engineering candidates
may exist only where every conditional authorization requirement and explicit
phase-entry contract permits; none may merge speculative functionality into main.

---

## 7. Complete remaining-project engineering frontier

Planning only. No future-phase architecture is adopted, implementation integrated, production delivered, function activated or acceptance granted by this document. PE73_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED; PRODUCTION_EXECUTION=NOT_AUTHORIZED; AUTOMATIC_RETRY=DISABLED.

### Authority and classification

The supplemental parallel authorization permits category B and independently specified category C engineering when ALL seven conditions pass: approved exact requirements; no unresolved architecture/policy; no assumed preceding production acceptance; isolated qualification possible; no accepted production component modified; no explicit contractual advance-entry prohibition overridden; no lifecycle advancement. Candidate isolation/publication requirements still apply. This is conditional authority, not a blanket future-phase ban.

A: specified and already authorized. B: specified/independent, conditionally authorized now. C: partly specified, with independent preparation or components. D: unresolved architecture/policy. E: native evidence or prerequisite acceptance. Classifications below apply to atoms, not entire phases.

Result: no ADDITIONAL future-phase executable package was established as satisfying all seven conditions. PE-7.3 corrections are category A. Existing PE-7 Asset/migration/editor/evaluation capabilities and their synthetic fixtures already exist; duplicating them is not progress. Outcome-level future plans do not establish closed source, privacy, schema, policy and integration contracts. No speculative branch or commit is warranted merely to populate a report. This conclusion preserves the conditional grant: a later demonstrably eligible atomic component may use it without reimposing a generic sequential-engineering ban.

### Frontier matrix

| Package | Category and independent work | Actual remaining boundary |
| --- | --- | --- |
| PE-7.3 terminal/input/diagnostics and demonstrated delivery defects | A: bounded implementation, qualification, packaging and publication | Native production result remains E; no preparation retry here. |
| PE-7.3 nine-operation handoff | A: exact receipt/status/allowed-state/stop checklist | E: actual trust, installed HA and transaction observations; no invented production facts. |
| PE-7.4 migration, creation, policy/UI and evaluation | C: C01-C24/T01-T14 worksheet using existing implementation/evidence | E: approved Assets, profiles, actual UI/evaluation/P evidence and separate execution authority. Existing source and tests do not need replacement. |
| PE-7.5 recurring execution/notifications | C: job/lock/schedule, overlap, missed-cycle, restart/freshness/delivery acceptance plan | D/E: actual numeric profiles, schedule/recipient facts, accepted P evidence, activation and >=3 natural cycles. |
| PE-7.6 closure | C: final evidence index/template | E: complete accepted P/A evidence; repository tests cannot close it early. |
| PE-8 functional automation impact | C: source-authority, privacy, reference-resolution and interface proposal | D: accepted automation/script/scene acquisition interface; dynamic-template/missing-reference semantics; closed relationship schema. |
| PE-9 technical dependency intelligence | C: inventory existing graphs; propose edge authority/conflict/cycle/shared-root/uncertainty contracts | D: causal-edge semantics and integration/storage contract. Existing inventory graph producers are accepted components, not disposable prototypes. |
| PE-10 integration/entity freshness | C: ten-layer evidence map and safe source qualification proposal | D/E: mechanism, cadence, approved APIs, corroboration and actual installed capability. |
| PE-10 Cast/media assurance | C: layered non-disruptive observation matrix | D/E: harmless application probe/interface contract. Never play media merely to prove health. |
| Surveillance 1: inventory/policy/addressing | C: Asset extension and identity/address-authority worksheet | D/E: future fields, camera policies, actual capabilities; reservations/address changes require separate authority. |
| Surveillance 2: layered health | C: vendor/path evidence map, shared-root and privacy scenarios | D/E: installed-version source contracts, cadence and approved non-secret fields. |
| Surveillance 3: recording/protection | C: continuous/event recording and media-integrity acceptance matrix | D/E: thresholds, cadence, media tool/API, protection schema and actual footage evidence explicitly remain future decisions. |
| Surveillance 4: Ring capture POC | C: T0-T4 timing, failure and coverage protocol | E: separately authorized production experiment; no capture/fault injection now. |
| Surveillance 5: Ring Protect decision | C: measured capture/latency/integrity/coverage worksheet | D/E: extended POC evidence; no subscription conclusion or cancellation. |
| Surveillance 6 / general remediation | C: hazard/authorization/cooldown/post-validation requirements | D/E: selected policy and safe recovery proof; no implicit automatic action. |
| DHCP capacity/transaction monitoring | C: source/pool/lease authority and normal/warn/critical/exhaustion/selective-failure fixtures | D/E: collection mechanism, threshold/incident policy and native evidence. A standalone arithmetic helper would not deliver the specified capability. |
| Compatibility Dashboard/persistent notification UX | C: status-to-message and quiet-compatible/updated acceptance proposal | D: significant-degradation/severity/routing/quiet-period/presentation choices. Existing compatibility producer remains protected. |
| UPS/NUT and internet notification semantics | C: state/cause/severity/action decision worksheet | D: severity, thresholds, rate limiting and delivery policy; no guessed mappings. |
| Retention/archive | C: domain/protection/archive/restore/continuity decision worksheet | D: approved lifecycle, age/deletion, archive format and restoration semantics absent; no pruning. |
| Historical/randomized-MAC identity continuity | C: consequences of immutable evidence IDs versus alias/promotion/migration | D: explicit deferred identity architecture; never guess that rotated MACs are one physical device. |
| Deferred local/canonical-address hardening | C: general-case/evidence-gap inventory, separate from completed selector correction | D/E: unresolved rules/observations; no new demonstrated source defect or authorized production exception. |
| Backup/DR/hardware migration | C: service/config/state/secret/ACL/scheduler/network inventory and restore matrix | D/E: custody, off-device storage, encryption, complete-host restore and migration contracts. Release backups alone are not host DR. |
| Abrupt-power-loss/cold boot | C: persistence/ordering/retry/incident evidence plan | E: separately authorized actual fault/boot proof; synthetic fixtures cannot establish it. |
| Incident-history validator hardening | C: exact/legacy-field and mixed-schema decision inventory | D: unresolved normalization/compatibility rules; changing accepted validator fails the protected-component condition; duplicate validator prohibited. |
| Trends, prediction, analytics and graph visualization | C: input/history/provenance and operator-outcome requirements | D: approved query/storage/aggregation/UI contracts missing; no premature shared engine. |
| Active Discovery | C: preserved requirements only | E: explicitly postponed until Phase 7A completion; D: approved safe probing policy. |

Traceability and existing boundaries

Master Plan: 2524-2538 Active Discovery; 2542-2570 DHCP; 2605-2624 PE-8/9/10 ownership; 2633-2654 auxiliary preserved work; 2656-2702 compatibility UX; 2811-3069 surveillance six checkpoints; 3057-3069 expressly unresolved cadence/threshold/interface/schema/tool decisions; 3070 onward original 73-section surveillance requirements; 5865-5905 retention, identity continuity and dependency order.

PE-7 contract: 927-947 transitions; 949-1004 acceptance/evidence matrix; 1006-1020 sequential checkpoint authority and production boundaries. PE-2 specification: 129-131 human-owner deferral; 351-358 absent lifecycle; 507-513 deferred capabilities. Compatibility Resilience line289 defers severity grouping, quiet periods and phone wording.

Reuse inventory.build_topology() at inventory.py1485 and build_dependencies() at1512, with DATA_MODEL212-218. Existing edges are parent_id/child_id/relationship and from_id/to_id/type. Do not silently promote inferred network relationships into causal or functional authority. Existing test_pe7_evaluation/dashboard/assets/security/dispatch/ha fixtures already exercise qualified-source, UI, authentication and mutation behavior; another general harness is not justified.

### Remaining dependency graph (integration/acceptance order, not a prohibition on parallel preparation)

```text
Accepted passive identity + PE1..PE6
  -> accepted PE7 repository implementation
  -> PE7.3 corrected delivery tooling/readiness
  -> operator trust + guarded disabled HA/UI delivery evidence
  -> independent PE7.3 acceptance/closure
  -> separate PE7.4 authority + approved Assets/profiles + bounded P evidence
  -> separate PE7.5 authority + exact recurring/notification activation
  -> >=3 natural cycles + complete A evidence
  -> PE7.6 closure -> PE8 functional impact -> PE9 technical dependencies
  -> PE10 service assurance -> surveillance specialization.

Asset policy + classification -> retention/archive design -> later implementation.
Explicit identity-continuity decision -> future linkage/history resolution.
Completed Phase7A + separate authority -> Safe Active Discovery.
PE8 + PE9 -> PE10 integration freshness / Cast / surveillance assurance.
Surveillance1 -> layered health2 -> recording/protection3 -> separate Ring POC4
  -> evidence-based subscription decision5; remediation6 requires separate policy.
Compatibility UX -> shared notifications, not a second notification architecture.
DHCP monitoring -> existing health/incidents/Dashboard, not a separate engine.
Backup/DR -> explicit restore/migration proof; cold boot -> actual authorized fault proof.
Retained identity + relationships + history -> trends/prediction/analytics.
```

### Integration and authorization sequence

Finish the category-A PE-7.3 correction and publication; review actual state before any operator continuation; complete remaining delivery and independent acceptance. Prepare PE-7.4/5 evidence in parallel, but perform each native successor only under its authority. Close PE-7 before integrating PE-8/9/10. Future proposals must explicitly close source/privacy/schema/policy questions before implementation; eligible isolated engineering may proceed before production only when every conditional requirement is proven. Do not extend the PE-7.3 focused-validation exception to unrelated candidates.

### Effort assumptions and uncertainty

Estimates are preliminary engineer-days for one engineer familiar with this code, not calendar promises. Native waiting, operator availability and unresolved production failures are excluded. New runtime implementation estimates remain UNKNOWN until required contracts close.

PE-7.4 worksheet:0.5-2d; PE-7.5 evidence plan:0.5-1.5d plus >=3 chosen-cadence natural cycles; PE-7.6 evidence index:0.25-0.75d. PE-8 source/interface contract:2-5d; PE-9 graph/cause contract:2-5d; PE-10 integration/Cast contract:2-6d. Each surveillance checkpoint plan:0.5-3d, with substantial native uncertainty for recording/POC/subscription conclusions. DHCP contract/fixture plan:1-3d; compatibility/notification UX contract:1-3d; retention and identity decision packages:1-3d each; backup/DR/cold-boot plans:2-5d combined; analytics/visualization scope:0.5-2d. These ranges estimate preparation, not claim complete feature implementation. The PE-7.3 correction is qualified in this checkpoint; actual native delivery duration remains unknown.

### Permanent parallel strategy proposal

Keep one integration owner for main, manifests, lifecycle, Git and production handoff. Give other agents disjoint source ownership or read-only independent review. Require exact requirement/decision/evidence traceability before classifying a future candidate as executable. Use separate branches/worktrees and independently reviewable commits for each eligible future implementation, never speculative main integration. Keep production delivery, activation and formal acceptance sequential while contracts, fixtures and qualified isolated development run in parallel. Reuse frozen evidence for unchanged artifacts; invalidate only affected dependencies. Stop only the blocked atom and label its blocker as architecture, policy, validation authority, integration or native evidence. No new framework or governance policy is adopted by this proposal.

No additional future executable branch or commit was created: none established full eligibility. This is a bounded, evidence-based frontier result, not a withdrawal of the supplemental conditional authority.
