# Assignment Authority pilot (BE-001)

Use an isolated PostgreSQL database and synthetic work items. The pilot has
one active slot across all app processes connected to that database. The
pilot routes are disabled by default.

1. With the isolated database selected via `DATABASE_URL`, apply
   `python -m alembic upgrade 0006`. The Railway predeploy revision remains
   pinned to the existing release baseline.
2. Issue separate short-lived workload keys using `python -m app.credentials
   issue --help`. Use a service identity for registering approved work and a
   worker identity for claiming it.
3. Set `GMV_ASSIGNMENT_PILOT_OPERATOR` to the service identity UUID. Set
   `GMV_ASSIGNMENT_PILOT_ENABLED=1` before starting the pilot app. The running
   app describes its pilot routes at `/openapi.json`.

All operations take a workload bearer key. Under
`/v1/assignment-pilot/work-items/{item_id}`:

| Request | Identity | Purpose |
| --- | --- | --- |
| `PUT` | Configured service | Register a previously approved decision, worker UUID, base SHA, isolated branch, exact file paths and expiry. Repeating the same mandate preserves state. |
| `GET` | Service or designated worker | Read mandate, scope, work item state, lease validity and WIP. |
| `POST /claim` | Designated worker | Obtain a lease and fencing token from the Control Plane. |
| `POST /actions` | Designated worker | Send `start`, `renew`, `release` or `result` with the current fencing token. |

The pilot dispatches no work and issues no budget. Branch, base SHA and file
scope are readback fields. A future executor must validate its actual checkout
and enforce the scope before performing writes. This pilot governs only the
assignment records and submitted results stored in its database.

Run `python -m pytest -q tests/test_assignment_pilot.py` against a disposable
database to verify HTTP authentication, concurrent WIP, readback after app
recreation, lease expiry and fencing.

To stop the pilot, disable the routes and restart every pilot app instance.
Revoke pilot credentials and keep the database and audit records for review.
A schema downgrade removes pilot state and audit records.
