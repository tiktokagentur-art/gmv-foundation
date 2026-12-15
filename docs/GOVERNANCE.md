# Governance

Wie Entscheidungen in Greenfield V1 entstehen, gelten und geändert werden.
Personen und Rollen werden nur als zuständig bezeichnet, wenn eine aktuelle
Entscheidung sie ausdrücklich besetzt.

## Was gilt

| Quelle | Wirkung |
| --- | --- |
| Explizite aktuelle CEO-Entscheidung | verbindlich im entschiedenen Umfang |
| ADR mit Status `Accepted` | beschlossen, für nachfolgende Änderungen verbindlich |
| ADR mit Status `Proposed` | festgehaltener Vorschlag, keine Bauvorlage |
| [REVIEW-POLICY.md](REVIEW-POLICY.md), [ARCHITECTURE.md](ARCHITECTURE.md), [../SECURITY.md](../SECURITY.md), [../CONTRIBUTING.md](../CONTRIBUTING.md) | verbindliche Arbeitsregeln im jeweiligen Geltungsbereich |
| README, historische Issues und Kommentare | Einstieg/Kontext, nicht die Entscheidung selbst |

Widerspricht ein Dokument einer aktuellen CEO-Entscheidung oder einem
Accepted-ADR, wird der Widerspruch in einem Pull Request aufgelöst. Historische
Tickets, Agentenprompts und Kommentare dürfen keine neue Regel erzeugen.

## Leitsatz

Build first. Verify everything. Scale after proof.

Eine Regel, die nicht geprüft werden kann, wird nicht um einen Zahlwert ergänzt,
nur damit sie vollständig aussieht. Offene Ziele bleiben `Proposed`.

## Änderungen

Jede Änderung an `main` ist ein Pull Request.

[../CONTRIBUTING.md](../CONTRIBUTING.md) ist die Arbeitsregel:
- kein direkter Push und kein Force-Push auf `main`
- 0 erforderliche Approvals
- Merge erst bei den drei erforderlichen, grünen Checks (ADR-0004)
- keine Ausnahme für Administratoren

[ADR-0004](adr/0004-branch-protection-codeowners.md) dokumentiert den
technischen Schutz von `main`: Repository-Ruleset, erforderliche Checks,
0 Approvals, kein direkter Push und kein Force-Push.

## ADR-Verfahren

Eine Entscheidung über Architektur, Sicherheit, Datenhaltung, Identität,
Betrieb, Release oder Kompatibilität wird ein ADR. Kleine Klarstellungen an
einem bestehenden Dokument brauchen kein ADR, solange sie keine neue Regel einführen.

Ablauf:

1. Vorlage [adr/template.md](adr/template.md) nach `docs/adr/NNNN-kurzer-titel.md` kopieren.
2. Status `Proposed`, solange nicht entschieden ist.
3. Pull Request. Merge-Voraussetzung sind die drei erforderlichen, grünen Checks.
4. Eine Entscheidung setzt den Status auf `Accepted` und nennt Entscheider sowie Umfang.
5. Eine Ersetzung ist ein neues ADR. Das alte wird `Superseded` und verlinkt das neue.
6. Der Index [adr/README.md](adr/README.md) führt jede Nummer.

`scripts/validate_structure.py` prüft Dateinamen, Statuszeile, Pflichtabschnitte
und den ersten Satz der Entscheidung. Die Prüfung ersetzt keine inhaltliche
Sorgfalt und schafft keine zusätzliche Approval-Pflicht.

## Eine Instanz je Domäne

[ADR-0003](adr/0003-single-assignment-authority.md) gilt für jede Umsetzung:
- genau eine autoritative Instanz je Zustandsdomäne
- genau eine Assignment Authority
- die Foundation definiert die Verträge
- die Infrastructure implementiert diese Verträge und testet sie

Ein Pull Request, der für dieselbe Domäne einen zweiten Schreiber einführt,
widerspricht einem Accepted-ADR.

## Review und Rollen

Die verbindliche Regel steht in [REVIEW-POLICY.md](REVIEW-POLICY.md).
Unabhängige Reviews sind keine allgemeine Pflicht. GMVGANG arbeitet nach
aktueller CEO-Entscheidung ohne Aline und Codex. Historische Rollenzuweisungen
und Agentenaussagen begründen keine aktuelle Zuständigkeit.

## Sprache und Öffentlichkeit

Dokumentation ist Deutsch. Dateinamen und technische Bezeichner sind Englisch.
Neue Begriffe werden in [ARCHITECTURE.md](ARCHITECTURE.md) einmal definiert.

Das Repository ist öffentlich (CEO-Entscheidung vom 10.11.2026,
[ADR-0013](adr/0013-repository-visibility-public.md)). Governance-Dokumente nennen
keine privaten Konten, keine internen Hostnamen und keine Zugangswege.
