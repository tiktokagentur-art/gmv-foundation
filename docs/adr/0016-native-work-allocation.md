# ADR-0016: Operative Arbeitsverteilung und native Schutzfunktionen

- Status: Accepted
- Datum: 2026-12-03
- Entscheider: CEO

## Kontext

Eine organisatorische Arbeitszuweisung ist weder eine technische Berechtigung
noch eine Sperre für konkurrierende Schreibvorgänge.

## Entscheidung

Entschieden. Die operative Koordination erfolgt im bestehenden Aufgabensystem.
Eine separate zentrale Zuteilungsinstanz ist kein allgemeines Startkriterium
und wird nicht neu aufgebaut. Jeder veränderbare Zustand hat einen eindeutigen
Eigentümer. Technische Sicherungen gelten pro Ziel und Ausführung.

## Konsequenzen

- Git: eigener Branch je Arbeitseinheit, ein verantwortlicher Writer,
  kollisionssichere Erstanlage, kein Überschreiben und exakte Revision belegen.
- CI: Autorisierung, begrenzte Rechte, Konfliktschutz und Ergebnisnachweis;
  Schreib- und Releaseberechtigung sind separate Entscheidungen.
- Bestehende Schutzfunktionen für Identität, Scope, Exklusivität, Wiederholung,
  Audit und Stop bleiben unverändert, bis gleichwertige Kontrolle am konkreten
  Ziel verifiziert ist. Dokumentänderungen schalten keine technische Sperre ab.
- Altkomponenten erst nach Bestandsabgleich, sicherem Ende aktiver Arbeit und
  nachgewiesener Audit-Aufbewahrung außer Betrieb nehmen. Keine automatische
  Freigabe für Deployments oder produktive Änderungen.
- [ADR-0003](0003-single-assignment-authority.md) bleibt historischer Nachweis.
