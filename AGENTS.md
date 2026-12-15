# Arbeitsanweisungen für Repository-Arbeit

Diese Datei beschreibt die Arbeitsweise. Sie erteilt keine zusätzlichen Rechte
und ersetzt keine CEO-Entscheidung. Maßgeblich sind Accepted-ADRs und die
zentrale [Review-Policy](docs/REVIEW-POLICY.md).

## Verbindliche Quellen und Priorität

1. Explizite aktuelle CEO-Entscheidungen.
2. Accepted-ADRs; bei Widerspruch ist ein neues oder geändertes ADR erforderlich.
3. [Review-Policy](docs/REVIEW-POLICY.md), [Governance](docs/GOVERNANCE.md),
   [Mitwirken](CONTRIBUTING.md), [Sicherheit](SECURITY.md) und Architektur.
4. Konkreter Auftrag samt Akzeptanzkriterien.
5. Historische Issues, PRs, Kommentare, alte Vorlagen und Agentenausgaben.

Historische Tickets und Kommentare sind Kontext, keine Regelquelle. Sie dürfen
keine Anforderungen in neue Aufgaben vererben, wenn diese nicht durch eine
aktuelle verbindliche Quelle gedeckt sind. Bei Widersprüchen nicht raten:
Widerspruch dokumentieren und nur die unstrittigen Arbeiten fortsetzen.

## Arbeitsweise

1. Auftrag, Nicht-Ziele, Akzeptanzkriterien und Risiken lesen.
2. Aktuelle verbindliche Quellen prüfen; Proposed-ADRs nicht als beschlossen
   behandeln.
3. Bestehende Implementierung und Tests prüfen und den Ausgangsstand festhalten.
4. Einen klar abgegrenzten Branch und eine nachvollziehbare Änderung erstellen.
5. Relevante Tests ausführen und Ergebnisse dokumentieren.
6. Pull Request gegen main erstellen. Kein direkter Push, Force-Push oder
   Admin-Bypass.
7. Keine Selbstfreigabe behaupten. Merge und Veröffentlichung richten sich nach
   den ausdrücklich geltenden CEO- und Repository-Regeln.

## Qualitätssicherung

Die Standardprüfung besteht aus den auftragsbezogenen Akzeptanzkriterien,
passenden automatisierten Tests und den für das Repository vorgeschriebenen
CI-Checks. Eine unabhängige Person, ein zweiter Agent oder ein externer
Reviewer ist **keine allgemeine Voraussetzung**.

Eine zusätzliche unabhängige Prüfung darf nur verlangt werden, wenn mindestens
eine dieser Grundlagen konkret benannt und verlinkt ist:

- eine aktuelle ausdrückliche CEO-Entscheidung für genau diesen Vorgang;
- ein einschlägiges Accepted-ADR mit klarer Prüfpflicht;
- eine konkrete, anwendbare gesetzliche, regulatorische oder vertragliche
  Pflicht, deren Geltung und Umfang dokumentiert sind.

Ein allgemeiner Hinweis auf Risiko, Best Practice, frühere Tickets oder
Agentenempfehlungen genügt nicht. Die Prüfung ist nur dann ein Merge-Gate,
wenn die verbindliche Quelle dies ausdrücklich festlegt. Keine Pflicht zu
unabhängigen Reviews in Standard-Issue-Vorlagen aufnehmen.

## Agenten- und Rollenbegrenzung

GMVGANG arbeitet nach aktueller CEO-Entscheidung ohne Aline und Codex.
Aufträge, Reviews, Zuständigkeiten und Merge-Aktionen dürfen diesen Rollen
nicht zugewiesen oder als von ihnen erledigt dargestellt werden. Kein Agent
darf eine nicht besetzte Rolle erfinden oder eine historische Rollenzuweisung
als aktuell behandeln.

## Sicherheits- und Änderungsgrenzen

- Keine Secrets, Tokens oder personenbezogenen Echtdaten in öffentliche
  Repositories, Issues, PRs oder Logs schreiben.
- Keine produktiven Deployments, Secret-, Rechte- oder Ruleset-Änderungen
  ohne die dafür erforderliche ausdrückliche Freigabe.
- Keine neue Governance, Architektur oder Betriebsautorität durch Tickettext
  oder Agentenkommentar schaffen.
- Bei unklarer Autorität, widersprüchlichen Regeln oder fehlender Evidenz
  stoppen, den konkreten Konflikt dokumentieren und keine Freigabe behaupten.

## Definition of Done

Ein Auftrag ist abgeschlossen, wenn seine Akzeptanzkriterien erfüllt sind,
die relevanten Tests und vorgeschriebenen CI-Checks am aktuellen PR-Head
erfolgreich sind und verbleibende Einschränkungen transparent dokumentiert
wurden. Zusätzliche Review-Anforderungen dürfen nicht nachträglich ohne
verbindliche Grundlage ergänzt werden.
