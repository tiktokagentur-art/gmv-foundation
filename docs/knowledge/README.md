# Knowledge Center: Notion-Exit-Dokumentation

Einstieg in die Spezifikation des Knowledge Centers für den kontrollierten
Notion-Exit (Programm GMVGANG Notion V2, Phase 01). Alle Dokumente sind
**Entwürfe** (Status `vorgeschlagen`). Sie legen keine Infrastruktur an,
ändern nichts in Notion und gewähren keine Rechte.

| Dokument | Issue | Inhalt |
| --- | --- | --- |
| [information-architecture.md](information-architecture.md) | #82 | Vier Kernbereiche, Archiv, Startseite, Metadaten, Datenhoheit, ID-Schutz |
| [templates/department.md](templates/department.md) | #82 | Einheitliche Vorlage für Abteilungszentralen |
| [departments/README.md](departments/README.md) | #82 | Zwölf Abteilungsvorlagen (nur Platzhalter) |
| [governance-agent-transition.md](governance-agent-transition.md) | #84 | Knowledge Governance Agent V1: Übergangsdesign |
| [post-migration-quality-check.md](post-migration-quality-check.md) | #84 (ergänzt) | Qualitätsprüfung nach dem Umzug |
| [acceptance-checklist.md](acceptance-checklist.md) | #85 | Abnahme, Testbetrieb, kontrollierte Umstellung |

## Abhängigkeiten

- #81 Inventur (GMV-KNW-0001): liefert die Quellliste. Wartet auf einen
  gültigen Lesezugang; ohne Inventur bleiben alle Mappings `UNKNOWN`.
- #83 Umzugsplan (GMV-KNW-0003): liefert ID-Mapping, Backup und Rückweg.
- #77 (Traceability) und #80 (Entscheidungs- und Änderungsnachweise).
- Master-Spezifikation: Draft-PR #89, Abschnitt 7.

## Grenzen

- Das Repository ist öffentlich ([ADR-0013](../adr/0013-repository-visibility-public.md)).
  Hier stehen nur Strukturen, Vorlagen und Prüfregeln. Inhalte aus Notion,
  Personenangaben, interne IDs, Kundendaten und Secrets gehören in das
  geplante private Knowledge-Repository, nicht hierher.
- Umstellung und Abschaltung von Notion erfolgen nur nach ausdrücklichem Go
  des CEO (siehe [acceptance-checklist.md](acceptance-checklist.md)).
- Kein zweites Ticket-, Entscheidungs- oder Zustandsregister.
