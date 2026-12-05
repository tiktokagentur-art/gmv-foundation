# Notion-Exit – Umzugsplan (#83-1)

Entwurf für die Steuerung des Notion-Exits. Die Inventur #81 liefert die
Quellen, #82 die [Zielstruktur](../knowledge/information-architecture.md).
Die vollständige Quell-Ziel-Matrix, das Konfliktregister und die Pilotkriterien
folgen in #83 nach der Inventur.

## ID-Mapping

Für jedes inventarisierte Objekt eine Zeile in der privaten Arbeitsfassung
anlegen. Die AP-01-Bezeichnung aus #81 übernehmen und die Notion-ID nach
Abschluss der Inventur eintragen. Der Zielpfad ist relativ zum privaten
Knowledge-Repository. Offene Zuordnungen als `UNKNOWN` kennzeichnen und
begründete Nicht-Migrationen in #83 dokumentieren. In dieser öffentlichen
Vorlage stehen ausschließlich Platzhalter.

| Quelle (AP-01-Bezeichnung) | Ziel im Repo | Notion-ID (nach Inventur #81) |
| --- | --- | --- |
| `<AP-01-Bezeichnung aus #81>` | `<relativer Zielpfad>` | `<Notion-ID aus #81>` |

## Backup vor dem Umzug

1. Die zuständige Person exportiert vor dem ersten Migrationslauf den in #81
   erfassten Notion-Bestand einschließlich Unterseiten, Datenbanken und
   Anhängen. Den Exportumfang gegen #81 abgleichen und Exportlücken,
   insbesondere bei Relationen und Berechtigungen, im Manifest vermerken.
   Das Delta seit dem Export nach dem genehmigten Schreibstopp vor der
   Umstellung sichern.
2. Export und Delta jeweils nach Erstellung verschlüsselt in einer
   freigegebenen, zugriffsbeschränkten Backup-Ablage außerhalb dieses
   öffentlichen Repositories ablegen. Im privaten Manifest je Archiv
   Inventurstand, Exportzeitpunkt, Umfang, Lücken, Archivdatei, Ablagereferenz
   und SHA-256-Prüfsumme der abgelegten Datei festhalten.
3. Die unabhängige Prüfung liest die Archive aus der Ablage zurück, vergleicht
   die neu berechneten SHA-256-Prüfsummen mit dem Manifest und protokolliert eine
   Restore-Probe in einer isolierten Umgebung. Dabei repräsentative Seiten,
   Datenbankeinträge und Anhänge prüfen. Den Nachweis für die
   [Abnahme nach #85](../knowledge/acceptance-checklist.md) festhalten.

## Abbruch und Rückweg

Die Umstellung anhalten oder bei bereits erfolgter Umschaltung den Rückweg
einleiten, wenn das Backup fehlt, die Prüfsumme abweicht, die Restore-Probe
scheitert, Pflichtinhalte fehlen, Pflichtlinks ins Leere führen,
Zugriffsrechte abweichen oder das finale Delta ungeklärt ist. Die Steuerung des
Notion-Exits koordiniert den Rückweg und lässt ihn vor der Umstellung nach #85
proben.
Für die Umstellung und die spätere Abschaltung gelten die getrennten,
dokumentierten CEO-Freigaben aus der
[Abnahme-Checkliste](../knowledge/acceptance-checklist.md).

1. Migrationsläufe stoppen und Schreibzugriffe am Ziel sperren. Befund und
   letzten konsistenten Stand festhalten. Änderungen seit der Umschaltung
   sichern und vor der Wiederaufnahme des Schreibbetriebs abgleichen.
2. Vor der Umschaltung bleibt Notion führend. Nach der Umschaltung die
   erhaltene Notion-Quelle prüfen. Fehlende oder beschädigte Inhalte bei
   Bedarf aus dem verifizierten Backup und dem gesicherten Delta
   wiederherstellen. Vollständigkeit, Pflichtlinks und Berechtigungen
   unabhängig prüfen lassen.
3. Nach bestätigter Prüfung Notion bei einer bereits erfolgten Umschaltung
   wieder als führende Quelle einsetzen. Startseite, Verweise und betroffene
   Automationen auf den vorherigen Stand zurücksetzen. Einen für die
   Umstellung gesetzten Schreibstopp in Notion erst danach aufheben. Das Ziel
   bleibt während des Rückwegs schreibgesperrt.
4. Betroffene informieren und Auslöser, Rückweg und Prüfnachweise
   dokumentieren. Vor einem neuen Umstellungsversuch die Befunde beheben und
   die Abnahme nach #85 erneut durchlaufen.
