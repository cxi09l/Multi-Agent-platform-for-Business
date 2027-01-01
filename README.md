<p align="center"><img src="static/mark.svg" width="82" alt="YRVAL monogram"></p>

<h1 align="center">YRVAL OS</h1>
<p align="center"><strong>Did last week's decision move the number?</strong><br>
A self-hosted workspace for weekly KPI reviews, decisions and AI-assisted analysis.</p>

<p align="center">v0.3 · Local preview · MIT · English / Русский</p>
<p align="center"><a href="README.ru.md">По-русски</a> · <a href="docs/guide.md">User guide</a> · <a href="docs/guide.ru.md">Руководство</a> · <a href="https://github.com/mad-126/Multi-Agent-platform-for-Business/issues">Issues</a></p>

![YRVAL OS dashboard showing four KPI trends and a decision register with separate execution and outcome columns](docs/operations.png)

## One decision, two Mondays

Support took **18 minutes** to respond. The target was **15**. You changed shift coverage and assigned a review for the following Monday. Marking that work complete tells you the schedule changed. Loading next week's numbers tells you whether the target was reached.

| New reading | Execution | Outcome against the original target |
| --- | --- | --- |
| 14 min | Done | On target |
| 17 min | Done | Off target |
| Missing | Done | Unverified |

YRVAL keeps the target that was in force when you made the decision. A change in the metric alone cannot establish what caused it.

## Explore the preview

Use Python 3.13 with SQLite and scrypt support. No third-party Python packages are required.

```sh
python workspace.py
```

Open [localhost](http://127.0.0.1:8765/) and choose **Explore demo workspace**. Switch between two weeks, open a metric and inspect its source. The read-only demo uses synthetic data in memory and needs no account or model key. For Docker, upgrades and a hands-on example, see the [guide](docs/guide.md).

## What's inside

- **Dashboard** · Compare the trend with an explicit target and inspect source rows.
- **Decisions** · Record the action, owner, due date and follow-up date. A matching import updates the outcome.
- **Data sources** · Map CSV columns, preview the import and reuse the mapping in the same browser.
- **AI assistant** · Ask about one metric or send a request to department agents. A coordinator summarizes available replies. Model calls are optional.

**Local preview.** Use synthetic data on a trusted machine. The first completed setup claims ownership. Data is stored locally without database encryption. Keep the service off shared networks. [Deployment limits](docs/guide.md#limits)

## The mark

The **Y** and **V** come from Yuriy Valeryevich. The right stroke reaches past the fork as an upward arrow, a nod to the Russian *урвать своё* — to seize your chance.

[MIT license](LICENSE)
