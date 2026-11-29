# Informationsarchitektur Knowledge Center (GMV-KNW-0002, #82)

- Status: vorgeschlagen (Entwurf, keine Fachabnahme)
- Bezug: #82, Master-Spezifikation (Draft-PR #89) Abschnitt 5 und 7
- Grundlage der Quellzuordnung: Inventur #81 (ausstehend)

Diese Spezifikation ist plattformneutral. Sie beschreibt die Zielstruktur
in Markdown für das geplante private Knowledge-Repository. Sie legt keine
neuen Notion-Strukturen an und stellt kein Repository bereit. Die
Bereitstellung braucht eine gesonderte Freigabe.

## 1. Vier Kernbereiche und Archiv

| Nr. | Bereich | Inhalt | Ziel-Ordner (Vorschlag) |
| --- | --- | --- | --- |
| 1 | Unternehmensführung & Governance | Handbuch, Leitlinien, Governance-Regeln, Verweise auf Entscheidungen | `01-governance/` |
| 2 | Abteilungen & Factories | 14 Abteilungszentralen, Factory-Verweise, Playbooks der Abteilungen | `02-departments/` |
| 3 | Mitarbeiter & Agenten | Verweise auf das zentrale Mitarbeiter- und Agentenregister, Mandate, Onboarding | `03-workforce/` |
| 4 | Prozesse & Wissensbasis | SOPs, Prozessbeschreibungen, Glossar, Wissensartikel | `04-processes/` |
| – | Archiv (separat) | Historische Stände, abgelöste Master-Seiten, Altbeschlüsse | `99-archive/` |

Regeln:

- Jedes Dokument gehört genau einem Bereich an. Querbezüge sind Links,
  keine Kopien.
- Das Archiv ist schreibgeschützt. Historische Regeln bleiben historisch;
  ein Archivdokument gilt nicht als aktuelle Vorgabe.
- Widersprüchliche Beschlüsse werden nicht durch Umzug aufgelöst, sondern
  eskaliert (#80).

## 2. Master-Startseite

Die Startseite (`README.md` im Wurzelverzeichnis des Knowledge-Repositorys)
ist ein **reines Inhaltsverzeichnis** mit genau fünf Navigationslinks:

1. Unternehmensführung & Governance
2. Abteilungen & Factories
3. Mitarbeiter & Agenten
4. Prozesse & Wissensbasis
5. Archiv

Verboten auf der Startseite: KPIs, Statusanzeigen, Ticketlisten,
eingebettete Dashboards, inhaltliche Texte über eine Zeile je Link hinaus.

## 3. Abteilungszentralen

14 Abteilungszentralen nach der Vorlage
[templates/department.md](templates/department.md). Die Liste steht in
[departments/README.md](departments/README.md). Sie ist eine Arbeitsannahme
und wird gegen die Inventur #81 und das Mitarbeiterregister abgeglichen.

Die Zahl zwölf aus #82 ist veraltet; maßgeblich sind die 14 Abteilungen
des Mitarbeiterregisters.

Die Vorlage enthält die sechs Pflichtabschnitte aus #82 (Mission, Leitung,
Factories, Playbook, KPIs, GitHub-Projektverknüpfungen) und zusätzlich
Mandat, Verantwortlichkeiten, Schnittstellen, Prozesse, Entscheidungen,
Stellvertretung/Kapazität sowie Quellen/Migrationsherkunft.

## 4. Zentralität von Profilen und SOPs

- Mitarbeiter- und Agentenprofile werden nur im zentralen Register geführt
  (Zielsystem laut Master-Spezifikation: Workforce Engine / PostgreSQL).
  Abteilungen verweisen per VE-ID, sie kopieren keine Profile.
- SOPs liegen nur in Bereich 4. Abteilungszentralen verweisen per SOP-ID.
- Ein Dokument, das ein Profil oder eine SOP dupliziert, ist ein Befund
  der Qualitätsprüfung (siehe [post-migration-quality-check.md](post-migration-quality-check.md)).

## 5. Metadatenschema

Jedes Dokument beginnt mit einer H1 und enthält direkt danach den
Abschnitt `## Metadaten` mit einem YAML-Block:

```yaml
id: KNW-DOC-0000          # stabil, nie wiederverwendet
title: "Titel"
area: governance | departments | workforce | processes | archive
doc_type: handbook | department | playbook | sop | policy | reference | archive
owner: "Rolle oder VE-ID-Platzhalter"
version: "0.1.0"
status: entwurf | geprueft | freigegeben | archiviert
sources:                  # Migrationsherkunft
  - system: notion
    source_ref: "Verweis aus Inventur #81 (nur im privaten Repo)"
    retrieved: JJJJ-MM-TT
references: []            # IDs verknüpfter Dokumente, Entscheidungen, Issues
acceptance:
  reviewed_by: "Rolle"
  date: JJJJ-MM-TT
  evidence: "Verweis auf Prüfnachweis"
```

Pflichtfelder: `id`, `area`, `doc_type`, `owner`, `version`, `status`,
`sources`, `acceptance`. Ein leerer Pflichtwert ist `UNKNOWN` und zählt
nicht als bestanden.

## 6. Datenhoheit

| Inhalt | Autoritative Quelle | Notion während des Übergangs |
| --- | --- | --- |
| Handbuch, SOPs, Playbooks | Privates Knowledge-Git-Repository | Lesende Altquelle bis Cutover |
| Technische Doku und ADRs | Dieses Git-Repository | keine Rolle |
| Engineering-Queue, PR-Nachweise | GitHub | keine Rolle |
| WorkItem-Status und Zuteilung | Control Plane | keine Rolle |
| Mitarbeiterregister und Mandate | Workforce Engine / PostgreSQL | Lesende Altquelle bis Cutover |
| Geschäftsentscheidungen | Entscheidungsregister (#80) | Historischer Nachweis |
| Dateien und Anhänge | Privater Objektspeicher (S3-kompatibel) | Lesende Altquelle bis Cutover |
| Nachweise (Evidence) | Audit-Speicher der zuständigen Domäne | keine Rolle |
| Suche, Embeddings | Abgeleiteter Index, nie autoritativ | keine Rolle |

Bis zum ausdrücklichen Cutover-Go bleibt Notion die gelebte Arbeitsquelle;
es gibt keine bidirektionale Synchronisation und keine Doppelpflege als
Ziel.

## 7. ID-Kollisionsschutz

- Dokument-IDs (`KNW-DOC-NNNN`), Abteilungs-IDs (`DEP-NN`), SOP-IDs und
  VE-IDs werden je Namensraum fortlaufend vergeben und nie wiederverwendet.
- Gesperrte IDs bleiben gesperrt und werden im Register als gesperrt
  geführt, nicht neu vergeben.
- Das ID-Mapping Notion → Ziel (aus #83) ist 1:1 oder als begründete
  Nicht-Migration dokumentiert. Zwei Quellen auf ein Ziel nur nach
  dokumentierter Zusammenführungsfreigabe.
- Eine CI-Prüfung im privaten Repository soll doppelte `id`-Werte
  ablehnen (Vorschlag, nicht umgesetzt).

## 8. Verhältnis zu altem Master und Company OS

Die Inventur #81 gleicht die kanonischen Startseiten, den archivierten
New Master V1, das GMVGANG Company OS und GS-040 ab. Diese Spezifikation
legt fest:

- Kein altes Master-Dokument wird ohne Quellenbeleg zur Grundlage der
  Zielstruktur. Gültigkeit folgt nicht aus Zeitstempeln.
- Abgelöste Master-Stände wandern ins Archiv, nicht in die Kernbereiche.
- Der Master-Konflikt bleibt eine offene Entscheidungsfrage aus #81, bis
  sie mit Quelle entschieden ist.
- Kein tatsächlicher Cutover im Rahmen von #82.

## 9. Offene Punkte

- [ ] Abteilungsliste gegen Inventur #81 bestätigen.
- [ ] Fachabnahme je Abteilungsleitung protokollieren.
- [ ] Design-Review protokollieren.
- [ ] Bereitstellung des privaten Knowledge-Repositorys gesondert freigeben.
