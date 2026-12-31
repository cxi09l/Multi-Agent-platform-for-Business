# YRVAL OS

An open-source workspace for coordinating AI agents across business departments. **v0.2 is a local prototype** for testing with sample data. English and Russian are included. [Русское руководство](README.ru.md)

![YRVAL OS setup wizard](docs/setup.png)

## Run locally

Use Python with SQLite and scrypt support (3.13 recommended). No pip packages are needed.

```sh
python workspace.py
```

Or use Docker Compose with a persistent data volume.

```sh
docker compose up --build
```

Open [the workspace](http://127.0.0.1:8765/). Choose your language, name your organization, create the owner account and select departments and starter agents. The first completed setup claims the installation. Keep access local. An existing v0.1 history is imported for the owner at setup.

## Try it without API credits

Leave the model blank. Open Dashboard and run the [sample CSV](static/sample.csv). Six metrics show two regressions. New deals fell from 45 to 43 and response time rose from 12 to 18 minutes. Filter to Marketing to see both metrics improving. Upload UTF-8 CSV using the same headers, comma delimiters, decimal points and up/down targets. Limit 48 KB, 100 records, 8 departments.

## Connect a model

Use one organization-wide Chat Completions endpoint. Set AI_ENDPOINT before starting the server to override the default https://api.openai.com/v1/chat/completions. Use a trusted HTTPS endpoint or a local test provider. Set AI_MODEL and AI_KEY in the process environment or enter a model ID and key during setup. The saved model ID overrides AI_MODEL. A key entered in the UI is held in memory until restart. Keep secrets out of the repository.

Each selected agent receives its instructions, the common request and, if enabled, only the matching department's CSV metrics. Department names must match exactly. A coordinator receives the individual replies and summarizes them. N agents use up to N+1 potentially billable calls. AI-assisted instruction drafting uses one call. Verify generated text before relying on it.

## Accounts and limits

- Owners manage the provider and custom roles. Administrators manage agents and invite employees or guests. Executives manage agents. Department heads and employees run tasks. Guests have read-only access to the agent list and their own reports.
- Invitations are email-bound single-use links valid for 48 hours. Share them manually in a private channel. No email delivery or identity verification is included. Loopback links work on the host machine only. Use separate browser profiles for local testing.
- History is scoped by account. The UI lists the last 20 reports. SQLite stores reports in plaintext under data/. The database retains earlier records. Agent definitions are shared. Roles do not isolate departments or restrict agents by department.
- Do not expose this prototype to the internet or a corporate network. It lacks production TLS, login throttling, password recovery, access auditing and enterprise tenant isolation. Use synthetic data. Do not start the old v0.1 service alongside this release.

## Development

Run `python -m unittest -v`. See [architecture and roadmap](SPEC.md). Code is available under the [MIT license](LICENSE). Deployment and support can be provided independently.
