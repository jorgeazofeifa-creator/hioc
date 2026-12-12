# HIOC Design Governance Integration

Status: documentation/governance closeout candidate, PREPARED_FOR_REVIEW.
No implementation, scenario acceptance, publication or production action is authorized.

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

## Authority and approved references

The [Master Plan](HIOC_MASTER_PLAN.md) remains authoritative for project sequence,
current status and authorization. This document integrates the owner-approved
[design governance specification](design-governance/DESIGN_GOVERNANCE.md), including
all nine permanent rules, the verbatim user instruction, non-regression rule,
presentation contract, formatting baseline and phase-acceptance requirements.
The specification is normative for final-product presentation; it does not replace
producer semantics, accepted implementation/security contracts or roadmap gates.

The supplied package is retained unchanged under [design-governance](design-governance/CODEX_HANDOFF.md):

- [Product Experience Blueprint V4](design-governance/hioc-product-blueprint-v4.html): approved final-product information architecture and interactions.
- [Scenario Laboratory V2](design-governance/hioc-scenario-laboratory-v2.html): approved representative scenario presentation and contextual corrective experiences.
- [Scenario register V2](design-governance/hioc-scenario-register-v2.json): 62 representative scenarios in 15 families; DRAFT_DEMO_NOT_EXHAUSTIVE.
- [Coverage and capability traceability matrix](design-governance/CAPABILITY_TRACEABILITY.csv): all 24 existing/future/deferred capability groups and their outstanding acceptance obligations.
- [Original source manifest](design-governance/SHA256_MANIFEST.json): six exact supplied SHA256 identities.

All seven supplied files, especially both HTML references and the register, are
byte-preserved: no normalization, reformatting, regeneration or script modification.
V1 is rejected as a UX reference. Extending functionality/scenarios may not remove,
simplify or weaken an approved experience without explicit owner authorization.
The HTMLs are offline simulated design references, not live data, installed product
code, authenticated operator actions or evidence of functioning backend features.
Their scripts were read as specifications and were not executed for this task.
The scoped [Git attributes](design-governance/.gitattributes) prevent automatic line-
ending conversion on add/checkout; the original CSV and HTML bytes stay unchanged.

## Final-product design and current delivery have different scopes

The approved experience covers the fully realized product, including all current
and approved future functionality. Present implementation limits must not reduce
that design. Delivery remains incremental within existing owning phases; this
creates no frontend project, new engineering checkpoint or reordered roadmap.
Every operator-relevant capability needs an explicit frontend disposition, including
justified internal-only/deferred dispositions. A representative scenario list or
prototype's present detail is never a waiver of outstanding requirements.

Final navigation has seven destinations: Overview, Incidents, Inventory, Services &
Functions, Topology, Analytics and System Management. Overview puts attention/actions
before Internet & connectivity, Local network, Power & UPS, Core infrastructure,
Home automation, Surveillance, and Media & entertainment. Contextual Asset, incident,
service/function, dependency, surveillance, metric/history and management details
reuse the existing destination/components rather than fragment troubleshooting.
This is final-product presentation intent, not approval to replace the installed
HIOC Dashboard v2, its six existing views, routes, layout, trust or resource delivery.
HIOC functionality remains within that exclusive HIOC Dashboard architecture.

The protected [Design System](DESIGN_SYSTEM.md), [Dashboard v2 Plan](DASHBOARD_V2_PLAN.md)
and [Dashboard Architecture](DASHBOARD_ARCHITECTURE.md) remain byte-identical records
of their accepted deployed/earlier scope. Their existing layout and styling rules
are not silently edited. This successor establishes the approved final-product
design reference; it does not silently map seven conceptual destinations onto six
current routes or change accepted backend enums. Any exact implementation conflict
requiring a new decision is reported and approved in the owning phase before change.
Existing architecture's authoritative operational-truth and privacy boundaries remain.

## Presentation contract applied in the owning phase

Keep health, severity, lifecycle, monitoring policy, observation freshness, coverage,
compatibility and operation outcome independent. No frontend health/correlation
engine, stale-count health inference, healthy-daemon proof of functional availability,
major-to-critical remapping or conversion of missing measurements to zero. Unknown,
missing, expired, not monitored and not applicable remain distinct.

Communicate the evidence-supported problem, affected functionality, established
cause, what remains working, exact corrective action/component/destination and
recovery evidence. Use supported diagnosis instead of offloading unnecessary work
to the operator. If the cause is unproven, show what is established plus the specific
next supported diagnostic action. Recommendations and direct actions need supported
permissions and real destinations; no invented management routes or dead links.
A demo's sample cause, count, label, source code or corrective text is not live truth.

Use the exact approved presentation/formatting baseline, subject to producer
traceability: units/precision, duration/timezone/missing-value wording and dynamic
templates are reconciled with their owning contracts. Preserve the existing90%
disk forecast threshold; do not invent conversions, thresholds or aggregations.
No new formatter, threshold, status enum or runtime policy is implemented here.

Before implementing each applicable scenario, bind and verify its exact producer
and enum, trigger, severity, data fields/units, dynamic wording, destination,
permissions, action/result behavior, recovery, history and combinations. Verify
loading, empty, error, disabled, success, conflict, uncertain and recovery states
with actual browser acceptance when applicable. No automatic mutation retry;
reconcile uncertain outcomes and require explicit reapply after revision conflict.
Obtain explicit approval for any new UX decision or contract conflict. Focused
browser/regression checks follow authorized changed scope, not blanket retesting.

## Coverage stays in the existing development phases

### Mandatory HA accessibility and security assurance supplement

[HA Remote Access, Companion App Availability & Security Assurance](HA_REMOTE_ACCESS_SECURITY_ASSURANCE.md)
adds mandatory PE-10 coverage within the existing application-assurance capability
group, leveraging PE-8 impact and PE-9 dependencies. It preserves the owner's
instruction and OPERATOR_SUPPLIED incident, and traces 15 supplemental scenarios
HA-ACCESS-01 through HA-ACCESS-15. These are governance IDs, not backend enums or
new UX decisions. All nine permanent rules, non-regression, shared destinations,
corrective/recovery experiences and phase-specific exact bindings/browser acceptance
apply. Independent notification delivery, security intelligence and end-to-end
functional restoration remain future acceptance obligations. No incident recovery
or new capability implementation is claimed. The seven supplied files, six supplied
manifest entries, original 24 groups and 62 scenarios remain unchanged. See the
[supplemental record](../governance/design/ha-accessibility-security-assurance.json).
This addition neither reopens PE-7.3 nor changes PE-7.4's separate authorization gate.


### Mandatory infrastructure power, host and boot assurance supplement

[Infrastructure Power Health, Boot Reliability & Independent Host Assurance](INFRASTRUCTURE_POWER_HOST_ASSURANCE.md)
preserves the owner's verbatim instruction and 20 OPERATOR_SUPPLIED December 11
observations. It adds 17 mandatory governance scenarios INFRA-POWER-01..17 within
existing PE-7 expected availability, PE-8 impact, PE-9 dependencies, PE-10 assurance,
power/UPS, backup/DR/hardware migration and cold-boot responsibilities. No new phase,
engine or frontend is created. Recurring historical undervoltage is established;
the host-outage/startup cause remains unverified, with power delivery a suspected
contributor. Supported independent host monitoring, missing telemetry, power versus
UPS, boot/clock/storage/peripheral safety, functional restoration, independent
notification and secure backup/restore remain owning-phase acceptance obligations.
All nine rules and shared Overview/Incidents/Inventory/Services & Functions/Topology/
Analytics/System Management experiences apply, with exact producer/permission/
action/history bindings and browser acceptance still pending. Preserve every original
capability/scenario, the 15 accessibility/security scenarios and immutable package.
[Supplemental traceability](../governance/design/infrastructure-power-host-assurance.json).
PE-7.3 stays closed; PE-7.4 remains next and NOT_AUTHORIZED / NOT_STARTED.

The unchanged CSV is the canonical full capability-group obligation list; its
acceptance cells all remain pending phase-specific exact scenario/binding review.
Every cited source document exists. All62 scenario source paths exist, but source
existence does not validate the example codes/enums, procedure, completeness or
current production implementation. Detailed producer bindings remain an owning-phase
acceptance obligation, not a new gate to reopen accepted historical checkpoints.

| Capability group | Existing ownership and retained disposition |
| --- | --- |
| Foundation/MQTT/dashboard/incidents/correlation/history; PE-1 through PE-6 | Existing accepted source/phase contracts remain immutable. Preserve hostname, identity, manufacturer, HA/service associations and classification/privacy experiences; apply relevant presentation acceptance during authorized changes. |
| PE-7 expected availability and Asset editing | [Accepted PE-7 contract](PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION_CONTRACT.md), including actual applicable P matrix. PE-7.3 COMPLETE/PASS stays closed. PE-7.4 bounded migration/operator edits/evaluation remains next, NOT_STARTED / NOT_AUTHORIZED. Both independent policy controls and infrastructure type, strong identity, explicit creation, contextual authentication/ACL, revision/replay, truthfulness and disabled-by-default gates remain intact. |
| PE-8 automation impact | Existing future automation/script/scene/trigger/entity/Asset impact and recovery requirements; no early implementation. |
| PE-9 dependency intelligence | Existing future shared-cause/downstream/independent-failure and relationship requirements; presentation consumes owned conclusions. |
| PE-10 application assurance and surveillance | Existing functional checks, media discovery, Tuya freshness and complete surveillance/recording/storage/protection/Ring/optional-remediation commitments. The 62-scenario demo is not a substitute for those complete requirements. |
| DHCP service health and capacity | Existing future DHCP scope, allocation sequence, selective failure/churn/decline/timeout/capacity/recovery requirements; no scheduling promotion. |
| Compatibility; Asset evolution/retention; backup/DR/migration; cold boot; notifications; analytics/predictions | Preserve all existing future requirements and their owning Master Plan sections, including cause/impact/diagnosis, metadata/lifecycle, secure recovery, shared notifications, history/forecasts and missing evidence. No implemented/validated claim is added. |
| Historical identity/canonical local address; history validator; YAML modernization; passive enrichment continuation | Existing deferred status and full outstanding scope remain. No early continuity promotion, lifecycle inference, merge or modernization. |
| Safe active discovery | Phase7B remains postponed. Preserve approved manual/low-frequency/safe scope; no aggressive or continuous probing or early activation. |

PE-7.5, PE-7.6 and PE-8 retain their existing order after PE-7.4 and its gates.
The matrix's internal-only dispositions are explicit presentation choices, not
permission to drop functionality. Final design does not authorize backend capability
or infer a phase's acceptance from a prototype.

## Closeout review boundary

The handoff baseline6dfc6f6284618cb1c8313877d645ef7afff8235c matches the actual clean
main/origin-main baseline. No later accepted changes were replaced. Package hashes,
scenario/register consistency, sources, references, roadmap and protected identities
are checked without application tests, browser execution or production access.
No blocking conflict was identified for this documentation-only integration;
phase-specific exact bindings and exhaustive coverage remain explicitly outstanding.
Per the supplied handoff, STOP_FOR_REVIEW before any commit/push or production action.
PE73_STATUS=COMPLETE/PASS; PE74_STATUS=NOT_AUTHORIZED; PE74_STARTED=FALSE;
AUTOMATIC_RETRY=DISABLED. This candidate is not final scenario or engineering acceptance.
