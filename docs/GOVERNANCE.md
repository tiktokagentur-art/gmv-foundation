# Governance

Wie Entscheidungen in Greenfield V1 entstehen, gelten und geändert werden.
Personen sind hier nicht namentlich besetzt. Offene Rollen bleiben offen, statt
mit einem Platzhalter belegt zu werden.

## Was gilt

| Quelle | Wirkung |
| --- | --- |
| ADR mit Status Accepted | beschlossen, für nachfolgende technische Änderungen verbindlich |
| ADR mit Status Proposed | festgehaltener Vorschlag, keine Bauvorlage |
| ARCHITECTURE.md, SECURITY.md, CONTRIBUTING.md | Regeln der Baseline, soweit sie nicht einem Accepted-ADR widersprechen |
| README und Kommentare | Einstieg, nicht die Entscheidung selbst |

Widerspricht ein Dokument einem Accepted-ADR, gilt das ADR. Der Widerspruch
wird im nächsten Pull Request aufgelöst, nicht stillschweigend im Code.

## Leitsatz

Build first. Verify everything. Scale after proof.

Eine Regel, die nicht geprüft werden kann, wird nicht um einen Zahlwert ergänzt,
nur damit sie vollständig aussieht. Offene Ziele bleiben Proposed.

## Änderungen

Jede Änderung an main ist ein Pull Request.
CONTRIBUTING.md ist die Arbeitsregel:

- kein direkter Push und kein Force-Push auf main
- 0 erforderliche Approvals
- Merge erst bei den drei erforderlichen, grünen Checks (ADR-0004)
- keine Ausnahme für Administratoren

Quelle: CEO-Auswahl im Chat des Head of Engineering, 10.11.2026 05:49 MEZ.

ADR-0004 dokumentiert, was GitHub technisch durchsetzt: Schutz von main
durch das aktive Ruleset, erforderliche Checks, 0 Approvals, kein direkter
Push und kein Force-Push. CODEOWNERS ist ein Entwurf ohne aktive Owner.
Dieses Dokument ändert keine Repository-Einstellungen.

## ADR-Verfahren

Eine Entscheidung über Architektur, Sicherheit, Datenhaltung, Identität,
Betrieb, Release oder Kompatibilität wird ein ADR. Kleine Klarstellungen an
einem bestehenden Dokument brauchen kein ADR, solange sie keine neue Regel einführen.

Ablauf:

1. Vorlage docs/adr/template.md nach docs/adr/NNNN-kurzer-titel.md kopieren.
2. Status Proposed, solange nicht entschieden ist. Der erste Satz der Entscheidung lautet Nicht entschieden.
3. Pull Request. Merge-Voraussetzung sind die drei erforderlichen, grünen Checks (0 Approvals).
4. Ein Entscheid setzt den Status auf Accepted und beginnt die Entscheidung mit Entschieden. Wer entscheiden darf, muss im ADR stehen. Fehlt die Rolle, bleibt der Status Proposed.
5. Eine Ersetzung ist ein neues ADR. Das alte wird Superseded und verlinkt das neue. Der alte Text bleibt lesbar.
6. Der Index docs/adr/README.md führt jede Nummer.

scripts/validate_structure.py prüft Dateinamen, Statuszeile, Pflichtabschnitte
und den ersten Satz der Entscheidung. Die Prüfung ist ein Geländer gegen stilles
Umschreiben. Sie ersetzt die erforderlichen CI-Checks nicht.

Die CEO-Entscheidung vom 09.11.2026 ist in ADR-0001 und für die Region in
ADR-0012 festgehalten. Python / FastAPI ist entschieden (ADR-0002),
CEO-Entscheidung vom 09.11.2026.

## Historisches L1-Testmandat (ADR-0015)

ADR-0015 bleibt als historischer Beschluss vom 20.11.2026 erhalten.
Die aktuelle CEO-Entscheidung vom 15.12.2026 stellt klar, dass Aline keine
aktuelle GMVGANG-Rolle, Ausführerin oder Zuteilungsinstanz ist. Das frühere
Aline-L1-Testmandat ist daher derzeit nicht operativ nutzbar und darf nicht
als aktuelle Ausführungsberechtigung, Startsignal oder Workflow-Abhängigkeit
interpretiert werden. Eine Reaktivierung erfordert eine neue ausdrückliche
CEO-Entscheidung. Die technischen Sicherheits- und Kostenkontrollen aus
ADR-0015 bleiben als historische Anforderungen dokumentiert; sie verleihen
keiner Person oder Automatisierung aktuelle Rechte.

## Eine Instanz je Domäne

ADR-0003 gilt für jede Umsetzung:

- genau eine autoritative Instanz je Zustandsdomäne
- genau eine Assignment Authority
- die Foundation definiert die Verträge
- die Infrastructure implementiert diese Verträge und testet sie

Ein Pull Request, der für dieselbe Domäne einen zweiten Schreiber einführt,
widerspricht einem Accepted-ADR und wird nicht freigegeben.

## Sprache und Öffentlichkeit

Dokumentation ist Deutsch. Dateinamen und technische Bezeichner sind Englisch.
Neue Begriffe werden in ARCHITECTURE.md einmal definiert.

Das Repository ist öffentlich (CEO-Entscheidung vom 10.11.2026,
ADR-0013). Governance-Dokumente nennen keine privaten Konten, keine internen
Hostnamen und keine Zugangswege.
