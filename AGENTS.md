# Coding-Agent-Anweisungen

Diese Datei ist der kompakte Einstieg für Coding-Agenten (Codex, Symphony und
vergleichbare Worker). Sie erteilt keine Berechtigungen, ersetzt keine
Zuweisung und ändert keine Governance. Bei einem Widerspruch gilt die
hierarchisch höhere Quelle.

## Verbindliche Quellen

Hierarchie, höhere Ebene gewinnt:

- Ein `Accepted`-ADR ist verbindlich. Ein `Proposed`-ADR ist keine
  Implementierungsfreigabe. Siehe [Governance](docs/GOVERNANCE.md).
- [Beitragsregeln](CONTRIBUTING.md): Branches, Pull Requests, CI.
- [Sicherheit](SECURITY.md): Keine Secrets oder internen Betriebsdetails.
- [Architektur](docs/ARCHITECTURE.md): Komponenten und Verantwortung.
- [WorkItem-Lebenszyklus](docs/WORKITEM_LIFECYCLE.md): Zustände und Verträge.
- [ADR-0003](docs/adr/0003-single-assignment-authority.md): Genau eine
  Assignment Authority und ein Zustandseigentümer je Domäne.
- [ADR-0004](docs/adr/0004-branch-protection-codeowners.md): Schutz von
  `main`, erforderliche CI-Prüfungen, 0 Approvals.

Keine neue Architektur-, Sicherheits- oder Betriebsentscheidung ohne
ADR-Verfahren. GitHub ist die zentrale Quelle für Issues, Branches,
Pull Requests, CI und Nachweise.

## Arbeitsweise (CES-002, WT-002)

1. Auftrag, Nicht-Ziele, Akzeptanzkriterien und Risikoklasse lesen.
2. Bestehenden Code, Tests und maßgebliche ADRs prüfen; Base-SHA des
   Ausgangsstands festhalten (aktuelles `main`, sofern nicht anders
   zugewiesen).
3. Genau ein Auftrag, ein Feature-Branch, ein Worktree, ein schreibender
   Worker. Keine direkten Änderungen an `main`.
4. Passende Tests ausführen und Ergebnisse nachprüfbar dokumentieren.
5. Jede Änderung geht als Pull Request gegen `main`.
6. Nicht selbst mergen und nicht selbst abnehmen.

Ein GitHub-Issue ist kein autoritativer Worker-Claim. Die Control Plane
bleibt alleinige Eigentümerin von `WorkItem.status`. Worker vergeben
keine Leases, Fencing-Tokens oder Zuweisungen an sich selbst. Schwere
Arbeit läuft über Codex oder Symphony.

## Resource Efficiency Standard V1

Statusmeldungen nur bei Blockern, erforderlichen Entscheidungen,
relevanten Qualitätsmängeln oder abgeschlossenen Arbeitspaketen. Keine
Bestätigungsnachrichten und keine doppelten Analysen. Tokensparsam
arbeiten.

## Prüfungen

Die aktuellen Befehle und Voraussetzungen stehen in
[CONTRIBUTING.md](CONTRIBUTING.md). Insbesondere:

```bash
npx --yes markdownlint-cli2@0.24.0
python3 scripts/validate_structure.py
python3 scripts/gitleaks_scan.py
ruff check app tests migrations scripts
pytest
```

Vor dem Merge müssen die CI-Checks `Lint and structure`, `Backend` und
`Image` am aktuellen PR-Head grün sein. Grüne CI am Head ist der
Nachweis. Ein lokal übersprungener Datenbanktest ist keine positive
Testevidenz.

## Sicherheits- und Freigabegrenzen

- Keine Secrets ausgeben, loggen oder committen. Das Repository ist
  öffentlich. Nur fiktive Daten verwenden.
- Kein direkter Push auf `main`, kein Force-Push, kein Admin-Bypass und
  keine Rechteerweiterung.
- Keine Änderung an Symphony-Schutzmaßnahmen oder unsicheren Flags.
- Keine produktiven Deployments, Secrets- oder Ruleset-Änderungen ohne
  ausdrückliche zuständige Freigabe.
- Keine Änderungen an `Accepted`-ADRs oder geltenden Gates ohne das
  bestehende Entscheidungsverfahren.
- Keine zweite Assignment Authority oder zweite Statusschreibinstanz.
- Pull Requests merged nur Aline nach grüner CI am aktuellen Head.
- Bei blockierten Tests, unklarer Autorität oder Konflikten: stoppen,
  den Befund dokumentieren und keine grüne Abnahme behaupten.

## Definition of Done

Ein Ergebnis ist erst abnahmefähig, wenn der Pull Request die vereinbarten
Akzeptanzkriterien erfüllt, die relevanten Tests belegt sind und die drei
erforderlichen CI-Checks am aktuellen Head grün sind. Das erhöht nicht die
in ADR-0004 festgelegte GitHub-Approval-Zahl von 0. Merge und Deployment
sind nicht Teil der automatischen Abnahme.

## Code Review Rules (CRG-001A)

Diese drei Prüfschwerpunkte gelten für Codex-Code-Reviews. Findings sollen
einen konkreten Pfad, die betroffene Änderung, das Risiko und eine sichere
Korrekturmöglichkeit nennen. Ein Review-Kommentar ist keine GitHub-Approval
und kein Merge- oder Deploymentrecht.

### Autoritativer Zustand und Zuweisungen

Bei Änderungen an WorkItem-, Scheduler-, Claim-, Lease- oder
Fencing-Verträgen prüfen, ob eine zweite Assignment Authority,
ein zweiter Statusschreiber oder eine Selbstzuweisung eingeführt würde.
Solche Änderungen verletzen ADR-0003; die bestehende eindeutige
Autorität und Lebenszyklusgrenzen müssen erhalten bleiben.

### Schnittstellen- und Datenvertrags-Kompatibilität

Bei Änderungen an `api/openapi.yaml`, Authentisierung, Identitäts-,
Lifecycle- oder versionierten Schemas auf inkompatible Feldänderungen,
entfallene Fehlerfälle und stillschweigende Formatänderungen prüfen.
Bestehende Verträge erhalten oder Migration und gesonderte
Freigabe nachweisen; ein erfolgreicher Einzeltest allein genügt nicht.

### Privilegien, Evidenz und Merge-Grenzen

Bei GitHub Actions, Secrets, Berechtigungen, Produktiv-APIs und
Release-Pfaden prüfen, ob neue Schreibrechte, Secret-Zugriffe,
Bypasses oder ungeprüfte Deployment-Auslöser entstehen. Auf aktuelle
Head-SHA, unabhängige Reviewer-Identität, echte CI-Nachweise und
fehlende offene Befunde achten. Synthetische oder selbst gemeldete
Reviews niemals als formelle Freigabe, Merge- oder Deploymentrecht
interpretieren.


## Company-wide governance — Git-based, no Notion

Follow the current binding company-wide rules in [`tiktokagentur-art/gmv-governance`](https://github.com/tiktokagentur-art/gmv-governance), especially `GOVERNANCE.md`, `RULES.md`, `DECISIONS.md`, and `AGENTS.md`.

GMVGANG works Git-based and without Notion. Notion is not an operational workspace, SSOT, source of truth, governance store, documentation destination, or required integration. Do not request, create, update, or recommend Notion pages/databases for GMVGANG work. Older Notion-based instructions and links are historical only and are superseded by GOV-D-005 / GOV-008. If a current task or source file still requires Notion, flag and reconcile that source against the central governance decision; do not silently revive the old workflow.
