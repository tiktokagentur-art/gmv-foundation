# ADR-0016: Portal-Workload-Scope-Vergabe

- Status: Accepted
- Datum: 2026-12-14
- Entscheider: CEO Petrus
- Geltungsbereich: Portal-Workload-Identitäten und Scope-Zuweisungen

## Kontext

[ADR-0008](0008-auth-standard.md) entscheidet die Authentisierung von Workloads. Die Portal-Scopes aus Migration 0004 ergänzen die Autorisierung einer Workload-Identität. Diese konkrete Vergabe- und Entzugsautorität ist eine eigenständige Sicherheitsentscheidung und wird deshalb als eigenes ADR dokumentiert, statt den bereits akzeptierten Authentisierungsstandard nachträglich umzuschreiben.

Der CEO-Auftrag und die Entscheidung sind in [GitHub #175](https://github.com/tiktokagentur-art/gmv-foundation/issues/175) festgehalten. Die technische Umsetzung aus #174 bleibt unverändert.

## Entscheidung

Entschieden. Ausschließlich CEO Petrus darf die Vergabe oder den Entzug eines Portal-Scopes für eine nicht-fiktive Workload-Identität ausdrücklich freigeben. Die Freigabe ist vor der Änderung nachvollziehbar zu dokumentieren.

### Autorität und Durchsetzung

- Die Anwendung liest die in `portal_workload_scopes` gespeicherten Scopes ausschließlich zur Autorisierung. Sie vergibt und entzieht keine Scopes selbst.
- Eine fehlende Scope-Zeile bedeutet verweigerten Zugriff (default deny).
- `portal.read`, `portal.write` und `portal.admin` sind unabhängige Scopes. `portal.admin` ersetzt weder Lese- noch Schreibberechtigung.
- Migrationen und Seeds vergeben keine Scopes an reale Identitäten.
- Test-Helfer wie `grant_scopes` sind ausschließlich mit fiktiven Identitäten und synthetischen Daten zulässig. Sie sind kein betrieblicher Vergabeweg.

## Konsequenzen

- Die technische Implementierung und die Dokumentation müssen diese Zuständigkeit identisch abbilden.
- Es wird durch dieses ADR keine reale Identität berechtigt und kein Scope vergeben.
- Die Vergabe bleibt eine ausdrücklich freizugebende Einzelaktion; dieses ADR führt weder Self-Service noch automatische Grants ein.
- ADR-0008 bleibt unverändert und behält seine bestehende Entscheidung zur Workload-Authentisierung.

## Alternativen

Ein Nachtrag direkt in ADR-0008 wurde verworfen, weil dieses ADR bereits Accepted ist und eine neue Sicherheitsautorität eine eigenständige, nachvollziehbare Entscheidung verdient. Ein Verweis auf ADR-0016 erhält die Trennung zwischen Authentisierung und Portal-Autorisierung.

## Bezug

- [ADR-0008](0008-auth-standard.md)
- [ADR-0003](0003-single-assignment-authority.md)
- [Portal-Vertrag](../portal/vertrag.md)
- [GitHub #175](https://github.com/tiktokagentur-art/gmv-foundation/issues/175)
