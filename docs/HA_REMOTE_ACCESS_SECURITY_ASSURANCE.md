# Home Assistant Remote Access, Companion App Availability & Security Assurance

Mandatory approved future capability. Ownership: **PE-10 Application, Integration &
Service Assurance**, leveraging PE-8 functional impact and PE-9 dependency intelligence.
PE10_STATUS=PLANNED/NOT_STARTED. This is documentation/governance preparation only.
The [Master Plan](HIOC_MASTER_PLAN.md) remains authoritative for sequencing and authorization.

## Approved current owning-phase sequencing successor

The owner approved [the coordinated roadmap successor](PE7_TARGETED_OBSERVATION_AND_ROADMAP_AMENDMENT.md).
This document's requirements, observations, limitations and all original scenarios
remain unchanged. Earlier next-PE-7.4/phase-order wording elsewhere is retained as
the historical publication boundary and is superseded only in current sequencing:
Phase7A is formally closed as the accepted passive foundation with explicit transfers
through verified governance publication. Phase7B.1 is next and has not started;
its targeted known-Asset source qualification precedes Phase7B.2's separate
PE-7.4/5/6 -> PE-8/9/10 gates; retention-policy design/approval follows PE-7.6 before
PE-8; Phase7B.3 preserves broader safe discovery after applicable retention decisions.
PE-8 still owns functional impact, PE-9 dependencies and PE-10 assurance; existing
backup/DR/hardware migration, cold-boot and notification checkpoints keep their
ownership and separate authorization. No capability/scenario is dropped, no
existing governance initiative is reopened and no phase is silently completed.
All nine Design Governance rules and exact owning-phase bindings/browser acceptance
remain. PHASE7A_STATUS=COMPLETE_PASSIVE_FOUNDATION_WITH_EXPLICIT_TRANSFERS; PHASE7B1_STATUS=NEXT_DEVELOPMENT_CHECKPOINT_NOT_STARTED;
PE73_STATUS=COMPLETE/PASS; PE7_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED;
PE74_STARTED=FALSE; PE10_STATUS=PLANNED/NOT_STARTED; AUTOMATIC_RETRY=DISABLED;
CODEX_PRODUCTION_ACCESS=FALSE; STOP_REQUIRED=TRUE. No engineering or production action here.

## Executive requirement (verbatim)

> This is imperative to be added to HIOC. When the app doesn't work, my parents at home are unable to use any of the hundreds of IOT devices around the house. This is a MAJOR problem

Widespread loss of household control is a major operational incident. This is a
mandatory functional capability, not an optional enhancement or a new backend
severity enum. Infrastructure reachability does not prove usability by people.

## December 10, 2026 incident evidence

Evidence class: **OPERATOR_SUPPLIED** for every observation below. Codex did not
access the hosts, collect the logs, verify the advisory or perform the update.

- Home Assistant Core 2026.11.1.
- Local Home Assistant access remained operational.
- Multiple Home Assistant Companion apps could not connect.
- Companion app error: ExternalAuthSsl.
- DNS resolution and TCP port 443 reachability passed.
- External TLS handshake and server connection failed.
- Nabu Casa subscription remained active.
- Remote access was enabled but reported "Not connected. Trying to reconnect."
- Certificate renewal was scheduled for January 26, 2027.
- Historical SniTun peer timeout and connection failures were recorded beginning December 2, 2026.
- SniTun endpoint: na-0.ui.nabu.casa:443.
- Historical connection refusal: Errno 111.
- Subsequent PI5 Terminal DNS and TCP connectivity checks passed.
- Disabling and re-enabling Nabu Casa Remote Access immediately resulted in a security notification identifying Home Assistant Core 2026.11.1 as insecure.
- Home Assistant displayed an official security alert concerning orjson vulnerabilities.
- Home Assistant Core 2026.12.2 was available.
- The owner initiated the Core update.
- Successful recovery has not yet been established.

The December 2 failures are not attributed to the later security restriction.
No evidence establishes PE-7.3 TLS provisioning as the incident cause. DNS/TCP
success does not establish TLS, authentication or application success. The alert
and owner-initiated update are observations, not proof that the security issue
caused all earlier failures, that updating completed, or that accessibility recovered.
The timeline and recovery remain bounded by these supplied facts; additional causes
and current end-to-end accessibility are UNKNOWN.

## Subsequent Companion app accessibility restoration

Reported to this chat on December 11, 2026; actual observation time was not
separately supplied. Evidence class: **OPERATOR_SUPPLIED**. Statement, verbatim:

> app is accessible again, confirmed by me and both my parents

This confirms restoration of Home Assistant Companion app accessibility for all
three affected users: the owner and both parents. The original 18 observations
and their pre-recovery uncertainty above remain unchanged historical evidence.
This later statement supersedes only the earlier unverified Companion-accessibility
conclusion; it does not establish historical causality, which remediation caused
recovery, the installed Core version, security compliance, HIOC runtime compatibility,
or universal/enduring availability of every household function. No cause is assigned
to December 2 failures or PE-7.3 provisioning. Codex made no production observation.

The completed Accessibility and Security Assurance governance publication at
7477ce7541ad1d35ff27af78372af6bea8bedcdb is not reopened. This append-only follow-up
is traced by [the recovery record](../governance/design/ha-accessibility-recovery-2026-12-11.json).
Before any separately authorized PE-7.4 execution, a bounded read-only post-update
compatibility snapshot must observe the actual installed HA Core version, existing
HIOC integration, Dashboard v2, editor resource, inactive trust and relevant runtime
capabilities. It reuses PE-7.3 evidence; it does not repeat installation qualification,
activate anything or authorize PE-7.4. No full application testing is requested.

### Accepted read-only post-update compatibility follow-up

The subsequent **OPERATOR_SUPPLIED** receipt reports
PASS_READ_ONLY_POST_UPDATE_COMPATIBILITY_CHECKS, exit 0: HA Core 2026.12.2,
HIOC integration 0.1.0, original complete environment fingerprint and immutable
package PASS without installation/reseal; current Core configuration filesystem
device/inode binding PASS; retained DELIVERED_DISABLED/pending-none transaction;
all four accepted files unchanged; local certificate/key/validity/SPKI/HMAC32/TLS
context and accepted trust packet/disabled independent ACL PASS. The accepted live
PI3 pairing evidence is reused, not retested. HIOC services remain absent/disabled.
Storage resource mode, Dashboard hioc-dashboard-v2 and all six view order/paths/
accepted content remain unchanged. Required HA API symbols were observed in source,
not activated. Inspected-source/legacy-import resource read safeguard, exact saved
editor module registration and HTTP 200 served accepted bytes/identity encoding PASS.
Local recheck passed with no retry or state write. Full functional acceptance was
not performed; installation qualification was not repeated. The complete supplied
receipt is retained in the linked recovery record. These are operator observations,
not Codex production verification or proof of universal/enduring functionality.

This completes the bounded compatibility prerequisite. It is distinct from the
three-user confirmed Companion accessibility restoration and does not establish
historical incident/remediation causality or security-advisory compliance. Earlier
pending-compatibility wording above is historical preparation, superseded by this
receipt only within its stated scope. No PE-7.3 reopening or PE-7.4 execution is
authorized. PE73_STATUS=COMPLETE/PASS; PE7_STATUS=IN_PROGRESS;
PE74_STATUS=NOT_AUTHORIZED; PE74_STARTED=FALSE; PE10_STATUS=PLANNED/NOT_STARTED;
AUTOMATIC_RETRY=DISABLED; CODEX_PRODUCTION_ACCESS=FALSE.

## Mandatory capability and acceptance obligations

1. **Remote access assurance.** Distinguish HA Cloud connection health, Nabu Casa
   subscription/service availability, configured remote access and actual connection.
   Observe supported SniTun tunnel failures/recovery and external endpoint access.
   Separate DNS, TCP, TLS, certificates (validity, expiration, renewal, handshake),
   authentication and application-layer results; distinguish local/remote access
   and supported Companion app connectivity/authentication paths. Detect enabled
   but functionally unavailable remote access without equating local health with
   remote usability. Exact supported interfaces and observation coverage need future qualification.
2. **Security intelligence.** Monitor official HA security advisories; retain source,
   publication/revision time and evidence of affected/corrected versions. Correlate
   the actually observed installed version and restriction evidence. Distinguish
   routine and security-critical updates, identify required updates, and notify
   before disruption whenever supported evidence permits. Verify compliance after
   remediation. Do not automatically install updates, bypass restrictions or weaken
   certificate validation. No advisory-to-outage causality or predictive guarantee
   is inferred from temporal proximity or the example versions in this incident.
3. **Functional impact.** Use PE-8 household-control/function relationships and PE-9
   shared upstream/downstream dependencies for devices, entities, automations and
   user-facing functions. Distinguish locally operational equipment from remote
   control loss; identify affected users/access paths only when supported and
   privacy-appropriate. Represent complete, partial and unverified impact. A shared
   upstream accessibility incident must not create hundreds of redundant device
   incidents or assert that every downstream device physically failed. Independently
   established downstream failures must retain their evidence and identity.
4. **Independent notification and escalation.** Critical notification delivery must
   not depend exclusively on HA, Nabu Casa or the Companion app. A functioning
   independent channel capable of alerting the owner when accessibility or normal
   delivery fails is mandatory. Its technology remains a future owner decision.
   Future acceptance must verify actual delivery during relevant primary-path
   failure, shared-event deduplication, escalation, recovery notifications and
   independent-channel health. Reuse existing notification governance; do not add a
   parallel incident engine or claim that a channel has already been selected/tested.
5. **Corrective intelligence and recovery.** Identify the evidence-supported problem,
   affected functionality, established cause, specific corrective action/component,
   actual management destination (direct access when supported), progress and verified
   restoration. If cause is unknown, show the available reason and next supported
   diagnostic action. Evaluate safe, supported bounded recovery under existing
   remediation governance, with policy/permission, pre-action evidence, uncertainty
   stops, history and post-action functional checks. This does not authorize a reload,
   restart, remote-access toggle, update, mutation retry or autonomous remediation.
   A Core restart, update completion or reconnected tunnel is not sufficient recovery:
   require appropriate end-to-end evidence for the affected remote/Companion/control
   path, preserving local/remote and partial/unverified distinctions.
6. **Privacy and evidence.** Qualify each source, version, freshness, permission and
   failure mode in the owning phase. Keep credentials, tokens, private keys and
   unnecessary user/device details out of public records/notifications. Retain source
   attribution and evidence limitations. A missing observation is not healthy, zero,
   absent dependency or confirmed recovery. No unsupported probe/API or exact enum,
   severity mapping, route, metric, interval or threshold is selected here.

## Supplemental Design Governance coverage

This is an explicitly traceable supplement to the [published design integration](DESIGN_GOVERNANCE.md)
and its unchanged seven-file handoff. It expands obligations within the existing
PE-10 application-assurance capability group, not a replacement matrix or a 25th
original group. All 24 original groups, 62 representative scenarios and outstanding
requirements remain preserved. The identifiers below are **governance traceability
IDs only**, not producer codes, status enums or newly approved UX labels.

| Supplemental ID | Mandatory future presentation coverage |
| --- | --- |
| HA-ACCESS-01 | Local HA operational / remote access unavailable |
| HA-ACCESS-02 | Remote access enabled / tunnel disconnected |
| HA-ACCESS-03 | DNS failure |
| HA-ACCESS-04 | TCP connection failure |
| HA-ACCESS-05 | TLS handshake failure |
| HA-ACCESS-06 | Certificate expiration or renewal failure |
| HA-ACCESS-07 | Authentication failure |
| HA-ACCESS-08 | Cloud service disruption |
| HA-ACCESS-09 | Security advisory affecting the installed version |
| HA-ACCESS-10 | Security-related remote access restriction |
| HA-ACCESS-11 | Critical security update required |
| HA-ACCESS-12 | Recovery pending verification |
| HA-ACCESS-13 | Confirmed recovery |
| HA-ACCESS-14 | Independent notification-channel failure |
| HA-ACCESS-15 | Partial or unknown accessibility coverage |

Apply all [nine permanent rules](design-governance/DESIGN_GOVERNANCE.md#permanent-rules)
and non-regression requirements. Rules 1-4 require useful, supported information,
available reasons and diagnosis rather than unexplained Unknown or engineering
commentary. Rules 5-6 require shared contextual experiences and exact supported
actions/destinations. Rule 7 requires explicit coverage for every row above; rules
8-9 preserve the approved references and fully realized product without invented
bindings or restrictions based on today's implementation limits.

| Existing final-product destination | Required disposition within the shared experience |
| --- | --- |
| Overview | Household-control impact, local/remote distinction, coverage and prioritized supported action. |
| Incidents | Shared upstream incident, evidence-supported cause, independent failures, deduplication, escalation and recovery history. |
| Services & Functions | HA remote/Companion/control functions, access paths and actual functional usability. |
| Topology | PE-9 dependency paths and PE-8 affected functions; no parallel graph or frontend health engine. |
| Analytics | Evidence-backed accessibility/security/notification history and coverage; no invented metrics or missing-to-zero conversions. |
| System Management | Supported security advisory/update, remote-access, certificate and channel management destinations and recovery progress. |

Reuse existing incident, service, dependency, corrective-action and recovery components.
This does not redesign Dashboard v2, map new routes onto its six views, remove
Inventory or modify the approved seven-destination information architecture.
Before implementation, each supplemental row requires exact producer/enum, trigger,
severity, data/unit/freshness/coverage, dynamic text, destination, authorization,
action/result, recovery/history and combination bindings. Confirm applicable loading,
empty, error, disabled, success, conflict and uncertain outcomes with actual browser
acceptance. No scenario is accepted merely by adding it to this supplement.

## Traceability, remaining decisions and unchanged gates

The [supplemental governance record](../governance/design/ha-accessibility-security-assurance.json)
binds this document, updated authoritative references and the necessary Master Plan
identity refresh. The original handoff record remains a historical baseline; its
earlier document hashes are not rewritten to imply new historical content.

Future acceptance still requires supported installed-version sources/APIs, evidence
of affected/corrected security versions and restrictions, privacy-appropriate impact
and dependency coverage, approved independent-channel technology and failure-domain
independence, verified notification delivery/dedup/escalation/channel failure and
recovery, supported destinations, bounded remediation permissions and end-to-end
accessibility restoration. These are future owning-phase obligations, not new
PE-7.4 blockers or claims of implementation, successful update or incident recovery.

Sequence remains PE-7.4 -> PE-7.5 -> PE-7.6 -> PE-8 -> PE-9 -> PE-10, with all
other accepted future/deferred commitments retained. No new checkpoint is created.
PE73_STATUS=COMPLETE/PASS; PE7_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED;
PE74_STARTED=FALSE; PE10_STATUS=PLANNED/NOT_STARTED; AUTOMATIC_RETRY=DISABLED;
CODEX_PRODUCTION_ACCESS=FALSE; STOP_REQUIRED=TRUE. No application tests, production
actions, staging, commit or push are part of this documentation preparation.
