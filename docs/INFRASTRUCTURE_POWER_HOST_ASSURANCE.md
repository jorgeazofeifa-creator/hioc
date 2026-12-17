# Infrastructure Power Health, Boot Reliability & Independent Host Assurance

Status: mandatory future capability; DOCUMENTATION_PREPARED_FOR_REVIEW.
The [Master Plan](HIOC_MASTER_PLAN.md) governs ownership, sequence and authorization.
This supplement does not implement monitoring, qualify sources or authorize execution.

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

> I agree we need to include this in HIOC

## December 11, 2026 incident evidence

Every observation is **OPERATOR_SUPPLIED**; Codex did not access either host.
The original observation wording follows, without reinterpreting timestamps:

- PI5 Home Assistant became completely unreachable after previously operating successfully.
- PI3 remained accessible.
- PI5 address 192.168.100.251 returned 100% packet loss.
- PI3 neighbor resolution for PI5 returned FAILED.
- Home Assistant port 8123 and Supervisor Observer port 4357 were unreachable.
- PI5 power LED remained steady red.
- Ethernet port LEDs were not illuminated.
- Initial hard power cycling did not restore connectivity.
- Subsequent power cycling restored Home Assistant accessibility.
- Successful host boot timestamp: December 11, 2026, 15:17:22 Costa Rica time.
- Home Assistant OS 18.5, kernel 6.18.59-haos-raspi.
- Both OS boot slots reported good.
- External data disk: TOSHIBA-MK5059GSXP.
- Disk lifetime measurement was unavailable.
- Historical kernel logs showed undervoltage warnings in boot sessions -1 and -2.
- Boot session -2 also reported voltage normalization.
- No matching undervoltage warning was returned for the current boot.
- Historical boot timestamps included an apparent clock inconsistency.
- The existing power supply had not yet been replaced.
- The owner has purchased a replacement power supply and intends to install it soon.

The successful boot timestamp is retained in its supplied Costa Rica timezone;
historical clock inconsistency prevents assuming a reliable cross-boot chronology.
Recurring undervoltage is established in historical sessions -1 and -2. Power
delivery is a leading suspected contributor, but the cause of the outage and
failed startup attempts remains **UNVERIFIED**. No current-boot matching warning
is evidence limited to that returned result, not proof of adequate supply voltage.
Good boot-slot status does not prove successful startup or physical storage health.
The unavailability of a disk lifetime measurement is not a healthy measurement.

Subsequent power cycling reportedly restored Home Assistant accessibility. This
does not establish complete functional recovery of all services, automations or
dependent equipment, nor independently verify Companion accessibility for each
user following this separate host outage. The previously confirmed three-user
Companion recovery and accepted bounded post-update compatibility receipt remain
unchanged earlier observations, not guarantees of continuous availability. Preserve
[their separate recovery record](../governance/design/ha-accessibility-recovery-2026-12-11.json).
Do not attribute this failure to HIOC, the HA update, external disk or existing
power supply without sufficient evidence. Purchasing a replacement supply is not
evidence that it was installed or that it resolved the failure.

## Mandatory future capability requirements

### 1. Infrastructure power health

HIOC must monitor supported power-health indicators for both PI3 and PI5, including:

- Current and historical undervoltage.
- Voltage normalization.
- Throttling and supported power-related performance restrictions.
- Power supply degradation indicators.
- USB power and peripheral power-related failures.
- Correlation with UPS state and upstream power availability.
- Repeated power-health warnings and degradation trends.

Distinguish UPS availability from actual host-level power delivery.

A healthy UPS must not automatically imply adequate Raspberry Pi supply voltage.

Detect and communicate degradation before complete infrastructure failure whenever supported by evidence.

### 2. Independent host availability

HIOC must establish infrastructure availability independently of the monitored host wherever technically supported.

Include:

- PI3 monitoring PI5.
- Independent detection of PI3 failure.
- Network reachability and identity evidence.
- Host availability versus individual service availability.
- Host operating system, Supervisor, Home Assistant Core and application availability distinctions.
- Loss of monitoring capability.
- Missing, stale or unavailable host telemetry.
- Shared infrastructure failure correlation.

A failed host must not be required to report its own failure.

Do not infer physical power loss solely from network unreachability.

### 3. Boot reliability and recovery

Integrate with the existing PI3 + PI5 Abrupt Power-Loss / Cold-Boot Recovery Validation checkpoint.

Include:

- Boot identity and startup history.
- Unexpected restart detection.
- Abrupt shutdown evidence.
- Repeated or unsuccessful startup attempts where observable.
- Boot duration and service restoration progression.
- Boot partition and storage availability.
- Filesystem integrity and recovery.
- Historical kernel and system warnings.
- Clock synchronization and timestamp reliability.
- Detection of incomplete recovery.
- Verification of actual functional restoration.

Preserve the limitation that a failed boot may produce no accessible journal evidence.

### 4. Storage and peripheral health

Include supported monitoring and correlation of:

- Storage device availability.
- Physical storage health and SMART indicators where supported.
- Storage I/O failures.
- Filesystem errors.
- USB disconnects and resets.
- Storage startup and mounting failures.
- Peripheral dependencies and their functional impact.

Available disk capacity must not be interpreted as proof of physical storage health.

Unavailable health measurements must not be presented as healthy measurements.

### 5. Functional impact and incident intelligence

Reuse existing PE-7, PE-8, PE-9 and PE-10 responsibilities.

Correlate host-level incidents with affected services and functionality, including:

- Home Assistant accessibility.
- Household IoT control.
- Automations.
- Frigate and surveillance.
- MQTT and dependent integrations.
- Media services.
- HIOC monitoring and frontend accessibility.

Represent shared upstream failures without generating redundant incidents for every downstream device.

Distinguish established causes, suspected contributors, observed symptoms and unknown causes.

### 6. Corrective action and independent notification

HIOC must communicate:

- The affected infrastructure component.
- Established problem and available diagnostic evidence.
- Affected functionality.
- Confirmed cause or clearly identified suspected contributors.
- Specific corrective action and its location.
- Recovery progress and verified restoration.

Reuse the already approved independent critical notification requirement.

Critical infrastructure alerts must not depend exclusively on the failed host or Home Assistant accessibility.

Do not automatically power-cycle equipment, change power settings, perform storage repairs or execute recovery actions without the applicable authorization.

### 7. Backup and disaster recovery

Integrate this incident with the existing Infrastructure Backup, Disaster Recovery and Hardware Migration requirements.

Preserve explicit obligations for both PI3 and PI5:

- Off-device backups.
- Configuration and historical data preservation.
- Secure backup of required private trust material and deployment records.
- Backup coverage verification.
- Restore and hardware replacement validation.
- Reconciliation of restored installations with accepted repository baselines.
- Recovery without unnecessary redevelopment or requalification.

Do not assume existing Home Assistant Cloud backups cover all HIOC-specific private material.

### 8. Design Governance

Apply all nine permanent Design Governance rules and approved non-regression requirements.

Integrate the capability into the existing Overview, Incidents, Inventory, Services & Functions, Topology, Analytics and System Management experiences.

Preserve explicit future presentation and acceptance coverage for:

- Undervoltage detected while host remains operational.
- Repeated undervoltage.
- Voltage normalized with retained warning history.
- UPS operational but host power delivery degraded.
- Host unreachable while independent observer remains operational.
- Host operational but individual service unavailable.
- Unexpected restart.
- Failed or incomplete startup.
- Storage health degraded.
- Storage health measurement unavailable.
- USB or peripheral failure.
- Historical boot evidence unavailable.
- Unreliable timestamps.
- Host restored but dependent functionality not restored.
- Confirmed infrastructure and functional recovery.
- Independent monitoring or notification path unavailable.
- Backup coverage or recovery readiness not established.

Use supplemental traceability records. Preserve the original immutable design artifacts and previously published accessibility/security assurance scenarios.

Do not invent runtime enums, metrics, thresholds, source bindings or unsupported diagnostic capabilities.

## Ownership and existing checkpoint integration

| Requirement | Existing authority and responsibility | Retained acceptance obligation |
| --- | --- | --- |
| Expected infrastructure availability | [PE-7 contract](PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION_CONTRACT.md#12-closed-acceptance-readiness-matrix); existing approved Asset/source/profile gates | Strong identity, source scope/authority/freshness and truthful missing/stale/unknown distinctions. No power-loss conclusion from network absence or new physical-negative authority. |
| Functional impact | [PE-8 in the authoritative roadmap](HIOC_MASTER_PLAN.md#future-enhancements) | Household control, automations, surveillance/Frigate, media and other affected functions; actual functional recovery, partial coverage and independent downstream failures. |
| Power/infrastructure dependencies | [PE-9 in the authoritative roadmap](HIOC_MASTER_PLAN.md#future-enhancements) | Host supply versus UPS/upstream power, network, storage, USB, MQTT and service dependencies; shared cause and propagation using the existing graph. |
| Host/application/service assurance | [PE-10](HIOC_MASTER_PLAN.md#pe-10---application-integration--service-assurance) | Distinguish host OS, Supervisor, Core, application and monitoring availability; supported power/storage/peripheral/boot sources; independent host observations and verified usability. |
| Existing power and UPS monitoring | [Preserved roadmap and notification semantics](HIOC_MASTER_PLAN.md#future-enhancements) | Reuse current power/UPS responsibilities; separately qualify host supply indicators and their limits. Healthy UPS does not imply healthy host voltage. |
| Backup, disaster recovery and hardware migration | Existing **Infrastructure Backup, Disaster Recovery, and Hardware Migration** checkpoint in [Future Enhancements](HIOC_MASTER_PLAN.md#future-enhancements) | Both PI3 and PI5 off-device coverage, private trust/deployment evidence, configuration/data/permissions, restore/hardware replacement and accepted-baseline reconciliation; never assume HA Cloud covers HIOC private material. |
| Abrupt power loss and cold boot | Existing **PI3 + PI5 Abrupt Power-Loss / Cold-Boot Recovery Validation** checkpoint in [Future Enhancements](HIOC_MASTER_PLAN.md#future-enhancements) | Supported boot identity/history, clock reliability, filesystem/storage integrity, startup progression, incomplete recovery and actual function restoration. Failed boots may leave no accessible journal. Actual disruptive validation requires separate authorization. |
| Independent critical notification | [Accepted HA accessibility/security supplement](HA_REMOTE_ACCESS_SECURITY_ASSURANCE.md#mandatory-capability-and-acceptance-obligations) | Reuse approved independent-channel requirement and future technology decision; actual delivery, channel failure, escalation/deduplication and recovery must be qualified independently of the failed host/HA. |

These are obligations within existing ownership, not a new phase, competing engine,
replacement incident model or parallel frontend initiative. Independent detection
of PI3 failure still needs an evidence-supported observer/failure-domain design in
the owning phase; PI3 observing PI5 alone does not prove that capability. No new
observer, schedule, probe, source/metric/enum, threshold or unsupported API is selected.

## Supplemental presentation traceability and acceptance

The [supplemental record](../governance/design/infrastructure-power-host-assurance.json)
assigns INFRA-POWER-01 through INFRA-POWER-17 to the 17 scenarios above, in order.
These are governance identifiers only, not runtime enums, severities or UX labels.
All [nine permanent rules](design-governance/DESIGN_GOVERNANCE.md#permanent-rules)
and [non-regression requirements](DESIGN_GOVERNANCE.md) apply. Preserve the original
24 capability groups, 62 representative scenarios, 15 HA accessibility/security
supplemental scenarios, seven immutable handoff files and six original manifest
hashes. The approved V4 Blueprint and V2 Laboratory remain byte-for-byte unchanged.

| Existing shared experience | Mandatory future presentation disposition |
| --- | --- |
| Overview | Prioritized power/host degradation, affected household functions, what remains working, evidence coverage and supported corrective action. |
| Incidents | Symptoms, established cause versus suspected contributor, shared upstream incident, independent downstream failures, warning/recovery history and deduplicated notifications. |
| Inventory | Strong host/Asset identity, actual power/boot/storage/peripheral observations and separately expressed source freshness/coverage. |
| Services & Functions | OS/Supervisor/Core/application/function distinctions and actual affected or restored control, automation, surveillance, MQTT and media functions. |
| Topology | Existing PE-9 power/UPS/network/storage/peripheral dependencies with PE-8 functional impact; no new frontend inference engine. |
| Analytics | Supported warning recurrence, normalization history, boot/service progression and degradation trends; preserve timestamp uncertainty and unavailable health metrics. |
| System Management | Exact affected component, supported corrective/recovery destination, independent channel and backup/restore readiness, progress and verified outcomes. |

These dispositions consume authoritative owning-phase conclusions and shared
contextual interactions. They do not add navigation routes, silently remap seven
final-product destinations onto Dashboard v2's six existing views, remove existing
functionality or accept any scenario merely by listing it. Preserve all six views.
Before implementation/acceptance, each row needs exact source/producer and enum,
trigger, severity, fields/units, freshness/coverage, dynamic wording, destination,
permission, action/result, recovery/history and combination bindings. Validate
loading, empty, error, disabled, conflict, uncertainty, success and recovery through
actual browser acceptance where applicable. Do not invent metrics or thresholds,
show missing health as healthy/zero, or claim unsupported predictive capability.

Remaining owning-phase acceptance includes safely qualified PI3/PI5 power/boot/
storage/peripheral sources, independent observers and monitoring-loss semantics,
clock/retention limits, upstream/functional correlation, actual independent critical
notification delivery and failure coverage, secure off-device backup completeness,
restore/hardware migration/cold-boot validation and actual functional restoration.
None is implemented or validated by this governance preparation. No automatic
power cycle, power-setting change, storage repair or recovery is authorized.

## Sequence and review boundary

PE-7.4 remains next: bounded migration/operator edits/evaluation on approved Assets
and numeric profiles, complete applicable P matrix, exact allowed writes, actual
UI and independent acceptance; no recurring activation. Existing PE-7.5 -> PE-7.6
-> PE-8 -> PE-9 -> PE-10 sequencing and all separately governed future/deferred
checkpoints remain unchanged. No incident-driven reordering or PE-7.3 reopening.
This does not reopen the completed accessibility/security governance initiative.

PE73_STATUS=COMPLETE/PASS; PE7_STATUS=IN_PROGRESS; PE74_STATUS=NOT_AUTHORIZED;
PE74_STARTED=FALSE; PE10_STATUS=PLANNED/NOT_STARTED; AUTOMATIC_RETRY=DISABLED;
CODEX_PRODUCTION_ACCESS=FALSE; STOP_REQUIRED=TRUE. Documentation/governance only;
no application tests, production access, implementation, staging, commit or push.
STOP for review; publication requires separate authorization.

## December 17 incident-derived mandatory assurance additions

See [December 17 recovery evidence](PI3_INFRASTRUCTURE_RECOVERY_2026-12-17.md). Preserve all earlier requirements and scenarios. Within existing ownership, require independent PI3/PI5 filesystem capacity, growth trends, exhaustion forecasting, storage integrity and actual memory/swap pressure; functional DNS resolution across resolver dependencies; DHCP transaction success, pool capacity, lease/configuration persistence and storage dependency; coordinated recovery ownership, bounded attempts, cooldown and maintenance inhibition; independent actionable notification and delivery evidence; backup freshness, integrity, off-device isolation, scheduler failure visibility and tested restoration/hardware migration. PE-8 owns impact, PE-9 dependency propagation, PE-10 service assurance; existing backup/DR, notification and operational-hardening checkpoints retain ownership. Include corresponding dashboard scenarios and functional acceptance in existing design governance. No new phase, threshold contract, runtime implementation or authorization is introduced.

