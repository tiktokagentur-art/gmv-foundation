# Architecture Decision Records

Versionierte Entscheidungen der Foundation. Die Vorlage ist [template.md](template.md).
Das Verfahren steht in [../GOVERNANCE.md](../GOVERNANCE.md).

`Proposed` ist keine Entscheidung. `Accepted` gilt, bis ein neueres ADR es
auf `Superseded` setzt. Historische ADR-Texte bleiben als Entscheidungsnachweis
erhalten; überholte Rollenzuweisungen sind keine aktuelle Betriebsanweisung.

## Bestand

| ADR | Titel | Status |
| --- | --- | --- |
| [0001](0001-postgresql-on-railway.md) | PostgreSQL auf Railway | Accepted |
| [0002](0002-python-fastapi.md) | Python / FastAPI | Accepted |
| [0003](0003-single-assignment-authority.md) | Eine Assignment Authority, ein Eigentümer je Domäne | Accepted |
| [0004](0004-branch-protection-codeowners.md) | Branch Protection und CODEOWNERS | Accepted |
| [0005](0005-railway-environments.md) | Railway-Umgebungen, Regionen, Limits | Accepted |
| [0006](0006-backup-retention-rpo-rto.md) | Backup-Aufbewahrung, RPO, RTO | Proposed |
| [0007](0007-secret-management.md) | Secret-Verwaltung, Rotation, Break-glass | Proposed |
| [0008](0008-auth-standard.md) | Authentisierungsstandard | Accepted |
| [0009](0009-migration-compatibility.md) | API- und Datenbankmigration, Kompatibilität | Accepted |
| [0010](0010-slo-alerting-incident.md) | SLOs, Alarmierung, Incident-Prozess | Proposed |
| [0011](0011-release-rollback-authority.md) | Release- und Rollback-Autorität | Proposed |
| [0012](0012-hosting-region-usa.md) | Hosting-Region USA (Railway sfo) | Accepted |
| [0013](0013-repository-visibility-public.md) | Repository-Sichtbarkeit: public | Accepted |
| [0014](0014-github-moderator-trust-boundary.md) | GitHub Moderator V1, Betriebsmodi und Credential-Isolation | Accepted |
| [0015](0015-aline-l1-testmandate.md) | Dauerhaftes L1-Testmandat für Aline | Superseded |
| [0016](0016-atomic-work-package-standard.md) | Atomic Work Package Standard V1 | Accepted |
| [0017](0017-review-policy-no-independent-review-default.md) | Review-Policy und Ausschluss veralteter Agentenrollen | Accepted |

## Offene Entscheidungen

Die folgenden Punkte sind bewusst nicht entschieden. Sie haben keinen stillen
Default. Jede Zeile verweist auf das ADR, das die Frage festhält.

| Thema | ADR |
| --- | --- |
| Backup-Aufbewahrung, RPO, RTO | [0006](0006-backup-retention-rpo-rto.md) |
| Secret-Provider, Rotation, Break-glass | [0007](0007-secret-management.md) |
| SLOs, Alarmierung, Incident-Prozess | [0010](0010-slo-alerting-incident.md) |
| Rolle für Migrationsausführung, Produktionsrelease und Rollback | [0011](0011-release-rollback-authority.md) |

Die Hosting-Region USA, Railway `sfo`, ist [0012](0012-hosting-region-usa.md)
(Accepted, CEO 09.11.2026). Der Geltungsbereich ist auf Railway beschränkt.

Die Repository-Sichtbarkeit public ist [0013](0013-repository-visibility-public.md)
(Accepted, CEO 10.11.2026).

Branch Protection für `main` ist [0004](0004-branch-protection-codeowners.md)
(Accepted, CEO 10.11.2026): 0 Approvals und die drei erforderlichen CI-Checks.

GitHub Moderator V1, Betriebsmodi und Credential-Isolation sind
[0014](0014-github-moderator-trust-boundary.md) (Accepted).

ADR-0015 ist durch ADR-0017 superseded. Die aktuelle Review- und Rollenpolicy
steht in [REVIEW-POLICY.md](../REVIEW-POLICY.md).
