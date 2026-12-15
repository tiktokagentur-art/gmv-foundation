# ADR-0016: Review-Policy und Ausschluss veralteter Agentenrollen

- Status: Accepted
- Datum: 2026-12-15
- Entscheider: CEO

## Kontext

In neuen und bestehenden GitHub-Tickets wurden wiederholt pauschale
Anforderungen nach unabhängigen Reviews ergänzt. Die Anforderungen wurden
teilweise aus historischen Issues, PRs, Kommentaren, Agentenprompts und
Vorlagen übernommen, obwohl keine aktuelle verbindliche Grundlage für den
jeweiligen Auftrag benannt war.

Zusätzlich enthielten Arbeitsanweisungen und Governance-Dokumente
Rollenzuweisungen an Aline und Codex, obwohl GMVGANG nach aktueller
CEO-Entscheidung ohne diese Rollen arbeitet.

## Entscheidung

Entschieden. Unabhängige Reviews sind keine allgemeine Pflicht. Die
Standardqualitätssicherung besteht aus auftragsbezogener Selbstprüfung,
konkreten Akzeptanzkriterien, passenden automatisierten Tests und den
verbindlichen CI-Checks. Für dieses Repository bleiben gemäß ADR-0004
0 GitHub-Approvals erforderlich.

Eine unabhängige Prüfung darf nur verlangt werden, wenn eine aktuelle
ausdrückliche CEO-Entscheidung, ein einschlägiges Accepted-ADR oder eine
konkret anwendbare gesetzliche, regulatorische oder vertragliche Pflicht
benannt und verlinkt wird. Eine solche Prüfung ist nur dann Merge-Gate,
wenn die verbindliche Grundlage dies ausdrücklich festlegt.

Historische Tickets, Kommentare, alte Vorlagen, Proposed-ADRs und
Agentenausgaben sind keine eigenständige Regelquelle. Zusätzliche
Review-Pflichten dürfen daraus nicht in neue Aufgaben kopiert werden.
Standardvorlagen enthalten keine Pflichtfelder für unabhängige Reviews,
Reviewer-Identitäten oder externe Abnahmen.

GMVGANG arbeitet nach aktueller CEO-Entscheidung ohne Aline und Codex.
Diesen Rollen werden keine Aufgaben, Prüfungen, Freigaben oder Merge-
Zuständigkeiten zugewiesen. Historische Rollenzuweisungen sind nicht mehr
als aktuelle Betriebsanweisung zu verwenden.

Die verbindliche Ausführung steht in [../REVIEW-POLICY.md](../REVIEW-POLICY.md).
[../AGENTS.md](../../AGENTS.md), [../CONTRIBUTING.md](../../CONTRIBUTING.md)
und [GOVERNANCE.md](../GOVERNANCE.md) müssen dieser Entscheidung entsprechen.

## Konsequenzen

- Neue Tickets und PRs dürfen keine unbegründete unabhängige Review-Pflicht enthalten.
- Agenten müssen jede zusätzliche Prüfpflicht mit einer konkreten verbindlichen
  Quelle und deren Anwendungsbereich belegen.
- Bei fehlender Grundlage wird die Review-Pflicht weggelassen; bei Konflikten
  wird die Klärung dokumentiert.
- Alte Tickets werden bei ihrer nächsten Bearbeitung korrigiert, nicht pauschal
  geschlossen.
- Historische ADR- und Tickettexte bleiben als Historie lesbar, begründen aber
  keine aktuellen Rollen oder zusätzlichen Review-Gates.

## Alternativen

Eine pauschale unabhängige Review-Pflicht wurde verworfen, weil sie unnötige
Wartezeiten und künstliche Prüfschritte erzeugt und der aktuellen
CEO-Entscheidung widerspricht.

## Bezug

- [ADR-0004](0004-branch-protection-codeowners.md)
- [ADR-0015](0015-aline-l1-testmandate.md)
- [../REVIEW-POLICY.md](../REVIEW-POLICY.md)
- [../AGENTS.md](../../AGENTS.md)
