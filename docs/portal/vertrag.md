# MVP-Vertrag für das Portal

Der [OpenAPI-Vertrag](../../api/openapi.yaml) beschreibt die Portal-Schnittstelle für fiktive Daten. Fachliche Grundlagen sind der [MVP-Umfang](mvp-umfang.md) und der [Datenfeldkatalog](datenfelder.md). Die Vertragsergänzung definiert die Schnittstelle für die spätere Implementierung.

## Ressourcen und Kernablauf

Alle Portal-Pfade beginnen mit `/v1/portal/`. `GET /creators`, `GET /sellers` und `GET /products` unter diesem Präfix liefern eine Seite fiktiver Katalogeinträge mit `items` und `next_cursor`. Sie verwenden dieselben Parameter Cursor und Limit wie `/v1/work-items` und `/v1/audit-events`. Ein leerer Bestand ergibt `items: []` und `next_cursor: null`. Produkte sind einem Händler zugeordnet.

Für `GET /campaigns` und `GET /sample-requests` gelten dieselben Regeln für Cursor, Limit und leere Seiten. Die Kampagnenliste enthält Kennung, Produkt, Videoformat und Musterverfügbarkeit. Die Liste der Musteranfragen enthält Kennung, Interesse, Menge, die aus dem Interesse ermittelte Kampagne und deren Produkt. `decision_id` enthält die Kennung der Entscheidung und ist `null`, solange keine Entscheidung vorliegt.

`GET /decisions` erfordert `portal.read` und verwendet dieselben Regeln für Cursor, Limit und leere Seiten. Jeder Eintrag enthält die Kennungen der Entscheidung, der Musteranfrage, des zugehörigen Interesses, der Kampagne und ihres Produkts sowie das Ergebnis (Zusage oder Absage) und die fiktive Begründung.

Für `GET /interests`, `GET /video-links` und `GET /feedback-items` gelten ebenfalls `portal.read` und dieselben Seitenregeln.

- Interessen enthalten ihre Kennung, die Kennungen der Kampagne und des Creators sowie das Produkt der Kampagne.
- Videolinks enthalten ihre Kennung, die Platzhalter-URL unter `https://example.invalid/` sowie die Kennungen der zusagenden Entscheidung, der Musteranfrage, der Kampagne und ihres Produkts.
- Feedback enthält seine Kennung, den fiktiven Rückmeldungstext und die Kennungen des Videolinks, seiner Entscheidung, der Kampagne und ihres Produkts.

| Schritt | Operation unter `/v1/portal` | Eingabe und Bezug |
| --- | --- | --- |
| Kampagne | `POST /campaigns` | Produkt-ID, gewünschtes Videoformat und Musterverfügbarkeit |
| Interesse | `POST /interests` | Kampagnen-ID und Creator-ID |
| Musteranfrage | `POST /sample-requests` | Interesse-ID und Musteranzahl. Kampagne und Produkt ergeben sich aus dem Interesse |
| Entscheidung | `POST /decisions` | Musteranfrage-ID, Zusage oder Absage und fiktive Begründung |
| Videolink | `POST /video-links` | ID der zustimmenden Entscheidung und Platzhalter-URL unter `https://example.invalid/` |
| Feedback | `POST /feedback-items` | Videolink-ID und fiktive Rückmeldung zum Video |

Jeder erfolgreiche Schreibschritt gibt die ID der angelegten Ressource zurück. Eine Absage beendet den Ablauf vor dem Videolink.

## Workload-Zugriff und Fehler

Der Vertrag verwendet das bestehende Workload-Bearer-Schema `callerCredential`. Jede Portal-Operation dokumentiert genau einen erforderlichen Scope in `x-required-scope`. Lesende Operationen verwenden `portal.read`, schreibende Operationen `portal.write`. `portal.admin` ist für administrative Operationen vorgesehen. Der MVP-Vertrag enthält keine administrative Operation.

Scopes liegen in der Tabelle `portal_workload_scopes` je Workload-Identität (`credentials.identity_id`, [ADR-0008](../adr/0008-auth-standard.md)). Eine Identität ohne Zeile hat keinen Scope und erhält `403`. Weder Migration noch Seeds vergeben einen Scope. Die Vergabe erfolgt außerhalb der Anwendung durch den Betrieb.

Für die [lokale Prüfung](testidentitaeten.md) kann die Anwendung eine Workload-Identität serverseitig an einen Händler- oder Creator-Eintrag binden. Die Verzeichnislisten liefern für gebundene Identitäten nur den eigenen Eintrag. Händler sehen Produkte, Kampagnen und Vorgänge zu ihren Produkten. Creator sehen ihre eigenen Interessen und die zugehörigen Vorgänge. Die Pflichtfelder für Region, Datenquelle und Rechtsgrundlage bleiben allgemeine Platzhalter. Die Anfragefelder `name`, `email`, `telefon` und `adresse` sind unzulässig und ergeben `400`.

Der `Idempotency-Key` gilt je Workload, Methode und Pfad. Die gespeicherte Erfolgsantwort liegt in `portal_idempotency_keys` (Request-Hash, Status, Antwortkörper) und wird in derselben Transaktion wie die Ressource geschrieben. Derselbe Schlüssel mit demselben Körper liefert die gespeicherte Antwort, auch nach einem Neustart. Ein anderer Körper ergibt `409` `idempotency_conflict`. Fehlerantworten werden nicht gespeichert.

Fehler verwenden die bestehende Antwort `Error` mit `ErrorBody`. Ein fehlender oder ungültiger Workload-Key ergibt `401`, ein fehlender Scope `403`. Schreiboperationen dokumentieren außerdem `400` für ungültige Eingaben, `404` für unbekannte Referenzen und `409` für Zustandskonflikte, etwa einen Videolink zu einer Absage.

Die Menschenrollen `creator`, `seller` und `admin` sind fachliche Datenwerte ohne Berechtigungswirkung. Der Vertrag definiert weder Login- noch IdP-Endpunkte. Freitext und Bezeichnungen bleiben fiktiv. Personen-, Kontakt- und Preisfelder sind ausgeschlossen.
