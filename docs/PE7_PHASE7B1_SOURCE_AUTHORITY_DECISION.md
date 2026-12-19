# Phase 7B.1 source authority decision and bounded implementation

Status: COMPLETE/PASS upon verified closure publication — owner-approved source-specific OFFLINE semantics, bounded producer and existing-pipeline guards, affected-scope validation PASS, native qualification PASS, and explicitly accepted tested numeric profile and exact mapping. No production authorization.

## Governing reconciliation
PE7_EXPECTED_AVAILABILITY_IMPLEMENTATION_CONTRACT.md section 8 defines OFFLINE as qualified physical outage, permits separately authorized DEVICE network sources with approved negative meanings, and prohibits inferring outage from passive absence or failed collection. The later PE7_TARGETED_OBSERVATION_AND_ROADMAP_AMENDMENT.md authorizes targeted observation development subject to finite authority, distinguishes network availability from electrical power-loss cause, and preserves original criteria. C13/C14/C16 and all successor P/A obligations remain. The evaluator uses physical_device_authority for both positive and negative DEVICE observations; scope alone is insufficient. No silent reinterpretation of OFFLINE is permitted.

## Evidence consolidation
Reuse earlier source-gate record, completed HA natural session and both identity bindings. Additional operator-supplied ICMP evidence: PI3 initial four requests each to gateway and two selected assets all answered; ten rounds of two requests per target over 214 seconds yielded 60/60 replies. Maximum target RTT in initial Regleta sample 1039.454 ms; subsequent baseline maximum 407.033 ms for Regleta and 181.872 ms for bulb. PI5 initial Regleta 0/4 while gateway, PI3 and bulb answered 4/4 each. Later PI3 Regleta 10/10 (73.760–632.283 ms), PI5 10/10 (62.692–842.160 ms), matching expected MAC and REACHABLE neighbor after each. Runs ended/started 19 seconds apart, not simultaneous. Earlier PI5 nonresponse cause unknown. Controlled ARP disconnection/restoration established positive/unknown/positive with gateway responsive; no timestamps reconstructed. No further healthy-device or repeated disconnection test required for this decision.

## Proposed source contract
PI3 primary, explicit selected assets only, no broad discovery. Current unique strong canonical attachment and active unambiguous address ownership checked before and after observation; changed or conflicting identity/address yields UNKNOWN. Fresh matching ARP reply or ICMP response with independently verified current identity establishes positive network presence; neither proves application health. ICMP without verified binding cannot qualify. A single nonresponse is UNKNOWN. A completed bounded assessment with no matching ARP or ICMP response, stable identity binding, successful collector execution and fresh responsive gateway and applicable wireless controls is candidate negative evidence of target network unreachability from PI3, not proof of electrical failure. Missing controls, shared-path uncertainty, address drift, malformed responses, failed/incomplete collection, clock/epoch discontinuity or contradictory evidence remain UNKNOWN or explicit collection failure as appropriate. Responsive peer on unknown AP does not exclude target-specific AP failure. PI5 corroboration optional; no automated PI5 transport established. Orbi optional topology context, not prerequisite; association cache is not fresh reachability proof. No new Orbi investigation.

## Exact semantic decision
Recommend approving OFFLINE for this qualified source to mean sustained whole-device network unavailability from the designated observer under the approved controls, without asserting power loss, hardware failure or root cause. This is a prospective source-specific clarification of the original physical-outage wording, requiring explicit owner acceptance; if physical outage instead requires independent proof of device failure rather than network unreachability, the current source is NO-GO for negative authority. Do not enable physical_device_authority for candidate negatives until accepted. Shared path failures cannot be conclusively excluded with current controls; this limitation must remain visible and not be represented as isolated device failure. If the owner requires conclusive shared-path discrimination, stop at that limit.

## Implementation boundary after acceptance
Reuse existing observation schema, profile, storage, evaluator, incident and contextual UI; inspect local producer authorization and protected transaction boundaries before code. Use actual UTC observation and collection times, schema-compliant UUID4 hex32 producer epoch tied to boot/process continuity (not raw boot ID), canonical sample digest, mapping revision/hash, exclusive validity deadline. No replay, raw private identifiers in Git, implicit Asset creation, recurring activation or PE-7.4. Numeric timing/counts/traffic budget are step 2, not approved by this record. Validate affected scope and security, then separately authorized bounded native qualification. At closure reconcile stale current Master Plan markers while preserving historical snapshots. No runtime or application changes in this document.

## Owner acceptance — 2026-12-18
Owner explicitly approved the proposed source-specific OFFLINE definition and continuation through bounded profile, implementation and validation subject to existing production authorization. The accepted meaning is sustained whole-device network unavailability from the designated observer under approved controls; no power-loss, hardware-failure or root-cause assertion. This resolves the semantic decision only. Existing UNKNOWN handling and shared-path limitations remain. No other original criterion is amended.

## Step 2 — candidate bounded profile
For the initial two-asset cohort only: expected report period 60 seconds, allowed jitter 15 seconds, max age 90 seconds, evaluation interval 60 seconds, negative confirmations 3, recovery confirmations 2, grace 120 seconds, reminder interval null. These are engineering policy candidates, not measured long-term cadence or approved production defaults. Three-second per-request deadline exceeds measured maximum 1.039454 seconds; one ARP and one ICMP per selected target and gateway per assessment, maximum six requests, no automatic retry. A negative requires both target methods to complete without response and fresh positive gateway and other selected wireless peer evidence; shared uncertainty, missing peer, identity change, execution failure or partial collection yields UNKNOWN. Peer reachability does not prove common AP health. Maximum 18 seconds sequential probe wait, with a proposed 25-second whole-assessment deadline; schedule remains disabled. Cadence/jitter/freshness must be qualified by bounded native execution before PE-7.4 and concrete values explicitly accepted as required by original section 8. No extrapolation to all inventory devices. No profile installed.

## Implementation review findings
Existing ObservationStore commits normalized rows but unconditionally replaces latest row per asset/source; local producer integration must prevent stale or concurrent overwrite and preserve epoch/replay handling. Existing remote ObservationProtocol requires mTLS/HMAC and separate source ACL; local producer must not bypass equivalent local authorization or write Asset policy. No network I/O while Asset/incident locks held. Existing evaluator freezes counts on UNKNOWN/STALE, so three distinct qualified negatives plus grace are not necessarily consecutive wall-clock assessments; preserve this existing behavior rather than silently changing it. Native collection and source integration remain to be implemented and tested. No application test execution claimed.


## Step 3–4 — bounded candidate implementation and validation (2026-12-18)

The approved source-specific semantic clarification supersedes the earlier negative-authority NO-GO for **development and finite qualification only**. For production use, native evidence and explicit acceptance of concrete timings, the exact mapping and existing authorization requirements are still mandatory.

- `pi4/lib/hioc/availability_network.py` implements a Linux PI3 finite collector with an exact two-target allowlist and gateway control. It reuses the accepted PE-4 inventory schema/age and PE-5 strong-attachment checks, additionally requires a unique active DHCP owner in both directions before and after collection, checks route/interface/local address and same boot, and pins the gateway MAC from an existing kernel neighbor entry. That entry is not itself positive evidence. A fresh matched ARP or nonce-correlated ICMP reply supports direct presence. One ARP and one ICMP Ethernet request per binding, no kernel ARP-resolution retries from these probes; three-second windows, no automatic retries, maximum six completed requests and 25 seconds per assessment. Socket execution or binding changes fail closed. Matching but inconsistent identity or malformed correlated replies are UNKNOWN; target dual nonresponse requires fresh matching gateway and other selected wireless peer replies. The peer is a selected wireless control, not proof of a shared AP or exclusion of target-specific network-path failures. ARP/ICMP are not cryptographic device authentication.
- Normalized observations use the existing validated PE-7 schema and mapping digest. Process UUID4 epoch is bound to unchanged observer boot throughout the finite process; UTC assessment opening bounds freshness conservatively, collection time is separate, individual request times and opaque trace/sample digests distinguish reports, and wall/monotonic clock disagreement is rejected. No raw private inputs are published. The profile is a candidate fixture in memory. No profile, timer, credentials, policy, incident, or observation file is installed on PI3.
- Existing signed ObservationProtocol now checks exact candidate-source meaning, scope, freshness and quality under its existing source/Asset ACL and authentication. Existing atomic ObservationStore rejects stale/nonadvancing/conflicting candidate-source replacements under its existing writer lock, without changing the HA source contract or store schema. The finite runner does not call the production protocol or writer; production integration remains disabled, with the source-specific runtime grants, configuration, installation and whole-process authorization to be assessed at the existing downstream gate.
- `pi4/bin/hioc-qualify-targeted-network.py` runs the native collector and the existing evaluator with an in-memory test policy and state, never Asset policy or case lifecycle writes. It requires explicit target, expected target MAC, selected peer, gateway, interface, inventory and lease paths. Run with `--controlled` only after operator authorization: one healthy baseline, three controlled nonresponse assessments 61 seconds apart, then two recovery assessments 61 seconds apart. Maximum six assessments/36 application requests; no state persistence; stop on unexpected evidence, missed cadence or error. Restore the target after any stop. The recovery stage permits manual reconnect time, not evidence of a guaranteed cadence across the operator pauses. The normal evaluator preserves UNKNOWN/STALE counter freezing; no claim of consecutive wall-clock negatives outside the bounded three-round test.
- Affected-scope validation executed in the engineering environment against the exact base repository dependencies: `PYTHONPATH=pi4/lib:tests python -B -m unittest test_pe7_network test_pe7_evaluation test_pe7_security test_pe7_ha -q` — **52 tests PASS** (12 new network cases, 13 evaluator, 10 security including real local mTLS, 17 HA cases). Coverage includes real inventory-validator path with fixture inputs, distinct samples and recovery/grace, missing/conflicting controls, malformed/incorrect packet correlation, clock/boot changes, unique DHCP bindings, existing signed source ACL, exact reason/freshness, and actual temporary atomic-store stale overwrite rejection. The finite CLI help also executed under system Python with isolated/no-bytecode flags. These are repository engineering results, **not independently accepted native PI3 evidence**. No physical device probe was executed from the engineering environment.

## Step 5 — finite native acceptance procedure (historical pre-run instructions)

The selected assets' historical identity/presence evidence is retained; do not repeat the earlier manual ping or HA observation sessions. The remaining action is the finite operator-run candidate qualification on PI3, using the previously confirmed target and peer. Capture the printed per-round receipts and final result; any mismatch or error is NO-GO, not a reason to repeat blindly. Review actual native cadence and six-round behavior, explicitly accept the numeric profile and exact mapping, independently verify the published source and final scope, and then update all current Master Plan markers at closure. No recurring monitoring, production Asset enablement, PE-7.4, additional device enrollment, broader discovery, Orbi login or automated PI5 federation is authorized here.

### Native attempt 1 and candidate correction (2026-12-18; historical, superseded by native PASS below)

Operator-supplied synchronization reached commit `6b6aae7d4746f7bfa4f45fe91d4ae7c641999a23` with clean PI3 main; runner returned `STOP_NOT_QUALIFIED / KeyError / production_mutated=false` before printing its first qualification receipt. No controlled disconnect or native availability evidence was reported. Review identified the direct access to the IPv4-filtered iproute2 JSON interface `address` field as the likely failure; the missing-field case is reproduced with a fixture, not independently confirmed on PI3. The corrected reader obtains the local MAC from bounded kernel sysfs, cross-checks the optional link-layer JSON field if present, and emits fixed diagnostic stage codes without revealing private values. Added regression coverage for omitted, matching, conflicting, and missing MAC information, fail-closed diagnostic receipts, and the complete six-round runner with simulated clock/operator controls. The same focused suite now passes **54 tests** (14 source/runner, 13 evaluator, 10 security, 17 HA). No timing/authority policy, probing budget or production permission changed. Native qualification remains pending; execute only the corrected immutable candidate, not an additional manual diagnostic campaign.

### Native attempt 2 — PASS, 2026-12-18 Costa Rica / 2026-12-19 UTC

OPERATOR_SUPPLIED PI3 terminal transcript: clean synchronized main at `62a72c499be013e375b2d8a08ca7a09945e2e21b`. The corrected runner reached `NATIVE_CANDIDATE_PASS`, 6 rounds, 36 completed requests, `production_mutated=false`, `recurring_activation=false`, `policy_installed=false`. No diagnostic error. The first baseline succeeded, then the selected target was disconnected and restored by the operator in the guided procedure. The peer remained AVAILABLE and both gateway methods returned REPLY every round; no electrical failure or common-AP discrimination claim is made.

Exact tested opaque mapping SHA-256: `2cb41980d20af5ba33daf9104d8b31bf4f418e34ec9b525a7886844ad99a411e`; target reference `7ff417d97761bf022d39772bdf6fa61e65665acc560cf5787dec1651d73194e9`; peer reference `204d2173f0536afb0c6606e3a967dcad81ac98584e783cf612aee7e6c8b4fb49`. Underlying raw IP/MAC/inventory/packet trace and mapping preimage are not published. Exact mapping is operator-supplied; independently reconstructed receipt digest is not independent physical observation or cryptographic device authentication.

| Stage | UTC observation opening | Assessment seconds | Target state | Peer state | Target confirmations (negative/positive) |
|---|---|---:|---|---|---|
| BASELINE | 2026-12-19T03:14:43.504425Z | 18.586 | AVAILABLE | AVAILABLE | 0/1 |
| NEGATIVE_1 | 2026-12-19T03:15:49.404665Z | 18.588 | DEGRADED | AVAILABLE | 1/0 |
| NEGATIVE_2 | 2026-12-19T03:16:50.404773Z | 18.531 | DEGRADED | AVAILABLE | 2/0 |
| NEGATIVE_3 | 2026-12-19T03:17:51.405032Z | 18.517 | OFFLINE | AVAILABLE | 3/0 |
| RECOVERY_1 | 2026-12-19T03:19:19.001169Z | 18.578 | RECOVERING | AVAILABLE | 0/1 |
| RECOVERY_2 | 2026-12-19T03:20:20.001304Z | 18.578 | AVAILABLE | AVAILABLE | 0/2 |

Actual assessment duration range 18.517–18.588 seconds (within 25; 6 completed requests each). Observation openings for the three negative rounds advanced 61.000108 and 61.000259 seconds; first to third negative evaluation elapsed 121.929352 seconds (3 distinct confirmations and >=120-second grace). Recovery observation openings advanced 61.000135 seconds; two distinct positive confirmations, RECOVERING then AVAILABLE. Baseline-to-first-negative opening gap 65.900240 seconds, and third negative to first recovery opening gap 87.596137 seconds, which includes deliberate operator reconnect and is not proof of continuous 60-second scheduling; no cadence extrapolation outside the qualified bounded intervals. Freshness deadline policy is 90 seconds; every individual assessment/evaluation completed well within it, exclusive deadline and stale/UNKNOWN behaviors additionally covered by repository tests. 12 distinct normalized sample IDs. 12 gateway and 12 peer matching responses; 6 target matching replies across baseline/recovery, 6 controlled target nonresponses. This establishes the approved network-scope authority for the tested binding/profile in this bounded exercise, not isolated device/power/hardware failure or deployment readiness.

Receipt canonical SHA-256 independently recomputed using the actual existing `hioc.availability_contract.digest` from the six operator-supplied JSON receipts: `dd776eded1a0c0ef5b6d34a6242047a160787a2e279329e3a292d6c6c3481d08`, exact match with runner output. Full normalized receipts below; no missing raw packet bytes reconstructed. Separate remote read verified main and the following exact Git blobs match the locally tested bytes:

- `pi4/lib/hioc/availability_network.py`: `c2aad1a51ae5204221aeecb2f184389214e7d27b`
- `pi4/lib/hioc/availability_protocol.py`: `28c0d0df1ca5dbcf5a5d83889cf024bd029145d6`
- `pi4/lib/hioc/availability_observation.py`: `828e604c6880262e708fd2ba610f4a74d9f436ae`
- `pi4/lib/hioc/availability.py`: `c56a2c29fa712609adc9121d48c1639b69b818ba`
- `pi4/lib/hioc/availability_contract.py`: `1479d5c553608b6ceafc14e9553c7aa8f8839de1`
- `pi4/bin/hioc-qualify-targeted-network.py`: `b67ac3f7b25a7205d2fc496255db528fdbef4097`
- `tests/test_pe7_network.py`: `d098673181b99ff8b0081e99d0da4fcffb5de379`
- `tests/test_pe7_evaluation.py`: `28d18e0ecd38fd8164c6b81edb5285dd9e578079`
- `tests/test_pe7_security.py`: `0de3c5b7487d2ad3b7e39aa66e167e4d7ebf45e8`
- `tests/test_pe7_ha.py`: `188343966e64254884345cd2c04158c9d1705016`

```json
[
  {
    "collected_at": "2026-12-19T03:15:02.090367Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 0,
        "positive": 1
      },
      {
        "negative": 0,
        "positive": 1
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.586,
    "evaluated_at": "2026-12-19T03:15:02.097851Z",
    "evidence": [
      "POSITIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:14:43.504425Z",
    "reasons": [
      "MATCHING_ARP_OR_ICMP",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "da33a5b7d70e9b78c8a429d3c2bf932874f50dd613907d234139fa883bda7449",
      "bff5652ff00f60053dba8ea7b4b37baf5a2f6ac3c006e1368c9a8c5dc013b0f7"
    ],
    "source_sha256": [
      "ebec9144e6a5234fcc1d5313bba44d5d8b97abe7914abfc563b71b82efacf95a",
      "ebec9144e6a5234fcc1d5313bba44d5d8b97abe7914abfc563b71b82efacf95a"
    ],
    "stage": "BASELINE",
    "states": [
      "AVAILABLE",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "REPLY",
        "REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  },
  {
    "collected_at": "2026-12-19T03:16:07.992350Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 1,
        "positive": 0
      },
      {
        "negative": 0,
        "positive": 2
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.588,
    "evaluated_at": "2026-12-19T03:16:07.995089Z",
    "evidence": [
      "NEGATIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:15:49.404665Z",
    "reasons": [
      "CONTROLLED_DUAL_NONRESPONSE",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "567f3a2f1806118cc545aabf6ff9af83a302b52ab7f82a71e2f161011ff4a1a0",
      "32100b56555dee2094ebcc373916330a7e2a087c5438086db48022bcfbfa3720"
    ],
    "source_sha256": [
      "6f951d39fcb45721a9f795e5489a74217cb546bbcb344ba4d7746e4e3540f614",
      "6f951d39fcb45721a9f795e5489a74217cb546bbcb344ba4d7746e4e3540f614"
    ],
    "stage": "NEGATIVE_1",
    "states": [
      "DEGRADED",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "NO_REPLY",
        "NO_REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  },
  {
    "collected_at": "2026-12-19T03:17:08.936147Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 2,
        "positive": 0
      },
      {
        "negative": 0,
        "positive": 3
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.531,
    "evaluated_at": "2026-12-19T03:17:08.938989Z",
    "evidence": [
      "NEGATIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:16:50.404773Z",
    "reasons": [
      "CONTROLLED_DUAL_NONRESPONSE",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "52a0dacd817a08720c85d0735371bae742e953107d7379e46dd7d90b66266537",
      "baebcebd4dfe4697145b965f33d5d7e1218d43b627309a095ee3ffa9c7d7bc50"
    ],
    "source_sha256": [
      "856d250820445a7ef0e769b42e588b728384a8a5b0210d2c8d70bc26d16a01a9",
      "856d250820445a7ef0e769b42e588b728384a8a5b0210d2c8d70bc26d16a01a9"
    ],
    "stage": "NEGATIVE_2",
    "states": [
      "DEGRADED",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "NO_REPLY",
        "NO_REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  },
  {
    "collected_at": "2026-12-19T03:18:09.921695Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 3,
        "positive": 0
      },
      {
        "negative": 0,
        "positive": 4
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.517,
    "evaluated_at": "2026-12-19T03:18:09.924441Z",
    "evidence": [
      "NEGATIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:17:51.405032Z",
    "reasons": [
      "CONTROLLED_DUAL_NONRESPONSE",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "b5e755613893770aeded761c30fed33f137f87c578036bb01ec5532c9227ee79",
      "8fdd0ce49bf6e11583689fe257413b8942fb412676203cddc4ab776b6bfd9eab"
    ],
    "source_sha256": [
      "267952ea08cecabb3fdd258ba84e62f56974069f30df5bebe9b589938f833884",
      "267952ea08cecabb3fdd258ba84e62f56974069f30df5bebe9b589938f833884"
    ],
    "stage": "NEGATIVE_3",
    "states": [
      "OFFLINE",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "NO_REPLY",
        "NO_REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  },
  {
    "collected_at": "2026-12-19T03:19:37.579312Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 0,
        "positive": 1
      },
      {
        "negative": 0,
        "positive": 5
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.578,
    "evaluated_at": "2026-12-19T03:19:37.581939Z",
    "evidence": [
      "POSITIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:19:19.001169Z",
    "reasons": [
      "MATCHING_ARP_OR_ICMP",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "6052959f94c155680ed3ef2aa11a335c9de31211b0bb930162f8f5635110cc75",
      "040ad2243420eb304fd67c39e7d607dabeb4b23f15b7d3789a2cf93513b40aee"
    ],
    "source_sha256": [
      "9da3952bc6f87107faeb831a23f711586c5b0df84a5a197d6182e79625a17921",
      "9da3952bc6f87107faeb831a23f711586c5b0df84a5a197d6182e79625a17921"
    ],
    "stage": "RECOVERY_1",
    "states": [
      "RECOVERING",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "REPLY",
        "REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  },
  {
    "collected_at": "2026-12-19T03:20:38.579323Z",
    "completed_requests": 6,
    "counts": [
      {
        "negative": 0,
        "positive": 2
      },
      {
        "negative": 0,
        "positive": 6
      }
    ],
    "diagnostic": null,
    "duration_seconds": 18.578,
    "evaluated_at": "2026-12-19T03:20:38.581944Z",
    "evidence": [
      "POSITIVE",
      "POSITIVE"
    ],
    "gateway": [
      "REPLY",
      "REPLY"
    ],
    "observed_at": "2026-12-19T03:20:20.001304Z",
    "reasons": [
      "MATCHING_ARP_OR_ICMP",
      "MATCHING_ARP_OR_ICMP"
    ],
    "samples": [
      "c46e8620f5be5c3dceafca76364c8148ee0b5b47b312757dc5115e2a82f5921d",
      "d7f812351c90e2b0d3af9bc053242e792cd07db5d4d1eaa91501b4736372732b"
    ],
    "source_sha256": [
      "58363c3e67aeddd6a45dfc90ecdb94e88380b72f4dcf5f1d14fd1cfb11f91422",
      "58363c3e67aeddd6a45dfc90ecdb94e88380b72f4dcf5f1d14fd1cfb11f91422"
    ],
    "stage": "RECOVERY_2",
    "states": [
      "AVAILABLE",
      "AVAILABLE"
    ],
    "target_methods": [
      [
        "REPLY",
        "REPLY"
      ],
      [
        "REPLY",
        "REPLY"
      ]
    ]
  }
]
```

Historical status after native evidence publication: candidate PASS; explicit profile/mapping acceptance and formal closure were pending. The subsequent owner approval and closure are recorded below.

## Owner numeric profile and mapping acceptance — 2026-12-18 (Costa Rica)

Following the verified native PASS, the explicit request to approve the tested numeric profile and exact mapping for closure (not deployment or recurring monitoring) was explained to the owner. The owner responded verbatim: **“approved”**. Acceptance applies only to the tested PI3 source `pi3_targeted_network_v1`, profile ID `pi3_targeted_candidate_v1`, revision 1, and exact mapping revision 1 SHA-256 `2cb41980d20af5ba33daf9104d8b31bf4f418e34ec9b525a7886844ad99a411e`. No raw private binding values are committed.

| Approved profile/budget parameter | Exact value |
|---|---|
| Expected report / evaluation interval | 60 / 60 seconds |
| Allowed jitter | 15 seconds |
| Maximum observation age (exclusive) | 90 seconds |
| Distinct qualified negative confirmations | 3 |
| Negative grace | 120 seconds |
| Distinct positive recovery confirmations | 2 |
| Reminder interval | null (disabled) |
| Individual request window | 3 seconds |
| Maximum whole assessment | 25 seconds |
| Maximum requests | 6 (one ARP + one ICMP per each selected binding and gateway) |
| Automatic retry | disabled |

The positive meaning remains `MATCHING_ARP_OR_ICMP`; negative meaning `CONTROLLED_DUAL_NONRESPONSE` requires both methods complete with no matched reply, unchanged unique identity bindings, successful bounded collection, fresh responsive gateway and selected wireless peer. This authorizes the source-specific network-unavailability meaning only; it neither proves electrical/hardware failure nor guarantees common-AP discrimination. UNKNOWN/STALE, scope, freshness, distinct-sample, recovery, epoch, conflict and policy boundaries are unchanged. The negative/recovery native case is established for the Regleta target; Office Main Light 1 was the positive peer control. No inference of independently tested OFFLINE behavior for that peer or any other device, and no recurring-cadence assurance, broad deployment or implicit enrollment. Native evidence is OPERATOR_SUPPLIED; the published six receipts were independently reread and rehashed to the reported `dd776eded1a0c0ef5b6d34a6242047a160787a2e279329e3a292d6c6c3481d08` with 12 distinct sample IDs and all 36 bounded requests, and exact executable/test Git blobs were separately verified against the tested source. This is repository/evidence verification, not an independent on-host packet capture or production functional acceptance.

## Formal Phase 7B.1 closure and downstream handoff

The Phase 7B.1 exit requirements in the [approved successor](PE7_TARGETED_OBSERVATION_AND_ROADMAP_AMENDMENT.md#approved-structure-and-publication-gate) are satisfied: qualified identity-bound source and producer/normalizer, affected-scope and security validation (54 PASS), finite separately authorized native evidence (6/6 PASS), evidence-supported numeric profile and exact mapping explicitly accepted, zero production mutation or recurring activation. Earlier failed preflight preserved and resolved. The historical Phase 7A publication ledger and all 188 transfers remain immutable original authority, not a current Phase 7B.1 status record. This closure changes documentation only since native evidence commit `637f4f9f106738a7a149d89b126c386237bc7a7f`; no executable bytes, runtime config, production Asset/incident policy, credentials, schedules, release bundles or original PE-7 contract changed. No engineering/application rerun is needed for a documentation-only closure. Formal closure is effective upon authorized GitHub main publication and separate exact-ref/scope verification; the operator's tested PI3 source was clean and synchronized at the corrected executable commit. Windows/PI3 may fast-forward to the documentation-only closure as one consolidated source synchronization; no runtime action follows.

**PHASE7B1_STATUS=COMPLETE/PASS**; PE-7 remains IN_PROGRESS; PE-7.3 COMPLETE/PASS. Next existing checkpoint is **Phase 7B.2 / PE-7.4 bounded functional acceptance**, still NOT_AUTHORIZED / NOT_STARTED. Before any production action, the existing scope, guarded source/runtime delivery and source-specific grants, profile/mapping installation, exact allowed writes, Asset migration/operator edits/evaluation, actual UI, complete applicable original P matrix and independent acceptance must be addressed under separate authorization. Source schema/ACL and protected transaction boundaries remain; recurring evaluation/notification scheduling stays PE-7.5-gated after accepted P evidence. No new phase, Orbi investigation, broad discovery, automatic retry, PE-7.4 execution or production activation is authorized by this acceptance.
