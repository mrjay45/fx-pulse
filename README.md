# FX-Pulse

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-336791?style=flat-square&logo=postgresql&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Daily%20Cron-2088FF?style=flat-square&logo=github-actions&logoColor=white)
![Status](https://img.shields.io/badge/Pipeline-Automated%2009:00%20IST-2EA043?style=flat-square)

An automated, idempotent daily ETL pipeline that extracts foreign exchange rates (`INR` base → `USD`, `EUR`, `GBP`, `AED`, `JPY`), validates data quality, stores records across both a Bronze CSV ledger and **Supabase PostgreSQL**, and exposes analytical SQL views—scheduled to run every morning via **GitHub Actions**.

![FX-Pulse Architecture](assets/architecture.png)

---

## Why This Exists

Most beginner API projects fetch JSON once, dump it into a CSV with floating-point drift, and never touch it again. **FX-Pulse** was built to practice real production data engineering habits on a zero-cost stack:

- **Money-safe precision** instead of binary `float` rounding errors.
- **Idempotent loads** so re-running the pipeline never duplicates records.
- **Explicit data quality gates** before bad payloads touch storage.
- **Dual observability** (file logs + database audit table).
- **Hands-free automation** with secrets managed outside source control.

---

## How the Data Works (Example)

FX-Pulse pulls official daily reference exchange rates from the **[Frankfurter v2 API](https://api.frankfurter.dev/v2/rates)** (sourced from European Central Bank reference rates).

A single extracted record looks like:

```python
{'date': '2026-12-26', 'base': 'INR', 'quote': 'USD', 'rate': Decimal('0.010778')}
```

Because `base=INR`, this means **1 INR = 0.010778 USD**. Inverting it (`1 / 0.010778`) gives **≈ ₹92.78 per 1 USD**.

Parsing with `response.json(parse_float=Decimal)` ensures Python stores exact base-10 decimals from ingestion through PostgreSQL `NUMERIC(18, 6)`—avoiding binary float drift (e.g., `0.1 + 0.2 != 0.3`).

---

## Engineering Architecture

| Stage | Module | What It Does |
| :--- | :--- | :--- |
| **1. Extract** | `src/extract.py` | Calls Frankfurter v2 API with `Decimal` parsing, request timeouts, and exponential retry backoff. |
| **2. Validate** | `src/validate.py` | Runs DQ checks: non-empty payload, schema completeness, expected 5 quotes, positive rates, and weekend/holiday freshness warnings. |
| **3. Load** | `src/load.py` | Deduplicates and writes `data/fx_rates.csv`; upserts into Supabase PostgreSQL via `ON CONFLICT (rate_date, base, quote) DO UPDATE`. |
| **4. Log** | `src/logger.py` | Writes structured timestamped logs to both console and `logs/pipeline.log`, paired with an append-only `pipeline_audit_log` table in Postgres. |
| **5. Analyze** | `sql/analytics_views.sql` | Exposes `vw_fx_daily_metrics` using CTEs and Window Functions (`LAG()`, `AVG() OVER`) for daily % change and 7-day rolling averages. |
| **6. Automate** | `.github/workflows/daily_fx.yml` | Runs daily at `03:30 UTC` (`09:00 IST`) via GitHub Actions cron and commits updated CSV & logs back to the repo. |

---

## Project Structure

```text
fx-pulse/
├── .github/workflows/
│   └── daily_fx.yml        # Daily scheduled automation (09:00 IST)
├── assets/
│   └── architecture.png    # Pipeline architecture diagram
├── data/
│   └── fx_rates.csv        # Bronze idempotent CSV ledger
├── logs/
│   └── pipeline.log        # Structured execution logs
├── sql/
│   ├── schema.sql          # DDL for fx_rates & pipeline_audit_log (RLS enabled)
│   └── analytics_views.sql # CTE + Window Function view (vw_fx_daily_metrics)
├── src/
│   ├── extract.py          # API client with Decimal parsing & retries
│   ├── validate.py         # Data Quality validation gate
│   ├── load.py             # CSV & Supabase PostgreSQL upsert loader
│   ├── logger.py           # Dual console + file logger
│   └── pipeline.py         # Orchestration entry point
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Quick Start (Local)

```bash
# 1. Clone the repository
git clone [https://github.com/mrjay45/fx-pulse.git](https://github.com/mrjay45/fx-pulse.git)
cd fx-pulse

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variable (optional for CSV-only mode)
echo "SUPABASE_DB_URL=postgresql://..." > .env

# 5. Run the pipeline
python -m src.pipeline
```

> **Note:** Create the database tables once by running `sql/schema.sql` (and optionally `sql/analytics_views.sql`) in your Supabase SQL Editor with **Row Level Security (RLS)** enabled. If `SUPABASE_DB_URL` is not set, the pipeline gracefully runs in CSV-only mode and logs a warning.

---

## GitHub Actions Setup

To enable automated daily cloud runs:
1. Push this repo to GitHub.
2. Go to **Settings → Secrets and variables → Actions → New repository secret**.
3. Add **`SUPABASE_DB_URL`** with your Supabase Session Pooler URI.
4. Trigger **Daily FX-Pulse Pipeline** from the **Actions** tab to verify your first green run.

---

## Known Limitations & Next Upgrades

- **Anomaly Detection:** `src/validate.py` currently catches structural issues (nulls, missing currencies, negative rates, schema drift) and stale weekend dates. A planned upgrade is a **day-over-day spike check** (flagging any rate that moves more than ±5% vs. the previous recorded day).
- **Alerting:** Add optional Slack/Discord webhook notifications when a DQ gate or database load fails in GitHub Actions.

---

## License

This project is open source and available under the MIT License.