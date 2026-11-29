# Notion-Exit: Abnahme und kontrollierte Umstellung (GMV-KNW-0005, #85)

- Status: vorgeschlagen (Entwurf, keine Abnahme erteilt)
- Bezug: #85; abhängig von #81, #82, #83, #84; verknüpft mit #77 und #80
- Master-Spezifikation: Draft-PR #89, Abschnitt 7

## 0. Feste Regel

**Umstellung (Cutover) und Abschaltung von Notion erfolgen nur nach
ausdrücklichem, dokumentiertem Go des CEO.** Ein Go für die Umstellung ist
kein Go für die Abschaltung; beide werden getrennt erteilt. Kein Punkt
dieser Checkliste, keine grüne Prüfung und kein Agent ersetzt dieses Go.
Bis dahin wird in Notion nichts geändert, verschoben, archiviert oder
gelöscht.

Die Zahl 14 bei Abteilungen ersetzt die veraltete Zwölf aus #82 und #85.
Die zwölf früheren Notion-CEO-Beschlüsse (A2) sind davon nicht betroffen.

`UNKNOWN` zählt nicht als bestanden. `VERIFIED_DOCUMENTED` nur nach echter
Ausführung und Readback.

## 1. Abhängigkeiten (Eingangstore)

| Tor | Issue | Inhalt | Verantwortlich | Stand |
| --- | --- | --- | --- | --- |
| E1 | #81 | Inventur, nur lesend, mit Zugriffsgrenzen und Befundliste | Technik (Codex-Lauf), Prüfung unabhängig | **blockiert**: wartet auf gültigen Lesezugang (Token) des CEO |
| E2 | #82 | Zielstruktur, 14 Abteilungsvorlagen | Steuerung Notion-Exit | Entwurf liegt vor, Fachabnahmen offen |
| E3 | #83 | Umzugsplan: ID-Mapping, verschlüsseltes Backup mit Manifest, Rückweg | Technik, Prüfung unabhängig | in Arbeit |
| E4 | #84 | Übergangsdesign Qualitätsautomation, Qualitätsprüfung nach Umzug | Steuerung, Prüfung unabhängig | Entwurf liegt vor |
| E5 | – | Private Zielablage (Knowledge-Repository, Register, Objektspeicher) gesondert freigegeben | CEO | offen |

Ohne E1 und E3 ist keine der folgenden Prüfungen bestehbar.

## 2. Abnahmematrix

| Nr. | Kriterium | Ziel | Nachweis | Ergebnis |
| --- | --- | --- | --- | --- |
| A1 | OS-Entscheidungen OS-D001 bis OS-D010 auf Anforderungen, Tests und Evidence rückverfolgbar | 10/10 | [PLATZHALTER] | UNKNOWN |
| A2 | Zwölf frühere Notion-CEO-Beschlüsse als historischer Nachweis erhalten | 12/12 | [PLATZHALTER] | UNKNOWN |
| A3 | Abteilungszentralen nach Vorlage geprüft, Pflichtmetadaten und Links gültig | 14/14 | [PLATZHALTER] | UNKNOWN |
| A4 | Inventarisierte Pflichtquellen klassifiziert und abgeglichen (im dokumentierten Zugriffsscope) | 100 % | [PLATZHALTER] | UNKNOWN |
| A5 | Owner für aktive Stammdokumente | 100 % | [PLATZHALTER] | UNKNOWN |
| A6 | Gültige Pflichtlinks | 100 % | [PLATZHALTER] | UNKNOWN |
| A7 | Unaufgelöste kritische Konflikte | 0 | [PLATZHALTER] | UNKNOWN |
| A8 | Zugriffskontrolle: Negativtests bestanden, keine Rechteausweitung | 0 Fehler | [PLATZHALTER] | UNKNOWN |
| A9 | Wiederherstellung aus Backup getestet (Restore-Probe) | bestanden | [PLATZHALTER] | UNKNOWN |
| A10 | Rückweg (Cutover-Rollback) getestet | bestanden | [PLATZHALTER] | UNKNOWN |
| A11 | Qualitätsprüfung nach Umzug (siehe [post-migration-quality-check.md](post-migration-quality-check.md)) | PASS | [PLATZHALTER] | UNKNOWN |
| A12 | Prüf- und Berichtsläufe (stündlich, täglicher Brief, wöchentliche KPIs) gegen echte Run-Evidence | nachgewiesen | [PLATZHALTER] | UNKNOWN |
| A13 | Unabhängige Prüfung der Matrix | abgezeichnet | [PLATZHALTER] | UNKNOWN |
| A14 | Fachabnahmen der Abteilungsleitungen | 14/14 | [PLATZHALTER] | UNKNOWN |
| A15 | RACI, Onboarding, Betriebs- und Rollback-Dokumentation | vorhanden | [PLATZHALTER] | UNKNOWN |

## 3. Testbetrieb (Schattenbetrieb)

Voraussetzung: A1 bis A11 bestanden, Freigabe des Testbetriebs dokumentiert.

- [ ] Dauer festgelegt: [PLATZHALTER] Arbeitstage.
- [ ] Notion bleibt führend und unverändert; das Ziel wird nur gelesen und geprüft.
- [ ] Ausgewählte Rollen arbeiten lesend im Ziel; Abweichungen werden als Befund erfasst.
- [ ] Agentenabruf aus dem Ziel getestet (abgerufener Text gilt als nicht vertrauenswürdig, nicht als Berechtigung).
- [ ] Links, Dokumenthistorie, Suche und Rechte im Ziel geprüft.
- [ ] Restore- und Rollback-Probe während des Testbetriebs wiederholt.
- [ ] Täglicher Abgleich Quelle ↔ Ziel; Delta dokumentiert.
- [ ] Abschlussbericht Testbetrieb mit offenen Befunden und Empfehlung.

## 4. Kontrollierte Umstellung (nur nach CEO-Go)

- [ ] **Ausdrückliches CEO-Go für die Umstellung liegt dokumentiert vor** (Datum, Wortlaut, Quelle).
- [ ] Umstellungsfenster und Verantwortliche festgelegt.
- [ ] Schreibstopp in Notion angekündigt und umgesetzt (Legacy-Writes eingefroren).
- [ ] Finales Delta abgeglichen und migriert; Readback durch unabhängige Prüfung.
- [ ] Autorität einmalig umgeschaltet; Startseite und Verweise zeigen auf das Ziel.
- [ ] Rückweg bereit und Abbruchkriterien bekannt: [PLATZHALTER].
- [ ] Nachkontrolle nach [PLATZHALTER] Tagen dokumentiert.

## 5. Abschaltung von Notion (nur nach gesondertem CEO-Go)

- [ ] Notion bleibt nach der Umstellung lesend erreichbar, bis zur Abschaltung.
- [ ] Aufbewahrungsfrist und Archivform festgelegt: [PLATZHALTER].
- [ ] Bestehende Notion-Automation (siehe #84) zusammen mit der Umstellung beendet, nicht vorher.
- [ ] **Ausdrückliches, gesondertes CEO-Go für die Abschaltung liegt dokumentiert vor.**
- [ ] Endgültige Löschungen nur mit CEO-Freigabe.

## 6. Rollen

| Rolle | Aufgabe |
| --- | --- |
| CEO | Go für Testbetrieb-Ende, Umstellung und Abschaltung |
| Chief of Staff | Gesamtkoordination, Archivfreigaben |
| Steuerung Notion-Exit | Checklisten führen, Abteilungen zusammenhalten |
| Technik | Inventur-, Mapping- und Migrationsläufe |
| Unabhängige Prüfung (Information Security & Audit) | Readback, Abzeichnung der Matrix |
| Abteilungsleitungen | Fachabnahme der eigenen Abteilungszentrale |

## 7. Abnahme-/Ergebnisfeld

- **Ausführungsnachweis:** ausstehend
- **Prüfnachweis:** ausstehend
- **Abnahme:** ausstehend
- **CEO-Go Umstellung:** ausstehend
- **CEO-Go Abschaltung:** ausstehend
