# Coding and Repository Instructions

These instructions apply to contributors and automated tools working in this repository. They do not create permissions, assignments, company policy, or publication authority.

## Authority and source hierarchy

- GMVGANG-wide governance is defined in the gmv-governance repository.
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
