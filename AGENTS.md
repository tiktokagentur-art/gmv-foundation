# Coding and Repository Instructions

These instructions apply to contributors and automated tools working in this repository. They do not create permissions, assignments, company policy, or publication authority.

## Authority and source hierarchy

- GMVGANG-wide governance is defined in [tiktokagentur-art/gmv-governance](https://github.com/tiktokagentur-art/gmv-governance). Load only rules relevant to the assigned task; do not duplicate central governance content here.
- Accepted ADRs remain authoritative for the technical architecture and contracts they cover. Proposed ADRs are not implementation authorization. See docs/GOVERNANCE.md.
- CONTRIBUTING.md defines the repository's technical contribution process.
- SECURITY.md, docs/ARCHITECTURE.md, docs/WORKITEM_LIFECYCLE.md, ADR-0003, and ADR-0004 remain relevant within their technical scope.
- GitHub is the source for repository code, issues, branches, pull requests, CI and evidence.

No Aline, Codex, or Symphony role is presumed or required. No assignment, reviewer identity, approval, handoff, or execution path may be inferred from historical instructions.

## Design authority for GMVGANG-branded interfaces

For GMVGANG-branded internal interfaces, visual prototypes, presentation material, and corporate-facing UI assets maintained here, use the CEO-adopted [GMVGANG Design V2 master](https://github.com/tiktokagentur-art/gmv-design/blob/main/design-v2/FINAL-MASTER-PACKAGE.md) and its subordinate specifications. Compatible V1 rules may fill only topics V2 does not define; V2 wins conflicts. This governs corporate visual presentation only. It does not override accepted technical ADRs, product requirements, accessibility/security controls, or grant website migration, deployment, or publication authorization. Do not infer production acceptance for individual assets from the design-master adoption.

## Working method

1. Read the actual assignment, scope, non-goals, acceptance criteria, and risk class.
2. Inspect existing code, tests, and applicable accepted ADRs. Record the base revision when relevant.
3. Use the repository's documented branch and pull-request process. Do not bypass configured protections, CI, or access controls.
4. Run the tests that are relevant to the changed code and report the actual results.
5. Demonstrate completion against the stated acceptance criteria. Do not invent extra acceptance criteria or review gates.

A GitHub Issue is not by itself a worker claim or permission grant. Technical assignment and lifecycle contracts in ADR-0003 remain applicable where implemented. No contributor or tool may create a second assignment authority, status writer, lease, or self-assignment mechanism.

## Resource efficiency

Report only material progress, blockers, decisions required, and completed work. Avoid duplicate analysis and unnecessary status messages.

## Tests and CI

Use the current commands and prerequisites in CONTRIBUTING.md. The repository currently documents:

    npx --yes markdownlint-cli2@0.24.0
    python3 scripts/validate_structure.py
    python3 scripts/gitleaks_scan.py
    ruff check app tests migrations scripts
    pytest

Before integration, the applicable CI checks must pass on the current pull-request head. A locally skipped test is not positive test evidence. Do not claim a test or check passed unless it was actually executed and its result is available.

## Security and production boundaries

- Never expose, log, or commit secrets. Use only appropriate test data.
- No force-push, admin bypass, or permission escalation.
- Do not weaken configured protections or security controls without explicit authorization.
- No production deployment, secret change, IAM change, or ruleset change without the specific required authorization.
- Do not modify accepted ADRs or technical contracts casually; follow the repository's documented change process.
- Applicable law, contracts, privacy, and security obligations remain in force.

## Engineering self-check (CRG-001A)

The following are useful technical self-check areas when the corresponding code changes. They are not a mandatory independent-review process. A separate reviewer is required only where an applicable law, contract, concrete technical control, or explicit CEO decision specifically requires one.

### Assignment and lifecycle integrity

For changes to WorkItem, scheduler, claim, lease, or fencing contracts, verify that the change does not introduce a second assignment authority, second status writer, or self-assignment path. Preserve the existing architecture and lifecycle boundaries.

### Interface and data-contract compatibility

For changes to api/openapi.yaml, authentication, identity, lifecycle, or versioned schemas, check for incompatible field changes, removed error cases, and silent format changes. Preserve existing contracts or document the required migration and authorization.

### Privileges, evidence, and merge boundaries

For GitHub Actions, secrets, permissions, production APIs, and release paths, verify whether new write privileges, secret access, bypasses, or unverified deployment triggers are introduced. Confirm the current head SHA and actual CI evidence. Do not treat a review comment, self-reported check, or synthetic status as a formal GitHub approval or deployment permission.

## Company-wide authorization — GMV-STD-001 and GMV-STD-002

This repository and every agent, model, tool, worker or automation operating here must follow [GMV-STD-001 — No Ticket, No Work](https://github.com/tiktokagentur-art/gmv-standards/blob/main/GMV-STD-001-NO-TICKET-NO-WORK.md), [GMV-STD-002 — Autonomous Backlog & Work Generation](https://github.com/tiktokagentur-art/gmv-standards/blob/main/GMV-STD-002-AUTONOMOUS-BACKLOG-WORK-GENERATION.md), and governance rules GOV-010/GOV-011.

- A valid, bounded GitHub Work-Issue authorizes its documented scope under GMV-STD-001; no separate CEO approval is required per eligible ticket.
- Operational and quality Work-Issues may be created within this repository's existing domain remit. Strategic Work-Issues may be created only when directly mapped to an already approved GMVGANG company objective. New strategic objectives remain CEO decisions.
- Ticket creation and execution eligibility are separate. A generated issue is not dispatchable merely because it exists; verify the required fields, scope, non-goals, acceptance criteria, duplicates, dependencies, WIP, permissions and all applicable domain controls.
- A Work-Issue does not itself claim a worker, create an assignment/lease, bypass an existing dispatch authority, or override accepted ADRs and repository lifecycle contracts.
- Work only within the authorized scope. Do not self-assign outside the applicable assignment model, expand scope, add speculative cleanup/refactoring, or create work to remain busy.
- If no eligible work exists, state IDLE and continue only an already authorized discovery cadence. Missing repository access or broken integrations are BLOCKED with an exact reason.
- Integrated quality checks belong in execution and CI: acceptance criteria, tests, domain checks and evidence. No mandatory Independent Review, separate reviewer role or artificial approval gate is introduced.
- Critical incidents permit only minimum proportionate containment within existing permissions, with an incident record added promptly. Explicit CEO direct instructions authorize only their stated scope and must be recorded promptly.
- Preserve all repository-specific technical, research, privacy, commercial, editorial, design, WIP, security, publication and release controls. This policy does not bypass them.
