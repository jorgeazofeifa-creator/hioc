# HIOC design governance handoff

Baseline: 6dfc6f6284618cb1c8313877d645ef7afff8235c. Approved visual references: V4 Blueprint and V2 Laboratory, preserved byte-for-byte. V2 register remains DRAFT_DEMO_NOT_EXHAUSTIVE. This package closes preparation of design governance only; it is not exhaustive scenario acceptance or production authorization.

## Permanent rules

1. The interface must communicate information, not explain its own engineering philosophy.

2. Every user-facing status, metric, interaction and action must be supported by existing HIOC functionality or an explicitly approved future roadmap requirement. UX/UI design must not silently expand the engineering scope.

3. When HIOC cannot establish an expected operational condition, the interface must communicate the available reason, affected capability and appropriate corrective action instead of presenting an unexplained Unknown status.

4. HIOC must perform as much diagnosis as its supported capabilities allow. It must communicate the problem, affected functionality, established cause and specific corrective action. It must not transfer unnecessary diagnostic work to the operator.

5. Infrastructure information and management functionality must have a consistent, reusable user experience throughout HIOC. Contextual actions must reuse existing destinations and components rather than create fragmented troubleshooting interfaces.

6. When recommending an action, HIOC must identify the specific affected component, the exact action required and where to perform it. Whenever supported, provide direct access to that action.

7. Every existing and approved future operator-relevant capability must have an explicit frontend presentation disposition. No supported scenario may be omitted without an explicit justification.

8. Codex must implement the approved HTML references and presentation contracts. It must not invent statuses, labels, metrics, formatting rules, interactions, recommendations, navigation destinations or functionality.

9. The HIOC Product Experience Blueprint, Scenario Laboratory, Presentation Contract and Coverage & Traceability Matrix must represent the fully realized HIOC product, encompassing all existing and approved future development requirements. Current implementation limitations must not restrict the final UX/UI design. Implementation sequencing is a separate concern governed by the Master Plan.

## User instruction (verbatim)

IMPORTANT: when you say things like "There is an important limitation here: the current PE-7 response exposes sanitized source references, evidence quality and evaluation results. It does not necessarily expose every underlying diagnostic detail needed to produce a specific repair instruction." makes me feel like you are not understanding because you MUST remember that we are designing for ALL possibilities when ALL the development of all current and future phases of HIOC are completed and NOT for what is available today.

## Non-regression
Adding functionality or scenarios must never remove, simplify or weaken previously approved experiences without explicit user authorization. V1 is rejected as a UX reference.

## Presentation contract
Seven destinations: Overview, Incidents, Inventory, Services & Functions, Topology, Analytics, System Management. Overview attention/actions precede seven domains: Internet & connectivity, Local network, Power & UPS, Core infrastructure, Home automation, Surveillance, Media & entertainment. No raw stale counts as health. Shared Asset, incident, service, function, dependency, surveillance, metric/history and management details. Reuse contextual destinations; no separate troubleshooting page per reason.

Keep health, severity, lifecycle, monitoring policy, observation freshness, coverage, compatibility and operation outcome independent. Never infer failure from stale discovery or healthy daemon alone. No frontend health/correlation engine. Show actual established cause, affected function, what remains working, exact corrective procedure and destination, recovery evidence. If cause unproven, say what is established and provide the specific next supported diagnostic action. No dead links or fake management actions. No automatic mutation retry; reconcile uncertain result; explicit reapply after revision conflict. Preserve trust/privacy boundaries.

Use V2 scenario IDs, labels and examples as approved UX baseline, not authoritative backend enums or actual live diagnoses. Validate each binding against its producer/approved phase contract. Do not silently map major severity to critical. Unknown/missing/expired/not monitored/not applicable are distinct; missing numeric values never zero. Normal states concise; actionable states specific. Loading, empty, error, disabled, success, conflict, uncertain and recovery states require actual browser acceptance when applicable.

## Numeric formatting baseline (subject to producer traceability)
Latency/jitter ms 1 decimal; packet loss/availability percent 2; speed Mbps 1; counts integer; DHCP utilization percent 1; battery/UPS load percent integer; voltage/power V/W 1; energy kWh 2; runtime/uptime duration; CPU/memory/storage percent 1; GiB 1; GB/TB 1; temperature °C 1; load average unitless 2; recording availability percent 2; retention days 1; gaps duration; fps 1; bitrate Mbps 2; coverage x of y. Preserve existing disk forecast threshold 90%. No invented conversion, threshold or aggregation; exact duration/timezone and missing-value labels require phase contract verification.

## Phase acceptance
Before implementing each applicable scenario, reconcile exact source enum, trigger, severity, data fields, units, dynamic template, destination, permissions, recovery, history and combinations. Preserve all outstanding matrix requirements. Where future contracts are not yet defined, design for completed functionality and resolve exact bindings within the owning phase, not by inventing them. Obtain explicit approval for any new UX decision or conflict. Use focused browser and regression checks appropriate to changed scope, not blanket retesting.

## Current checkpoint
PE-7.3 COMPLETE/PASS. PE-7.4 NOT_AUTHORIZED/NOT_STARTED. Existing sequence: bounded migration/operator edits/evaluation on approved Assets and numeric profiles, applicable P matrix, exact allowed writes, actual UI and independent acceptance; no recurring activation. PE-7.5 then PE-7.6 then PE-8. AUTOMATIC_RETRY=DISABLED. No changes to this sequence.
