# GMV Foundation

Technisches Fundament für GMV, Greenfield V1.

Dieses Repository ist der Neuaufbau. Legacy-Repositories sind historische Referenz.
Es wird kein Legacy-Code importiert.

**Leitsatz:** Build first. Verify everything. Scale after proof.

Das Repository ist öffentlich (CEO-Entscheidung vom 10.11.2026,
[ADR-0013](docs/adr/0013-repository-visibility-public.md)). Keine Secrets, keine
Verbindungsdaten, keine internen Betriebsdetails. Regeln: [SECURITY.md](SECURITY.md).

## Einstieg

- [GMVGANG Governance](https://github.com/tiktokagentur-art/gmv-governance) – verbindliche Unternehmensregeln und Entscheidungsbefugnisse
- [GMVGANG Operations](https://github.com/tiktokagentur-art/gmv-operations) – operative Workflows und gemeinsame Arbeitsanweisungen
- [GMVGANG Standards](https://github.com/tiktokagentur-art/gmv-standards) – technische und organisatorische Standards
- [GMVGANG Privacy](https://github.com/tiktokagentur-art/gmv-privacy) – Datenschutzprogramm

## Developer Handbook

[GMVGANG Developer Handbook](docs/developer/README.md): zentraler Einstieg,
Factory-Katalog, technische Vorlagen und dokumentierte PR-Prüfungen.
Die Inhalte bleiben als Markdown im Repository; keine separate Website.

## Stand

Diese Baseline enthält Architektur, Governance, Sicherheitsregeln, versionierte
Entscheidungen und ein Anwendungsskelett. In `staging` des Railway-Projekts
GMV-V3 laufen die Dienste `backend` und Postgres (Railway-Readback am
10.11.2026, Europe/Berlin). Dieses Repository legt keine Datenbank an und
ändert Railway nicht selbst.

| Work Package | Inhalt |
| --- | --- |
| GF-001 | Repository-Struktur, Beitragsregeln, CI |
| GF-003 | Architektur, Governance, Sicherheit, ADRs |
| GF-005 | Daten- und API-Verträge, Identitätsmodell |
| GF-006 | Skelett: FastAPI, Health, Readiness, Alembic, Image |
| GF-007 | Request-ID, JSON-Logs mit Access-Zeile, Schwärzung, gitleaks in CI |
| GF-008 | Workload-Authentisierung: API-Key je Identität |

Menschen-Authentisierung (OIDC-IdP mit MFA) ist zurückgestellt und braucht die
Freigabe der Geschäftsführung.

## Schichten

| Schicht | Verantwortung |
| --- | --- |
| Foundation | Architektur, Governance, Sicherheitsregeln, Daten- und API-Verträge, Identitätsmodell, versionierte Entscheidungen |
| Infrastructure | Railway-Dienste, PostgreSQL direkt auf Railway, Backups, Secrets, Deployments, Monitoring, Wiederherstellung |
| Control Plane | WorkItems, genau eine Assignment Authority, Worker-Registrierung, AuthN/AuthZ, Claims, Leases, Fencing, Status, Audit-Trail |
| Worker Runtime | Identitätsgebundene Ausführung, Heartbeats, Abgabe von Ergebnis und Fehler |
| Software Factory | Änderungen, Tests, CI, Pull Requests und gesteuerte Releases |

Je Zustandsdomäne gibt es genau eine autoritative Instanz. Die Foundation definiert
die Verträge. Die Infrastructure implementiert sie und weist sie durch Tests nach.

Die Landkarte steht in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Verbindlich ist nur, was ein ADR mit Status `Accepted` sagt.
[docs/GOVERNANCE.md](docs/GOVERNANCE.md) beschreibt, wie Entscheidungen entstehen.

## Entscheidungen

Der Index liegt unter [docs/adr/README.md](docs/adr/README.md).

Gültig:

- [ADR-0001](docs/adr/0001-postgresql-on-railway.md) PostgreSQL auf Railway, entschieden am 09.11.2026
- [ADR-0002](docs/adr/0002-python-fastapi.md) Python / FastAPI, entschieden am 09.11.2026
- [ADR-0003](docs/adr/0003-single-assignment-authority.md) eine Assignment Authority, ein Zustandseigentümer je Domäne
- [ADR-0004](docs/adr/0004-branch-protection-codeowners.md) Branch Protection für `main`, entschieden am 10.11.2026
- [ADR-0005](docs/adr/0005-railway-environments.md) Railway-Projekt GMV-V3, Umgebung staging, entschieden am 10.11.2026
- [ADR-0008](docs/adr/0008-auth-standard.md) Workload-Authentisierung mit API-Keys, entschieden am 10.11.2026
- [ADR-0012](docs/adr/0012-hosting-region-usa.md) Hosting-Region USA, Railway `sfo`, entschieden am 09.11.2026
- [ADR-0013](docs/adr/0013-repository-visibility-public.md) Repository-Sichtbarkeit public, entschieden am 10.11.2026
- [ADR-0014](docs/adr/0014-github-moderator-trust-boundary.md) GitHub Moderator V1, Betriebsmodi und Credential-Isolation, entschieden am 10.11.2026

Offene Punkte stehen im [ADR-Index](docs/adr/README.md).

## Aktueller Betriebsrahmen

Die operative Arbeit von GMVGANG ist nicht von Aline oder Codex abhängig.
Frühere Symphony-/Codex-Pilotbeschreibungen und Agentenzuweisungen sind historische
Dokumentation, keine aktuelle Betriebsanweisung oder Zuweisungsautorität.
Verbindliche Unternehmensregeln stehen im [Governance-Repository](https://github.com/tiktokagentur-art/gmv-governance).

**Historischer Symphony-Pilot (nicht aktiv).** Issue [#74](https://github.com/tiktokagentur-art/gmv-foundation/issues/74) zum möglichen Symphony-Orchestrierungsprinzip wurde am 05.12.2026 geschlossen. Der Pilot-/Architekturtext in [docs/SYMPHONY-GITHUB-V1.md](docs/SYMPHONY-GITHUB-V1.md) und PR #66 ist historische Dokumentation, keine aktuelle Betriebsanweisung. Gemäß der späteren verbindlichen No-Ticket-Regel bleibt Symphony pausiert; eine Wiederaufnahme benötigt eine neue ausdrückliche CEO-Autorisierung. Aus diesem historischen Eintrag dürfen weder eine aktive Aline-/Codex-/Symphony-Rolle noch eine Zuweisungs-, Dispatch-, Reviewer- oder Handoff-Berechtigung abgeleitet werden. Maßgeblich sind die aktuellen [AGENTS.md](AGENTS.md), GMV-STD-001 und die jeweils aktuellen CEO-Entscheidungen.

## Struktur

```text
app/                         FastAPI, Health, Readiness, Workload-Credentials
api/openapi.yaml             OpenAPI 3.1, Nachweis als Workload-API-Key
migrations/                  schema_meta und credentials
tests/                       health, ready, Migration, Vertrag gegen den Lebenszyklus
scripts/validate_structure.py
docs/ARCHITECTURE.md
docs/GOVERNANCE.md
docs/adr/                    ADR-Vorlage, Index, Entscheidungen
.github/workflows/ci.yml     Markdown, Struktur, gitleaks, Ruff, Pytest, Image
Dockerfile                   non-root, Healthcheck auf /health
.env.example                 Platzhalter, wird nicht gelesen
```

## Skelett

Konfiguration kommt nur aus der Prozessumgebung. `.env.example` enthält
Platzhalter und wird von der Anwendung nicht gelesen.

```bash
python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements-dev.txt
python -m pip install --no-deps --no-build-isolation -e .
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

`requirements.txt` ist das Laufzeit-Lock mit Hashes und wird im Image
installiert. `requirements-dev.txt` bindet die Entwicklungswerkzeuge an
dieselben Laufzeitversionen und wird lokal sowie in CI installiert.

`GET /health` prüft den Prozess und öffnet keine Datenbank.
`GET /ready` prüft die Verbindung und antwortet bei Fehler mit 503.

Startbefehl für Railway, Port aus der Umgebung, identisch zum `CMD` im Image:

```bash
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Das Image läuft als Benutzer `app` (uid 10001). Ein Staging-Deploy existiert
(siehe Stand oben). `DATABASE_URL` wird nicht ins Repository geschrieben.

## CI

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) lintet Markdown, prüft die
Struktur, scannt die Git-Historie mit gepinntem gitleaks, führt Ruff und Pytest
gegen PostgreSQL 18 aus und baut das Image.
Die Jobs heißen `lint-and-structure`, `backend` und `image`.

Die erforderlichen Checks und der übrige Ruleset-Ist-Stand stehen in
[ADR-0004](docs/adr/0004-branch-protection-codeowners.md). Dieses Dokument
ändert keine Repository-Einstellung.

## Mitwirken

Regeln für Branches und Pull Requests: [CONTRIBUTING.md](CONTRIBUTING.md).

Änderungen an `main` nur per Pull Request. Merge-Voraussetzung sind die
erforderlichen, grünen CI-Checks. Es gelten 0 Approvals, siehe
[CONTRIBUTING.md](CONTRIBUTING.md).
