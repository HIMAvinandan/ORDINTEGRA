

<!-- XONE-PROJECT-SYNC:START -->
## Xone project record — Ordinal Web and Integration Initiatives (PRJ-006)

### Project context
This repository is mapped to Ordinal Web and Integration Initiatives in Xone. HIMAvinandan's ORDINTEGRA initiative is associated with ORDINEXT validity and integration within the wider Ordinal project architecture.
**Project register:** [Xone central project register](https://github.com/HIMAvinandan/xone/tree/main/Directories/01-OPERATIONS-AND-ORDINAL/PROJECTS)
**Cross-project operating baseline:** [OMI Operating Baseline and Readiness Register](https://github.com/HIMAvinandan/xone/blob/main/Directories/03-ARCHITECTURE-ENGINEERING-AND-SCIENCES/PROJECTS/omi-connectivity/OPERATING-BASELINE-AND-READINESS.md)
**Assignment integration:** [Assignment-Release Integration Register](https://github.com/HIMAvinandan/xone/blob/main/Directories/03-ARCHITECTURE-ENGINEERING-AND-SCIENCES/PROJECTS/omi-connectivity/ASSIGNMENT-RELEASE-INTEGRATION-2026-12-27.md)

### Repository purpose and responsibility
ORDINTEGRA is the sole assignment eligibility, risk-coverage, signed release and assignee-acceptance authority in the OMI/Debugs/Foundation integration. Foundation owns deposit/payable allocation; Debugs authorises and verifies signatures; OMI orchestrates intake and requests. Neither OMI nor Foundation may substitute for ORDINTEGRA release.

### Current state and evidence
Main remains the procedural chronology/specification baseline. Draft PR #1 adds executable assignment registration, per-step risk coverage, signed release, separate assignee acceptance, state revalidation, Foundation mTLS allocation readback and WordPress published-document revision verification. Current head 13a5493caff586355f72d6116fe4273067c94e7d is open/draft/mergeable; assignment-authority workflow #52107814463 passed. The branch is not merged or deployed.

### Architecture, dependencies and operating boundaries
Release is conjunctive: current exact Foundation allocation; complete approved risk coverage; current published-document set; valid assignment version, expiry, key purpose, signature and audit chain. ORDINTEGRA emits a separate signed assignment_released event. Assignee acceptance is a distinct signed event. No payment execution, fund transfer or settlement is performed by this service.

### TrT and WordPress source note
Published WordPress page 662 defines the Transaction Initiation Token as a minimum monetary deposit/qualification (₹20,000.20 INR or applicable equivalent) and its compensation/deposition terms; it does not expose a JWS/JWT issuer. The optional JWS verifier is for a separately specified issuer and is not a live integration with page 662. The current transaction_token_digest_sha256 field remains provisional pending a verified TrT deposit-evidence model, INR-equivalent/FX source, compensation-clearance evidence and eligibility authorisation.

### Security and data handling
Keep private signing keys in KMS/HSM or another protected external signer. Store only key references, public fingerprints, signatures, evidence digests and audit metadata. Production requires mTLS, workload identity, key rotation/revocation, durable storage, monitoring, backup/restore and incident recovery.

### Documentation navigation and provenance
**Authoritative Xone project dossier:** [ORDINTEGRA dossier](https://github.com/HIMAvinandan/xone/blob/main/Directories/03-ARCHITECTURE-ENGINEERING-AND-SCIENCES/PROJECTS/ordintegra/README.md)
**Assignment integration:** [Assignment-Release Integration Register](https://github.com/HIMAvinandan/xone/blob/main/Directories/03-ARCHITECTURE-ENGINEERING-AND-SCIENCES/PROJECTS/omi-connectivity/ASSIGNMENT-RELEASE-INTEGRATION-2026-12-27.md)

_This managed section is synchronised from Xone. Local technical material outside these markers remains maintained here._
<!-- XONE-PROJECT-SYNC:END -->

# ORDINTEGRA
Integral validity of ORDINEXT states of live action, aversion and courtesy.

## Contact
For project enquiries, collaboration, or requests for permission to use, adapt, or access material in this repository, contact **avinandan.m.roy@gmail.com**. Please identify the repository, the material or access requested, the intended use, and the scope/duration. No permission is granted merely by sending an enquiry; wait for explicit written authorisation.

## Personal Chronology

The continuous personal chronology is maintained in [chronology/index.html](chronology/index.html). Its branch structure, register, templates and locked maintenance specifications are documented in [chronology/README.md](chronology/README.md) and [chronology/specifications/](chronology/specifications/README.md).


## Current assignment-authority implementation and validation — 2026-12-27

PR #1 current head `09c9671405c7bc05f958d3d05b186661932a6576` is open, draft and unmerged. Its complete test suite passed in run #52107950057. The branch adds immutable assignment-version registration, risk-coverage evidence, exact Foundation allocation read-back, published WordPress document-set checks, separately signed assignment release and assignee acceptance, current-state read-back and fail-closed suspension when required evidence changes.

Foundation PR #24 current-head v2 payable tests passed (#52107935099); Debugs PR #29 current-head assignment verification tests passed (#52107944316); OMI PR #33 pass-through handoff tests passed (#52108012049). These are separate CI runs, not a single deployed end-to-end test.

Production WordPress transaction-token verification and live published-page resolver, Foundation/Debugs mTLS and key dependencies, ORDINTEGRA KMS/HSM key, durable hosted state/audit and runtime deployment remain pending. ORDINTEGRA alone owns assignment release/acceptance; the service does not execute payments or transfer funds.
