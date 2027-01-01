# YRVAL OS 0.3 · User guide

[Русский](guide.ru.md) · [Home](../README.md)

## Local setup

Run `python workspace.py` from the repository root or use `docker compose up --build`. Use one method at a time. Open http://127.0.0.1:8765/ and stop the process with Ctrl+C. Compose uses its own persistent volume. The host data directory and the Docker volume are separate.

Before upgrading, stop v0.2 and back up the entire data directory or volume. Keep the same storage and project directory. New tables are created automatically. Accounts and old reports remain available. Historical reports are not converted into dated KPI observations.

Choose English or Russian. Use the demo for a read-only tour, or complete setup to create an owner with a password of 12–256 characters. For the sample below, include departments named exactly **Sales** and **Support**. Leave the model and invitation blank if not needed.

## Reproduce the two-week example

1. Download [week 1](../static/week1.csv) and [week 2](../static/week2.csv). Use the raw files. In **Data sources**, select week 1 and map the fields. Preview and confirm.
2. On Dashboard open Response. The 14 December reading is 18 minutes. Enter “Adjust shift coverage”, an owner, a due date of 2026-12-18 and review date 2026-12-21. Confirm once.
3. In Decisions complete the task. Its outcome is still unverified.
4. Import week 2. Response now reads 14 and meets the saved target. Deals rose from 43 to 47 yet missed the target of 48.
5. Expand the decision to check the original and follow-up records. Imported observations are append-only. A conflicting replacement rejects the batch. To repeat the walkthrough use a separate test installation.

## Data contract

Use UTF-8, simple unique headers, comma or semicolon separators, up to 100 KB and 500 rows per import. A comma decimal works in semicolon files. Column names may be mapped in the browser. The mapping is remembered per account and header layout. Only the first five new rows are previewed.

| Field | Meaning |
| --- | --- |
| department, branch | Exact department and branch names |
| metric, unit | Stable metric name and unit |
| period | Observation date YYYY-MM-DD. Use the same weekday each week |
| value, target | Numbers without thousands separators. Blank means unknown, zero is a reading |
| goal | up means at least the target. down means at most the target |

The four identity fields and the exact review date must match. A later change of target does not rewrite a decision. Trend compares consecutive available readings against the absolute previous value. Zero or missing baseline leaves percentage blank. Stale means the latest reading predates the newest date in the visible dataset. The line shows up to 12 observations in order, not elapsed time. The focus card picks the first current miss in data order.

## Permissions and models

Owners, administrators and executives can review all departments. Department heads can import and record decisions in their own department. Employees read their department's KPI ledger. Guests have no ledger access. A task owner is a text label, not a notification or an access grant. Branches are labels within departments. Personal assistant history remains private to the account. The activity log covers imports, decisions and completions.

Owners manage one shared Chat Completions provider. Set AI_ENDPOINT before startup to change the default https://api.openai.com/v1/chat/completions. Use a trusted endpoint. AI_MODEL can supply the initial model. The saved ID takes precedence. Entering a key in Settings keeps it in server memory until restart. Use AI_KEY in the process environment for persistence. Never commit credentials.

A KPI question sends up to two source records and the question after confirmation. The separate assistant uses the [legacy CSV](../static/sample.csv) with previous/current columns. Names must match when including CSV in AI mode. N selected agents can result in N+1 paid calls. A failed agent is marked in the report. Check claims against source data. Neither mode performs external business actions.

## Limits

Local preview with synthetic data only. Invitations are manual, single-use, email-bound links lasting 48 hours. Test on the same host with separate browser profiles. No email verification, password recovery, production TLS, login throttling, encrypted storage or tenant isolation. SQLite retains history. Do not expose this service to the internet or an office LAN.

Run tests with `python -m unittest -v`.
