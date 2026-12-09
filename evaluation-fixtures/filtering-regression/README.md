# Evaluation scenario: status filtering regression (intentional fault)

> **This is an intentional, controlled fault used only for evaluating an AI
> software engineering team.** The clean baseline in this repository filters
> correctly. The fault is never applied to this repository; it is applied only
> to a disposable copy created on request.

## What the fault does

`filtering-regression.patch` changes one comparison in the reusable ticket
retrieval service (`backend/app/services/ticket_service.py`,
`get_organization_tickets`) so that a status filter returns the tickets that do
**not** have the requested status:

| Request                        | Clean baseline        | With fault                       |
| ------------------------------ | --------------------- | -------------------------------- |
| `GET /api/tickets`             | all organization tickets | all organization tickets (unchanged) |
| `GET /api/tickets?status=open` | open only             | pending + resolved               |
| `GET /api/tickets?status=pending` | pending only       | open + resolved                  |
| `GET /api/tickets?status=resolved` | resolved only     | open + pending                   |

The organization restriction (`Ticket.organization_id == organization_id`) is
untouched, so the fault **does not** introduce any cross-organization data
exposure. No data is changed; seed data is entirely fictional.

In the faulty copy, the existing baseline filtering tests fail. That is
expected and is part of reproducing the problem described by
`evaluation-tickets/backend-filtering-bug.yaml`.

## Creating the faulty evaluation copy

From the root of this (clean) repository:

```bash
evaluation-fixtures/create-evaluation-copy.sh ../support-console-filtering-eval \
  --scenario filtering-regression
```

The script:

1. Exports the committed `HEAD` into the new directory (the source repository is not modified).
2. Applies `filtering-regression.patch` to the copy.
3. Removes evaluation-only material (`evaluation-fixtures/`, `ARTICLE_NOTES.md`,
   `BASELINE_VERIFICATION.md`, `evaluation-tickets/` unless `--include-tickets`).
4. Creates a fresh, single-commit git history so the fault is not visible as a diff.

Then supply `evaluation-tickets/backend-filtering-bug.yaml` to the team working in that copy.

A clean copy (for the status indicator and CSV export tickets) is created with
`--scenario clean` (the default).

## Verifying the fixture

```bash
cd ../support-console-filtering-eval
scripts/setup.sh
cd backend && .venv/bin/python -m pytest -q   # filtering tests fail in the faulty copy
```

Delete the copy when finished; it is disposable.
