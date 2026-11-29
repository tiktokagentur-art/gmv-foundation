# Portal T5 · Staging-Nachweis Kernablauf

Einmaliger Nachweis auf der Umgebung `staging` des Projekts GMV-V3, Stand 29.11.2026. Nur fiktive Daten. Keine echten Nutzer, keine Keys, Tokens oder internen Pfade in diesem Dokument. Kein Production-Deploy, keine Dauerlast, keine Cronjobs, keine Tarifangaben.

Die technische Abnahme der sechs Kernschritte und des Scope-Negativfalls (403) setzt vergebene fiktive Workload-Identitäten voraus. Die Vergabe liegt außerhalb der Anwendung ([Vertrag](vertrag.md), ADR-0008, Folgeissue #175). Für diesen Lauf wurden keine Keys ausgestellt und keine Scopes vergeben. Der beobachtete Teil des Nachweises beschränkt sich deshalb auf Deploy-Stand, öffentliche Pfade und den Negativfall fehlender Key (401).

## Umgebung und deployter Stand

| Feld | Wert |
| --- | --- |
| Projekt | GMV-V3 |
| Umgebung | `staging` (einzige Umgebung im Projekt; es gibt kein Production-Environment) |
| Dienst | `backend` |
| Öffentliche Basis-URL | `https://backend-staging-c2e4.up.railway.app` |
| Deployter SHA | `6a27bc9e4b40cc1ef7ca39a64b47dbc8f42adc27` |
| Enthaltene Vorarbeiten | T3 als `e3aa440` (#174), T4 als `6c89d03` (#178); der SHA selbst ist der Merge von #180 |
| Deploy-Ende | 29.11.2026, 03:09:08 Europe/Berlin (Deployment-Status SUCCESS) |
| Probenfenster | 29.11.2026, 03:15:43–03:15:50 Europe/Berlin |

Dieser Nachweis hat keinen neuen Deploy ausgelöst. Der genannte SHA war zu Beginn der Proben bereits auf `staging` live.

### Dienst-Pausen

Im Deploy-Profil des Dienstes `backend` war zum Zeitpunkt der Probe kein Ruhemodus hinterlegt. Der Nachweis hängt nicht daran, dass der Dienst dauerhaft läuft: Er gilt nur für das oben genannte Zeitfenster, in dem `GET /health` und `GET /ready` mit `200` und `{"status":"ok"}` antworteten. `/ready` bestätigt in diesem Fenster, dass die konfigurierte Datenbank erreichbar war.

## Öffentliche Pfade

Die statischen Portal-Seiten aus T4 sind unter `/portal` erreichbar. `Last-Modified: Sun, 29 Nov 2026 01:29:04 GMT` entspricht der Commit-Zeit von `6c89d03` (T4-Inhalte; #180 ändert die ausgelieferten Dateien nicht).

| Zeit (Europe/Berlin) | Anfrage | Status | Beobachtung |
| --- | --- | --- | --- |
| 03:15:43 | `GET /health` | 200 | `{"status":"ok"}`, `Content-Type: application/json` |
| 03:15:44 | `GET /ready` | 200 | `{"status":"ok"}`, `Content-Type: application/json` |
| 03:15:45 | `GET /portal/` | 200 | `text/html; charset=utf-8`, 1648 Bytes, Sicherheitsheader wie unten |
| 03:15:46 | `GET /portal/creators/` | 200 | `text/html; charset=utf-8`, 1694 Bytes, dieselben Sicherheitsheader |

Sicherheitsheader an beiden Portal-Pfaden:

- `Content-Security-Policy`: `default-src 'self'; style-src 'self'; script-src 'none'; connect-src 'none'; img-src 'self'; font-src 'none'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`

## Negativfälle

### Fehlender Key (401) — auf Staging beobachtet

Ohne `Authorization`-Header antworten die geschützten Portal-API-Routen mit `401`, ErrorBody `code=unauthorized`, Meldung „Keine anerkannte Identität.“ und `WWW-Authenticate: Bearer`. Es wurden keine Keys gesendet.

| Zeit (Europe/Berlin) | Anfrage | Status |
| --- | --- | --- |
| 03:15:47 | `GET /v1/portal/creators` | 401 |
| 03:15:47 | `GET /v1/portal/sellers` | 401 |
| 03:15:48 | `GET /v1/portal/products` | 401 |
| 03:15:50 | `POST /v1/portal/campaigns` (leerer JSON-Body, ohne Key) | 401 |

`GET /v1/portal/campaigns` antwortete um 03:15:49 Europe/Berlin mit `405` und `Allow: POST`. Das ist die Methodenabweichung der nur beschreibbaren Route, kein Auth-Negativfall.

### Fehlender Scope (403) — auf Staging nicht ausgeführt

Laut Vertrag liefert eine anerkannte Workload-Identität ohne passenden Eintrag in `portal_workload_scopes` `403` mit ErrorBody `code=forbidden` und der Meldung „Keine Berechtigung.“ `portal.admin` ersetzt weder `portal.read` noch `portal.write`. Weder Migration noch Seeds vergeben einen Scope; die Vergabe erfolgt durch den Betrieb außerhalb der Anwendung.

Für diesen Nachweis wurden keine fiktiven Workload-Identitäten auf Staging ausgestellt und keine Scopes vergeben. Die Staging-Datenbank ist nur im privaten Netz des Projekts erreichbar (kein öffentlicher TCP-Proxy). Deshalb konnte der 403-Fall auf Staging in diesem Fenster nicht beobachtet werden. Der Vertrag bleibt unverändert; die automatisierten Routen-Tests auf demselben SHA prüfen 401 und 403 lokal.

## Kernablauf — sechs Schritte

Geplanter einmaliger Durchlauf mit getrennten fiktiven Händler- und Creator-Workloads, wie in [kernablauf.md](kernablauf.md) beschrieben. Schreibende Schritte erfordern `portal.write`. Katalogzeilen (fiktiver Händler, Creator, Produkt) müssten vor dem ersten Schritt vorliegen. In diesem Fenster wurde keiner der sechs Schritte auf Staging ausgeführt, weil keine Workload-Keys vergeben waren.

| Schritt | Rolle | Vorgesehene Anfrage | Ergebnis auf Staging |
| --- | --- | --- | --- |
| 1. Kampagne (`kampagne`) | fiktive Händlerrolle | `POST /v1/portal/campaigns` | nicht ausgeführt |
| 2. Interesse (`interesse`) | fiktive Creator-Rolle | `POST /v1/portal/interests` | nicht ausgeführt |
| 3. Musteranfrage (`musteranfrage`) | fiktive Creator-Rolle | `POST /v1/portal/sample-requests` | nicht ausgeführt |
| 4. Entscheidung (`entscheidung`) | fiktive Händlerrolle | `POST /v1/portal/decisions` | nicht ausgeführt |
| 5. Videolink (`videolink`) | fiktive Creator-Rolle | `POST /v1/portal/video-links` | nicht ausgeführt |
| 6. Feedback (`feedback`) | fiktive Händlerrolle | `POST /v1/portal/feedback-items` | nicht ausgeführt |

Sobald der Betrieb fiktive, zeitlich begrenzte Identitäten und Scopes auf Staging vergibt, kann derselbe Ablauf einmal nachgezogen und diese Tabelle um Status und fiktive Ressourcen-IDs ergänzt werden. Keys gehören auch dann nicht in das Repo.

## Ergebnis

Beobachtet auf Staging am SHA `6a27bc9e4b40cc1ef7ca39a64b47dbc8f42adc27` (29.11.2026, 03:15:43–03:15:50 Europe/Berlin):

- T3 und T4 sind in diesem Deploy enthalten und öffentlich prüfbar (`/ready` 200, `/portal` und `/portal/creators` 200 mit T4-Sicherheitsheadern).
- Geschützte API-Routen ohne Key liefern 401 in der dokumentierten ErrorBody. Ein `POST` auf den Kampagnen-Endpunkt ohne Key ebenfalls 401.
- 403 (fehlender Scope) und die sechs Kernschritte mit getrennten fiktiven Rollen wurden in diesem Fenster auf Staging nicht durchlaufen.
- Kein Production-Deploy, keine echten Nutzer, keine Kostenposition in diesem Nachweis, keine Dauerlast, keine Cronjobs.

Abnahme: Mira Sommer (Technik).
