# Qualitätsprüfung nach dem Umzug (Ergänzung zu #84)

- Status: vorgeschlagen (Entwurf)
- Bezug: Ergänzung zu #84, Eingang für #85; Quellen: Inventur #81, Umzugsplan #83

Issue #84 beschreibt das Übergangsdesign der Qualitätsautomation. Der Programmplan
vom 29.11.2026 sieht zusätzlich eine Qualitätsprüfung nach dem Umzug vor.
Diese Checkliste gilt je Migrationslauf (Pilot und Hauptumzug) und wird von
zwei Stellen geprüft: Steuerung Notion-Exit und unabhängige Prüfung
(Information Security & Audit).
`UNKNOWN` zählt nicht als bestanden.

## Prüfprotokoll

| Feld | Wert |
| --- | --- |
| Migrationslauf | [PLATZHALTER] |
| Inventurstand (#81) | [PLATZHALTER: Version/Datum] |
| Mapping-Stand (#83) | [PLATZHALTER: Version/Datum] |
| Prüfung durch | [PLATZHALTER: Rolle] |
| Unabhängige Prüfung durch | Information Security & Audit |
| Datum | JJJJ-MM-TT |

## 1. Vollständigkeit gegen Inventur

- [ ] Jedes Objekt der Inventur #81 ist migriert oder als begründete Nicht-Migration markiert (100 %).
- [ ] Anzahl Seiten, Datenbanken, Einträge und Anhänge Quelle = Ziel (je Typ dokumentiert).
- [ ] Unterseiten und Datenbankrelationen vollständig aufgelöst.
- [ ] Anhänge mit Prüfsumme gegen Manifest (#83) verglichen.
- [ ] Zugriffsgrenzen der Inventur ausdrücklich ausgewiesen; nicht erreichbare Objekte als `UNKNOWN` geführt.

## 2. Eigentümer

- [ ] Jedes aktive Stammdokument hat einen Owner (100 %).
- [ ] Jeder Owner existiert im zentralen Mitarbeiterregister (VE-ID gültig, nicht gesperrt).
- [ ] 14 Abteilungszentralen (14/14) haben eine eingetragene Leitung.

## 3. Dubletten

- [ ] Keine doppelte Dokument-ID.
- [ ] Keine inhaltsgleichen Dokumente an zwei Orten ohne dokumentierte Zusammenführung.
- [ ] Profile und SOPs nur zentral; Abteilungen verweisen nur.
- [ ] Alte Master-Stände nur im Archiv.

## 4. Links und IDs

- [ ] Alle internen Pflichtlinks auflösbar (100 %).
- [ ] Jede Quell-ID ist im ID-Mapping (#83) genau einem Ziel oder einer Nicht-Migration zugeordnet.
- [ ] Verweise auf Notion-URLs in Zieldokumenten ersetzt oder als Herkunft in `sources` markiert.
- [ ] Referenzen auf Entscheidungen (#80) und Issues gültig.

## 5. Rechte und Vertraulichkeit

- [ ] Zielablage entspricht der vorgesehenen Vertraulichkeit (privates Repository, privater Objektspeicher).
- [ ] Kein internes Dokument, keine Personenangabe, keine Kundendaten im öffentlichen Repository.
- [ ] Zugriffsrechte im Ziel nicht weiter als in der Quelle; Abweichungen begründet und freigegeben.
- [ ] Negativtest: unberechtigte Rolle kann vertrauliche Dokumente nicht lesen.

## 6. Keine Secrets

- [ ] Secret-Scan (gitleaks oder gleichwertig) auf dem Ziel ohne Fund.
- [ ] Keine Tokens, Passwörter, Schlüssel oder Verbindungszeichenfolgen in migrierten Inhalten oder Anhängen.
- [ ] Gefundene Secrets: nicht migrieren, an Information Security melden, Rotation veranlassen.

## 7. Inhalt und Lesbarkeit

- [ ] Stichprobe je Bereich: Inhalt Quelle = Ziel (Readback durch unabhängige Prüfung).
- [ ] Metadatenblock vollständig (Pflichtfelder laut [information-architecture.md](information-architecture.md)).
- [ ] Tabellen, Listen und Formatierungen ohne Verlust umgewandelt.

## Ergebnis

| Ergebnis | Bedeutung |
| --- | --- |
| PASS | alle Punkte erfüllt, mit Nachweis |
| FAIL | mindestens ein Punkt nicht erfüllt; Befund mit Owner und Frist |
| UNKNOWN | Punkt nicht prüfbar; gilt als nicht bestanden |

Kritische Befunde sind Cutover-Blocker in [acceptance-checklist.md](acceptance-checklist.md).
