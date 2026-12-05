# ADR-0009: Migration und Kompatibilität

- Status: Accepted
- Datum: 2026-11-27
- Entscheider: CEO

## Kontext

Die V1-Verträge stehen in [../DATA_MODEL.md](../DATA_MODEL.md) und
[../API_SPECIFICATION.md](../API_SPECIFICATION.md). Die Foundation definiert sie,
bevor die Infrastructure sie umsetzt.

[ADR-0001](0001-postgresql-on-railway.md) legt eine PostgreSQL-Datenbank fest.
[ADR-0003](0003-single-assignment-authority.md) verbietet einen zweiten Eigentümer.
Eine Migration ist eine Änderung dieser einen Datenbank, kein paralleles Schema
mit eigener Wahrheit.

Die Kompatibilitätsstrategie regelt, wie Datenbankänderungen ausgerollt werden und
wie lange eine abgelöste API-Fassung verfügbar bleibt.
[ADR-0002](0002-python-fastapi.md) legt den Stack fest.

### Ausgangsstand des Vorschlags (2026-11-10)

- Das Skelett (GF-006) hat eine Alembic-Revision, die `schema_meta` anlegt.
  GF-008 legt zusätzlich die Tabelle `credentials` an. Das Upgrade fügt nur
  diese Tabelle hinzu und lässt `schema_meta` unverändert. Die
  Kompatibilitätsstrategie dieses ADR bleibt davon unberührt.
  `migrations/env.py` setzt weder `lock_timeout` noch `statement_timeout`.
  `tests/test_migration.py` prüft `upgrade head` und dass `credentials`
  additiv ist und auf Revision `0001` zurückgenommen werden kann.
- Migrationen laufen beim Start des Containers nicht (Dockerfile `CMD`).
- [../API_SPECIFICATION.md](../API_SPECIFICATION.md): Pfadpräfix `/v1`, eine
  inkompatible Änderung heißt `/v2`. Innerhalb von `/v1` kommen nur optionale
  Felder hinzu. CI prüft die OpenAPI-Datei auf Gültigkeit, nicht auf Breaking Changes.
- Die Railway-Umgebung `staging` ([ADR-0005](0005-railway-environments.md))
  deployt jeden Commit auf `main` automatisch, ohne auf CI zu warten. Kein
  Pre-Deploy-Command, kein Healthcheck-Pfad, keine Overlap-Einstellung (gelesen
  am 2026-11-10). Ob `schema_meta` in `staging` angelegt ist, ist NICHT VERIFIZIERT.

### Fakten aus Primärquellen

- Parallel Change (Expand/Contract) zerlegt eine inkompatible Änderung in
  expand, migrate und contract.
  ([Fowler: ParallelChange](https://martinfowler.com/bliki/ParallelChange.html))
- Alembic Autogenerate erkennt keine Umbenennungen und nicht alle Constraints.
  Kandidaten sind manuell zu prüfen.
  ([Alembic Autogenerate](https://alembic.sqlalchemy.org/en/latest/autogenerate.html))
  DDL außerhalb einer Transaktion geht mit `autocommit_block()`
  ([Alembic Runtime](https://alembic.sqlalchemy.org/en/latest/api/runtime.html)).
- `CREATE INDEX CONCURRENTLY` darf nicht in einem Transaktionsblock laufen.
  ([PostgreSQL CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html))
  `lock_timeout` ist standardmäßig aus.
  ([PostgreSQL Client Config](https://www.postgresql.org/docs/current/runtime-config-client.html))
  `ADD CONSTRAINT … NOT VALID` überspringt den Scan bestehender Zeilen.
  ([PostgreSQL ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html))
- Railway Pre-Deploy-Command: eigener Container zwischen Build und Deploy, kein
  Retry, standardmäßig ohne Zeitlimit, Timeout von 1 bis 3600 s einstellbar.
  ([Railway Pre-Deploy](https://docs.railway.com/deployments/pre-deploy-command))
- Railway Healthcheck schaltet erst nach einer 2xx-Antwort um (Default 300 s).
  ([Railway Healthchecks](https://docs.railway.com/deployments/healthchecks))
  Overlap und Draining sind einstellbar.
  ([Railway Teardown](https://docs.railway.com/deployments/deployment-teardown))
- Railway „Wait for CI“ hält Deployments, bis die Workflows fertig sind. Für
  Pflichtschritte wie Migrationen rät Railway, sich nicht allein darauf zu verlassen.
  ([Railway Autodeploys](https://docs.railway.com/deployments/github-autodeploys))
- Ein Railway-Rollback stellt Image und Variablen wieder her, nicht die Datenbank.
  ([Railway Deployment Actions](https://docs.railway.com/deployments/deployment-actions))
- `Deprecation`-Header ([RFC 9745](https://www.rfc-editor.org/rfc/rfc9745)) und
  `Sunset`-Header ([RFC 8594](https://www.rfc-editor.org/rfc/rfc8594)). Der
  Sunset-Zeitpunkt darf nicht vor dem Deprecation-Zeitpunkt liegen.
- oasdiff meldet Breaking Changes zwischen zwei OpenAPI-Fassungen als ERR oder WARN.
  ([oasdiff](https://github.com/oasdiff/oasdiff))

### Annahmen (getrennt von den Fakten)

- A1: Railway läuft im Plan Free (höchstens 1 Replica je Service, Image-Retention
  24 h laut [Railway Plans](https://docs.railway.com/pricing/plans)). Übermittelt
  vom Head of Engineering, vom CEO nicht bestätigt. NICHT VERIFIZIERT. Ob Overlap
  mit dem Replica-Limit des Plans Free funktioniert, ist NICHT VERIFIZIERT.

## Entscheidung

Entschieden. Die folgenden sieben Zielstandards gelten gemäß dem
[CEO-Beschluss CEO-HFT-20261127-01 vom 27.11.2026](https://github.com/tiktokagentur-art/gmv-foundation/issues/164#issuecomment-7207723106)
auch nach dem Exit-Beschluss CEO-HM-EXIT-20261128-01.

1. Datenbankänderungen folgen Expand/Contract.
2. Migrationen folgen Roll-forward. Verlorene Daten werden ausschließlich aus
   einem Backup wiederhergestellt. [ADR-0006](0006-backup-retention-rpo-rto.md)
   bleibt `Proposed`.
3. Jede Migrationsausführung erfordert eine explizite Autorisierung. Die
   Ausführungs- und Release-Rolle bleibt in
   [ADR-0011](0011-release-rollback-authority.md) offen.
4. Eine API-Fassung wird mindestens 90 Tage vor ihrer Abschaltung abgekündigt.
   Die API verwendet dafür `Deprecation` und `Sunset`.
5. In V1 ist keine Downtime geplant.
6. In Migrationen gilt ein `lock_timeout` von 5 s.
7. Für Pre-Deploy gilt ein Timeout von 300 s als Zielstandard. Die
   Konfiguration des Railway-Werts gehört zur späteren Umsetzung.

### Offene technische Validierung

Die technische Validierung der Zielstandards steht aus. Dazu gehören die
Kompatibilität während der Schemaänderung, der Betrieb ohne geplante Downtime
und das Verhalten bei Erreichen der beiden Timeouts.

## Konsequenzen

- `schema_meta` ist ein Infrastrukturmarker der einen Datenbank, kein fachlicher Vertrag.
- Kompatibilität ist eine Eigenschaft des Vertrags, nicht ein Verhalten, das jeder Client für sich definiert.

## Alternativen

| Option | Vorteil | Nachteil |
| --- | --- | --- |
| Expand/Contract, Roll-forward | Schema mit der App-Vorversion vereinbar, keine Downgrade-Pflege | mehr Schritte je Änderung |
| Downgrade-Skripte je Revision | scheinbar einfacher Rückweg | Datenverlust bei Drop, selten getestet |
| Migration beim Containerstart | keine Plattformfunktion nötig | jede Replica migriert, Abbruch blockiert den Start |
| API-Version per Header statt Pfad | feinere Steuerung | widerspricht dem bestehenden `/v1`-Vertrag |

## Bezug

- [ADR-0001](0001-postgresql-on-railway.md)
- [ADR-0002](0002-python-fastapi.md)
- [ADR-0003](0003-single-assignment-authority.md)
- [ADR-0005](0005-railway-environments.md)
- [ADR-0006](0006-backup-retention-rpo-rto.md)
- [ADR-0010](0010-slo-alerting-incident.md)
- [ADR-0011](0011-release-rollback-authority.md)
