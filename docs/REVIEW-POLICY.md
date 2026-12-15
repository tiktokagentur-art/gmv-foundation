# Review-Policy

- Status: Accepted
- Geltungsbereich: GMVGANG-Repositories und alle daraus abgeleiteten Issues,
  Pull Requests, Agentenaufträge und Arbeitsvorlagen
- Entscheider: CEO
- Wirksam ab: 2026-12-15

## Entscheidung

Unabhängige Reviews sind **keine allgemeine Pflicht**. Es gibt keine pauschale
Pflicht zu einem zweiten Menschen, einem zweiten Agenten, einem externen
Reviewer oder einer unabhängigen Approval-Identität.

Die normale Qualitätssicherung besteht aus klaren Akzeptanzkriterien,
auftragsbezogener Selbstprüfung, automatisierten Tests und den im jeweiligen
Repository verbindlich vorgeschriebenen CI-Checks. Die GitHub-Approval-Zahl
richtet sich nach dem jeweils gültigen Accepted-ADR und Ruleset. Für
gmv-foundation dokumentiert ADR-0004 ausdrücklich 0 allgemeine erforderliche Approvals. Die separate Ruleset-Bedingung `require_extra_approval_for_unattributed_changes=true` bleibt für nicht zugeordnete Änderungen aktiv; sie ist keine pauschale unabhängige Reviewer-Pflicht und wird durch diese Policy nicht verändert.

Eine zusätzliche unabhängige Prüfung darf nur gefordert werden, wenn eine
konkrete Grundlage benannt und verlinkt ist:

1. eine aktuelle ausdrückliche CEO-Entscheidung für den konkreten Vorgang;
2. ein einschlägiges Accepted-ADR mit klarer Prüfpflicht; oder
3. eine konkret anwendbare gesetzliche, regulatorische oder vertragliche
   Verpflichtung, deren Geltung und Umfang nachvollziehbar dokumentiert sind.

Ein eng begrenzter, bereits ausdrücklich beschlossener Sonderfall ist die
unabhängige wissenschaftliche Abschlussprüfung einer vollständig erstellten
und selbstgeprüften Research-Revision, wenn genau diese Revision zur finalen
externen Veröffentlichung vorgesehen ist. Grundlage ist die CEO-Entscheidung
im [Research Publication Standard](https://github.com/tiktokagentur-art/gmv-research/blob/main/governance/RESEARCH_PUBLICATION_STANDARD_V1.md).
Diese Ausnahme gilt nicht während der Erstellung, nicht für interne Forschung
und nicht als Vorlage für andere Aufgaben.

Allgemeine Risikobehauptungen, Best Practices, alte Tickets, PR-Kommentare,
historische Agentenaufträge und frühere Vorlagen begründen keine Review-Pflicht.
Eine unabhängige Prüfung ist nur dann ein Merge-Gate, wenn die verbindliche
Grundlage das ausdrücklich festlegt. Die finale Veröffentlichungsentscheidung
bleibt beim CEO.

## Verbotene automatische Vererbung

Agenten und Mitarbeitende dürfen Review-Anforderungen nicht aus historischen
Tickets, geschlossenen Issues, alten PRs, Kommentaren, Agentenprompts oder
nicht freigegebenen Drafts in neue Aufgaben kopieren.

Vor jeder Aufnahme einer zusätzlichen Review-Anforderung muss die konkrete
verbindliche Quelle mit Dokument/ADR und Abschnitt angegeben werden. Ist keine
solche Quelle vorhanden, darf die Anforderung nicht aufgenommen werden.
Unklare oder widersprüchliche Quellen sind als Klärungsbedarf zu markieren,
nicht durch eine neue Pflicht zu lösen.

Standard-Issue- und PR-Vorlagen dürfen kein Pflichtfeld für unabhängige
Prüfung, Reviewer-Identität oder externe Abnahme enthalten. Ein optionaler
fachlicher Prüfhinweis ist nur zulässig, wenn er klar als optional und
nicht-genehmigend gekennzeichnet ist.

## Rollenstatus

GMVGANG arbeitet nach aktueller CEO-Entscheidung ohne Aline und Codex.
Keine Aufgabe, Review-, Freigabe- oder Merge-Zuständigkeit darf diesen Rollen
zugewiesen werden. Historische ADRs, Tickets und Prompts, die diese Rollen
nennen, begründen keine aktuelle Zuständigkeit.

## Ticket-Prüfung vor Erstellung oder Änderung

Jeder neue oder wesentlich geänderte Auftrag muss:

- ein konkretes Ergebnis und überprüfbare Akzeptanzkriterien nennen;
- nur Tests und CI verlangen, die zum tatsächlichen Änderungsumfang passen;
- zusätzliche unabhängige Reviews vermeiden, sofern keine zulässige Grundlage
  direkt verlinkt und ihr konkreter Anwendungsbereich erklärt ist;
- historische Texte nicht ungeprüft als Vorlage übernehmen.

## Umgang mit Altbeständen

Bestehende Tickets werden nicht pauschal geschlossen. Bei ihrer nächsten
Bearbeitung sind nicht gedeckte Review-Pflichten zu entfernen oder als
historisch/gegenstandslos zu markieren. Laufende Änderungen an Templates,
Agentenregeln und Governance müssen diese Policy berücksichtigen.

## Änderungssteuerung

Diese Policy darf nur durch eine ausdrückliche CEO-Entscheidung und eine
versionierte Änderung im Repository geändert werden. Agenten dürfen sie
erläutern und auf Widersprüche hinweisen, aber nicht eigenständig verschärfen.
