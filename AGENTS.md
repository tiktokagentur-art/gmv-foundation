# Coding and Repository Instructions

## CEO decision — ticket-based work authorization (effective 2026-12-16)

A valid GitHub Work-Issue is itself authorization to execute the work documented in that issue. No separate CEO approval or authorization comment is required per ticket. This applies to existing and new valid open Work-Issues across all active GMVGANG repositories.

- Treat a concrete issue with an objective, bounded scope and expected result as a work order; execute it within that scope.
- Routine details should be resolved autonomously from repository conventions and reliable evidence. Ask only for a material decision or genuine blocker.
- Proposals, ideas, scan findings, duplicates and obsolete records are not automatically work orders. Convert a proposal into a concrete Work-Issue before execution.
- Explicit ticket-specific holds, blocked states, dependencies, non-goals, WIP limits, and legal, privacy, security, data-access, commercial and repository-specific controls remain binding.
- A ticket authorizes only its documented scope. Separate work with an independent purpose gets a separate issue; that new valid Work-Issue is itself authorized.
- This rule does not grant self-merge, deployment, production-change, external-commitment, spending, or publication authority. Existing CEO and technical release boundaries remain in force.
- Classify legacy open issues once: valid Work-Issue, proposal, duplicate/obsolete, blocked/dependent, or completed. Make valid Work-Issues actionable without per-ticket CEO approval; do not blindly execute proposals or tickets with explicit holds.

This CEO decision supersedes any generic per-ticket authorization requirement elsewhere in this file. It does not override explicit constraints in the individual issue or domain-specific controls.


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

## Company-wide authorization — GMV-STD-001

This repository and every agent, model, tool, worker or automation operating here must follow the accepted company-wide [GMV-STD-001 — No Ticket, No Work](https://github.com/tiktokagentur-art/gmv-standards/blob/main/GMV-STD-001-NO-TICKET-NO-WORK.md) and governance rules GOV-010/GOV-011.

- Before starting work, identify an existing GitHub work item, its explicit CEO authorization or clearly applicable pre-approved mandate, and the exact scope and acceptance criteria.
- An open, assigned, labelled, generated or automatically created issue is not authorization by itself.
- Work only within the authorized scope. Do not self-assign, expand scope, add speculative cleanup/refactoring, or create work to remain busy.
- If no authorized work exists, remain idle and report that fact.
- Improvement ideas and scan findings may be submitted to the central non-executable [Improvement Backlog](https://github.com/tiktokagentur-art/gmv-operations/tree/main/improvements). A proposal must not trigger implementation, a branch, PR, scheduled run or executable child ticket.
- Critical incidents permit only minimum proportionate containment within existing permissions, with an incident record added promptly. Explicit CEO direct instructions authorize only their stated scope and must be recorded promptly.
- Preserve all repository-specific technical, research, privacy, commercial, editorial, design, WIP, security, publication and release controls. This policy does not bypass them.
