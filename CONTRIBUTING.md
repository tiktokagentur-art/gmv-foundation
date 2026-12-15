# Mitwirken

Regeln für Änderungen an diesem Repository. Was GitHub technisch durchsetzt,
dokumentiert [ADR-0004](docs/adr/0004-branch-protection-codeowners.md).
Die inhaltlichen Prüfregeln stehen in der [Review-Policy](docs/REVIEW-POLICY.md).

## Sprache

Dokumentation ist Deutsch. Dateinamen, Workflow-Namen und Bezeichner im Code sind
Englisch. Architekturbegriffe bleiben in der englischen Form, wenn sie ein
Bezeichner sind: `WorkItem`, `Assignment Authority`, `Claim`, `Lease`, `Fencing`.

## Kein direkter Push auf main

`main` nimmt keine direkten Pushes an, auch keine Force-Pushes.

Jede Änderung ist ein Pull Request gegen `main`. Das gilt für Dokumentation,
ADRs, CI und Anwendungscode. Es gibt keine Ausnahme für Administratoren.

## Pull Request und Merge-Voraussetzungen

Ein Pull Request gegen `main` braucht grundsätzlich keine Approval-Zahl größer 0.
Die separate Ruleset-Sonderbedingung für nicht zugeordnete Änderungen bleibt
aktiv; sie ist keine allgemeine unabhängige Reviewer-Pflicht.
Merge-Voraussetzung sind die drei erforderlichen, aktuellen Checks
(`Lint and structure`, `Backend`, `Image`), jeweils grün gegen den
aktuellen Head ([ADR-0004](docs/adr/0004-branch-protection-codeowners.md)).

Eine inhaltliche Selbstprüfung bleibt erforderlich. Sie prüft insbesondere:

- Erfüllt der Diff die Akzeptanzkriterien?
- Passen Änderung und Tests zu Accepted-ADRs und Architektur?
- Werden Proposed-Entscheidungen fälschlich als beschlossen behandelt?
- Enthält der Diff Secrets, Echtdaten oder interne Betriebsdetails?
- Sind relevante Fehlerfälle und Einschränkungen dokumentiert?

Unabhängige Reviews sind keine Standardanforderung. Sie dürfen nur nach den
eng begrenzten Ausnahmen der [Review-Policy](docs/REVIEW-POLICY.md) verlangt
werden. Historische Tickets und Kommentare sind keine ausreichende Grundlage.

Kleine, abgegrenzte Pull Requests. Eine Entscheidung pro ADR-Änderung.

## Architekturentscheidungen

Eine Entscheidung, die Architektur, Sicherheit, Daten, Identität oder Betrieb
festlegt, ist ein ADR unter `docs/adr/`. Vorlage:
[docs/adr/template.md](docs/adr/template.md). Ablauf:
[docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Sicherheit im Diff

Das Repository ist öffentlich (CEO-Entscheidung vom 10.11.2026,
[ADR-0013](docs/adr/0013-repository-visibility-public.md)). Der Diff darf keine
Secrets, Schlüssel, Verbindungszeichenfolgen, Tokens oder internen
Betriebsdetails enthalten. Beispiele und Fixtures ebenso wenig.
Details: [SECURITY.md](SECURITY.md).

## Prüfung vor dem Pull Request

Lokal, im Repository-Root:

```bash
npx --yes markdownlint-cli2@0.24.0
python3 scripts/validate_structure.py
python3 scripts/gitleaks_scan.py
python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements-dev.txt
python -m pip install --no-deps --no-build-isolation -e .
ruff check app tests migrations scripts
pytest
```

Dieselbe Prüfung läuft in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
Ein übersprungener Datenbanktest in CI ist ein Fehler.

## Durchsetzung in GitHub

Die Regeln oben gelten als Arbeitsregel. Was GitHub technisch durchsetzt,
dokumentiert [ADR-0004](docs/adr/0004-branch-protection-codeowners.md):
Schutz von `main`, erforderliche Checks, 0 Approvals, kein direkter Push
und kein Force-Push. CODEOWNERS hat keine aktiven Owner.

Diese Datei ändert keine Repository-Einstellungen.
