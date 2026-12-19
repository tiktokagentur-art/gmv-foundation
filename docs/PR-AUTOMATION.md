# GITHUB-AUTO-001 · PR-Automatisierung – Pilot

Status: **Draft / nicht produktiv aktiviert**.
Auftrag: [GitHub #35](https://github.com/tiktokagentur-art/gmv-foundation/issues/35).

## Bestehende CI

`.github/workflows/ci.yml` führt für Pull Requests die drei bestehenden Jobs
`Lint and structure`, `Backend` und `Image` aus. Diese bleiben unverändert.
Der neue Triage-Workflow ist kein Required Check.

## Beratende Triage

`.github/workflows/pr-triage.yml` wertet PR-Metadaten und geänderte Dateipfade
aus. Sensible Pfade erhalten eine Warnung in der Job-Zusammenfassung.
Die Triage trifft keine Freigabe- oder Merge-Entscheidung.

### Vertrauensgrenze

- Trigger ist `workflow_run`; die Ausführung wird anhand der stabilen GitHub-
  Workflow-ID des bestehenden CI-Workflows (`412386969`) gefiltert, nicht anhand
  seines frei änderbaren Anzeigenamens.
- Der tokenhaltige Job läuft aus der Default-Branch-Version.
- Berechtigung: ausschließlich `pull-requests: read`.
- Kein `pull_request`-Tokenjob und kein `pull_request_target`.
- Kein Checkout, keine PR-Artefakte und keine Ausführung von PR-Code.
- PR-Zuordnung, Basis-Repository, offener Status und Head-SHA werden geprüft.
- Bei fehlender Zuordnung wird ohne Raten übersprungen. Wird der CI-Workflow
  gelöscht und neu angelegt, muss die gespeicherte Workflow-ID aktualisiert werden.
- Aktuelle und vorherige Pfade werden bei Umbenennungen berücksichtigt.
- Fehlerhafte Dateimetadaten brechen die Auswertung ab.
- Die GitHub-Grenze von 3.000 Dateien wird als unvollständig ausgewiesen.

Der `workflow_run`-Pfad kann erst nach Integration in `main` praktisch
ausgelöst werden. Ein nachfolgender CI-Abschluss startet dann die Triage aus
dem vertrauenswürdigen Default-Branch-Stand. Vorher wird kein Testlauf dieses
neuen Triggers behauptet.

## Prüfmatrix

| Fall | Erwartetes Ergebnis |
| --- | --- |
| PR ohne sensible Pfade | Zusammenfassung ohne Sensitivitätswarnung |
| Änderung unter `.github/workflows/` oder `docs/adr/` | Warnung |
| Umbenennung aus einem sensiblen Pfad | Alter und neuer Pfad werden geprüft |
| Fehlender oder fehlerhafter `previous_filename`-Wert | Fail closed |
| PR geschlossen oder Head-SHA veraltet | Überspringen |
| Keine PR-Zuordnung im Workflow-Event | Überspringen, nicht raten |
| 3.000 geänderte Dateien | Vollständigkeit ausdrücklich ungeklärt |
| API-Fehler oder ungültige Dateiliste | Job schlägt fehl |

## Grenzen

Keine KI-Reviews, automatischen Korrekturen, Kommentare, Commits, Auto-Merges,
Ruleset-Änderungen oder Deployments. Die Triage ist ein Metadatenhinweis und
keine vollständige Sicherheits- oder Qualitätsbewertung.
