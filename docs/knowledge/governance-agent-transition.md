# Knowledge Governance Agent V1: Übergangsdesign (GMV-KNW-0004, #84)

- Status: vorgeschlagen (Entwurf, keine technische Aktivierung)
- Bezug: #84; abhängig von #81, #82; verknüpft mit #77 und #80
- Master-Spezifikation: Draft-PR #89

## 1. Auftrag laut Issue

Issue #84 verlangt ein **Übergangsdesign** für die Qualitätsautomation:

- Die bestehende Notion-Qualitätsautomation (stündlicher Aufräumagent)
  bleibt während des Übergangs **unverändert**.
- Nachfolgeprüfungen gegen die kanonischen Git- und Registerquellen werden
  spezifiziert: Prüfregeln, Nachweise, Konflikteskalation, stündliche
  Prüfläufe, täglicher Management-Brief, wöchentliche KPIs.
- Kein zweiter aktiver Agent, keine neue geplante Aufgabe, kein Live-Sync,
  keine Umkonfiguration bestehender Automationen.

Dieses Dokument liefert das Design. Es aktiviert nichts.

## 2. Bestandsaufnahme der bestehenden Automation

| Prüfpunkt | Ergebnis | Nachweis |
| --- | --- | --- |
| Konfiguration des stündlichen Notion-Aufräumagenten gelesen | ausstehend | [PLATZHALTER] |
| Laufbelege der letzten Läufe gesichtet | ausstehend | [PLATZHALTER] |
| Doppelplanung ausgeschlossen (keine zweite Automation) | ausstehend | [PLATZHALTER] |

Die Bestandsaufnahme ist lesend und setzt einen gültigen Lesezugang voraus
(siehe #81). Bis dahin: `UNKNOWN`.

## 3. Lesende Prüfregeln

Jede Regel arbeitet nur lesend, auf neuen oder geänderten Dokumenten.

| ID | Regel | Befund wenn | Schwere |
| --- | --- | --- | --- |
| KGA-R01 | Veraltete Angaben | `version`/Prüfdatum älter als festgelegte Frist [PLATZHALTER] | mittel |
| KGA-R02 | Dubletten | gleicher Inhalt oder gleiche `id` an zwei Orten; kopiertes Profil oder SOP | hoch |
| KGA-R03 | Widersprüchliche Entscheidungen | Dokument widerspricht Eintrag im Entscheidungsregister (#80) | kritisch |
| KGA-R04 | Fehlender Owner | `owner` leer, `UNKNOWN` oder Rolle nicht im Register | hoch |
| KGA-R05 | Fehlender Nachweis | `sources` oder `acceptance.evidence` leer | mittel |
| KGA-R06 | Defekte Links | interner Link oder Referenz-ID nicht auflösbar | mittel |
| KGA-R07 | Vertraulichkeit | personenbezogene oder interne Daten in öffentlichem Ziel; Secret-Muster | kritisch |

Negativfälle (müssen einen Befund erzeugen): leerer Metadatenblock, doppelte
`id`, Link auf gelöschtes Dokument, Owner ohne Registereintrag, Entscheidung
mit abweichendem Status, synthetisches Secret-Muster. Getestet wird nur mit
synthetischen Fixtures.

## 4. Berichtsschema

### Stündlicher Prüflauf

| Feld | Inhalt |
| --- | --- |
| `run_id` | eindeutige Lauf-ID |
| `started_at` / `finished_at` | Zeitstempel mit Zeitzone |
| `scope` | geprüfte Dokumente (Anzahl, Quelle) |
| `findings` | Liste mit Regel-ID, Dokument-ID, Schwere, Owner, Frist, Beleg |
| `result` | `PASS`, `FAIL` oder `UNKNOWN` (bei Fehler oder Zugriffsverlust) |

### Täglicher Brief an die Chief of Staff

Neue, offene und geschlossene Befunde je Schwere; kritische Befunde mit
Owner und Frist; Läufe mit `UNKNOWN`.

### Wöchentliche KPI-Auswertung

Anteil Dokumente mit Owner, Anteil gültiger Pflichtlinks, offene kritische
Konflikte, mittlere Zeit bis Befundabschluss, Anzahl Läufe mit `UNKNOWN`.
Kennzahlenformat nach [docs/governance/kpi.md](../governance/kpi.md).

## 5. Befundlebenszyklus

Jeder Befund erhält Owner, Frist und Beleg. Status:
`offen` → `in_bearbeitung` → `behoben` → `verifiziert`. Abschluss nur mit
Beleg. Befunde sind keine Tickets und kein zweites Register; der
Arbeitsauftrag läuft über das bestehende Issue-System.

## 6. Eskalation

| Schwere | Eskalation |
| --- | --- |
| kritisch | sofort an Chief of Staff; Cutover-Blocker in [acceptance-checklist.md](acceptance-checklist.md) |
| hoch | im täglichen Brief, Frist [PLATZHALTER] |
| mittel | im wöchentlichen KPI-Review |

Widersprüchliche CEO- oder Governance-Beschlüsse werden ausschließlich
eskaliert, nie automatisch aufgelöst.

## 7. Korrektur-Pilot (nur Design)

Automatische Korrekturen sind ausgeschlossen, bis eine gesonderte
technische Aktivierungsfreigabe vorliegt. Danach gilt für einen Pilot:

- nur rollen- und scopegebundene Routineänderungen
- idempotent, mit erwarteter Version, Audit-Eintrag je Änderung
- Rate-Limit-Behandlung mit Backoff; bei Rechteverlust, Replay oder
  widersprüchlichem Update **fail-closed**: abbrechen, Befund melden, nichts
  schreiben
- isolierte Tests mit synthetischen Daten vor jeder Aktivierung

## 8. Übergang

1. Bestehende Notion-Automation läuft unverändert weiter.
2. Nachfolgeprüfungen laufen erst nach Freigabe, zunächst lesend im
   Testbetrieb gegen das private Knowledge-Repository (siehe #85).
3. Abschaltung der Notion-Automation nur zusammen mit dem Notion-Cutover
   und nach ausdrücklichem CEO-Go.

## 9. Abnahmekriterien (aus #84)

- [ ] Bestehende Automations-Konfiguration und Laufbelege geprüft; keine Doppelplanung.
- [ ] Lesende Prüfregeln und Negativfälle reproduzierbar getestet.
- [ ] Berichtsschema für stündliche Prüfung, täglichen Brief und wöchentlichen KPI-Review vorhanden.
- [ ] Alle Befunde erhalten Owner, Frist, Beleg und nachvollziehbaren Abschlussstatus.
- [ ] Automatische Korrekturpfade isoliert getestet; produktive Schreibaktivierung bleibt separat genehmigungspflichtig.
- [ ] Rate-Limit, Rechteverlust, Replay und widersprüchliche Updates sicher abgefangen.

Die Qualitätsprüfung nach dem Umzug steht in
[post-migration-quality-check.md](post-migration-quality-check.md).
