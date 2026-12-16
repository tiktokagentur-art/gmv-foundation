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

A valid Work-Issue authorizes its documented scope, but it does not itself create a worker claim, assignment, lease, permission escalation or new assignment authority. Technical assignment and lifecycle contracts in ADR-0003 remain applicable where implemented. No contributor or tool may create a second assignment authority, status writer, lease, or self-assignment mechanism.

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

A valid GitHub Work-Issue is itself authorization to execute the work documented in that issue. No separate CEO approval or authorization comment is required per ticket. This applies to existing and new valid open Work-Issues across all active GMVGANG repositories.

- Confirm that the issue is a concrete work order with an objective, bounded scope, expected result and acceptance criteria; its actual content determines its type.
- Read the issue's scope, non-goals, dependencies, explicit holds and repository-specific constraints before execution.
- Resolve routine details autonomously from repository conventions and reliable evidence. Ask Petrus only for a material decision or genuine blocker.
- Apply GMV-STD-002. Eligible agents/workflows may create concrete operational and quality Work-Issues within existing repository/domain remits, and strategic Work-Issues only when directly supporting an already approved company objective. Ticket creation and execution eligibility are separate. A generated ticket is executable only when it meets the valid Work-Issue contract, the applicable approved-objective or domain-remit linkage, duplicate/dependency/WIP/readiness checks and all existing domain controls. Uncertain or ineligible findings remain non-executable proposals; new strategic objectives remain CEO decisions.
- Explicit ticket-specific holds, blocked states, dependencies, non-goals, WIP limits, and legal, privacy, security, data-access, commercial and repository-specific controls remain binding.
- **CEO direct instruction:** A clear direct instruction from Petrus authorizes immediate work within its stated scope even if a GitHub item does not yet exist. Create or update the responsible GitHub record promptly, normally in the same work session, and link the instruction. An analysis/investigation request does not authorize implementation of recommendations.
- **Recurring mandate/automation:** Verify the specific current GitHub mandate/automation record, purpose, scope, cadence, access, side-effect boundaries and pause/expiry conditions. A schedule or prompt alone is insufficient.
- **Critical incident:** Only minimum proportionate containment for credible active/imminent material harm is allowed within existing permissions; record the signal, action, rationale, evidence and remaining risk promptly.
- A ticket authorizes only its documented scope. Separate work with an independent purpose requires a separate valid Work-Issue; that issue authorizes its own scope.
- This rule does not grant self-merge, deployment, production-change, external-commitment, spending, or publication authority. Existing CEO and technical release boundaries remain in force.
- Classify legacy open issues as valid Work-Issue, proposal, duplicate/obsolete, blocked/dependent or completed. Do not execute proposals or tickets with explicit holds.

Follow the accepted [GMV-STD-001](https://github.com/tiktokagentur-art/gmv-standards/blob/main/GMV-STD-001-NO-TICKET-NO-WORK.md) and [GMV-STD-002](https://github.com/tiktokagentur-art/gmv-standards/blob/main/GMV-STD-002-AUTONOMOUS-BACKLOG-WORK-GENERATION.md) as the canonical company-wide standards, together with the relevant GOV-010/GOV-011 rules.

## Cross-repository change baseline

Apply the approved [BIS-001 Branch & Integration Standard](https://github.com/tiktokagentur-art/gmv-standards/blob/main/BRANCH-INTEGRATION-STANDARD-BIS-001.md) and [Repository Type Matrix 001](https://github.com/tiktokagentur-art/gmv-standards/blob/main/REPOSITORY-TYPE-MATRIX-001.md) to tracked-file changes. These common rules supplement, and do not weaken or replace, this repository's stricter CONTRIBUTING.md process, accepted ADRs, configured CI, security rules or actual GitHub protections. The repository's engineering-specific checks remain authoritative.
