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

### Schreibmatrix

| Operation unter `/v1/portal` | Bindungsrolle | Serverseitige Zuordnung |
| --- | --- | --- |
| `POST /campaigns` | Händler (`seller`) | Das Produkt aus `product_id` gehört zum gebundenen Händler. |
| `POST /interests` | Für alle Rollen geschlossen | Einheitlich `404 not_found`, bis die Zuordnung zwischen Creator und Kampagne verfügbar ist ([#219](https://github.com/tiktokagentur-art/gmv-foundation/issues/219)). |
| `POST /sample-requests` | Creator (`creator`) | Das Interesse aus `interest_id` gehört zum gebundenen Creator. |
| `POST /decisions` | Händler (`seller`) | Die Musteranfrage aus `sample_request_id` führt über Interesse, Kampagne und Produkt zum gebundenen Händler. |
| `POST /video-links` | Creator (`creator`) | Die Entscheidung aus `decision_id` führt über Musteranfrage und Interesse zum gebundenen Creator. Nach der Besitzprüfung ist eine Zusage erforderlich. |
| `POST /feedback-items` | Händler (`seller`) | Der Videolink aus `video_link_id` führt über Entscheidung, Musteranfrage, Interesse, Kampagne und Produkt zum gebundenen Händler. |

Jeder erfolgreiche Schreibschritt gibt die ID der angelegten Ressource zurück. Eine Absage beendet den Ablauf vor dem Videolink.

## Workload-Zugriff und Fehler

Der Vertrag verwendet das bestehende Workload-Bearer-Schema `callerCredential`. Jede Portal-Operation dokumentiert genau einen erforderlichen Scope in `x-required-scope`. Lesende Operationen verwenden `portal.read`, schreibende Operationen `portal.write`. `portal.admin` ist für administrative Operationen vorgesehen. Der MVP-Vertrag enthält keine administrative Operation.

Scopes liegen in der Tabelle `portal_workload_scopes` je Workload-Identität (`credentials.identity_id`, [ADR-0008](../adr/0008-auth-standard.md)). Eine Identität ohne Zeile hat keinen Scope und erhält `403`. Weder Migration noch Seeds vergeben einen Scope. Die Vergabe erfolgt außerhalb der Anwendung durch den Betrieb.

Für die [lokale Prüfung](testidentitaeten.md) kann die Anwendung eine Workload-Identität serverseitig an einen Händler- oder Creator-Eintrag binden. Die Verzeichnislisten liefern für gebundene Identitäten nur den eigenen Eintrag. Händler sehen Produkte, Kampagnen und Vorgänge zu ihren Produkten. Creator sehen ihre eigenen Interessen und die zugehörigen Vorgänge. Die Pflichtfelder für Region, Datenquelle und Rechtsgrundlage bleiben allgemeine Platzhalter. Die Anfragefelder `name`, `email`, `telefon` und `adresse` sind unzulässig und ergeben `400`.

Die fünf freigegebenen Schreiboperationen ermitteln die Rolle und den Verzeichniseintrag der authentisierten Workload-Identität aus `portal_directory_bindings`. Dafür genügt als Scope `portal.write`. Die Bindung gilt auch für Service-Identitäten und Workloads mit `portal.admin`. IDs im Anfragekörper geben lediglich die zu prüfende Referenz an.

Der `Idempotency-Key` gilt je Workload, Methode und Pfad. Die Erfolgsantwort wird zusammen mit der Ressource in derselben Transaktion in `portal_idempotency_keys` gespeichert. Jeder Wiederholungsversuch prüft die aktuelle Bindung, die Rolle, den Bezug der angefragten Referenz und den Besitz der Ressource aus der gespeicherten Antwort. Erst danach liefert derselbe Körper die gespeicherte `201` oder ein anderer Körper `409 idempotency_conflict`. Abgewiesene Schreibversuche erzeugen weder einen Facheintrag noch einen Idempotenz-Erfolgseintrag.

Fehler verwenden die bestehende Antwort `Error` mit `ErrorBody`. Die Authentisierung liefert `401` bei fehlendem oder ungültigem Workload-Key und `403` bei fehlendem Scope. Ungültige Eingaben ergeben `400`. Bei den fünf freigegebenen Schreiboperationen ergeben eine fehlende Bindung oder eine falsche Bindungsrolle ein einheitliches `403 forbidden`. Fremde und unbekannte Referenzen ergeben dasselbe `404 not_found` mit der Meldung „Nicht gefunden.“. Der Versuch, einen Videolink zu einer eigenen Absage zu erstellen, ergibt `409 invalid_state`.

Nach erfolgreicher Authentisierung, Scope- und Eingabeprüfung liefert `POST /interests` für jede Anfrage dasselbe `404 not_found`. Das gilt für alle Bindungsrollen und bei fehlender Bindung sowie für bekannte und unbekannte IDs. Der Pfad legt keine Einträge an und gibt keine gespeicherten Erfolgsantworten oder Idempotenzkonflikte zurück.

Die Menschenrollen `creator`, `seller` und `admin` sind fachliche Datenwerte ohne Berechtigungswirkung. Der Vertrag definiert weder Login- noch IdP-Endpunkte. Freitext und Bezeichnungen bleiben fiktiv. Personen-, Kontakt- und Preisfelder sind ausgeschlossen.


## Aufbewahrung der Idempotenz-Ergebnisse

Für `portal_idempotency_keys` ist noch keine verbindliche Aufbewahrungsfrist beschlossen. Es gibt deshalb keinen Hintergrundjob und keine automatische Löschung. Das manuelle Werkzeug `python -m app.portal_idempotency_cleanup` verlangt bei jedem Aufruf ausdrücklich `--retention-days N`; ohne `--apply` führt es nur einen Read-only-Dry-Run aus. Löschen erfolgt ausschließlich mit zusätzlichem `--apply`. Es werden nur Datensätze mit `created_at` strikt vor dem Stichtag berücksichtigt; Datensätze genau am Stichtag bleiben erhalten. Vor einem produktiven Apply muss die Aufbewahrungsfrist als Betriebsentscheidung festgelegt und veröffentlicht sein.
