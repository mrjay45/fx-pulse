# FX-Pulse: Automated Daily Currency Exchange Rate Pipeline

An end-to-end, idempotent ETL pipeline that fetches daily INR foreign exchange rates (`USD`, `EUR`, `GBP`, `AED`, `JPY`) from the **Frankfurter v2 API**, validates data quality, stores records in both a **CSV ledger** and **Supabase PostgreSQL**, and runs automatically every morning via **GitHub Actions**.

## Architecture

`Frankfurter v2 API` → `Python Extract (Decimal + Retry)` → `Data Quality Gate` → `Idempotent Load (CSV + Supabase UPSERT)` → `Structured Logging` → `GitHub Actions Cron (09:00 IST)`

## Key Engineering Features
- **Money-Safe Precision:** Parses JSON floats as exact `Decimal` types at ingestion (`parse_float=Decimal`) to prevent binary floating-point rounding drift.
- **Idempotent Loads:** Re-running the pipeline multiple times on the same date never creates duplicates—enforced via `PRIMARY KEY (rate_date, base, quote)` + `ON CONFLICT DO UPDATE` in PostgreSQL and key-based deduplication in CSV.
- **Data Quality Gate:** Checks non-empty payloads, schema integrity, positive numeric rates, expected currency coverage, and flags stale weekend/holiday API responses.
- **Observability:** Dual-layer logging via Python's `logging` module (`logs/pipeline.log`) and an append-only `pipeline_audit_log` table in PostgreSQL.
- **Analytical SQL Layer:** Includes `sql/analytics_views.sql` with CTEs and Window Functions (`LAG()`, `AVG() OVER`) for daily % change and 7-day rolling averages.

## Tech Stack
Python 3.12 · PostgreSQL (Supabase) · SQL (CTEs & Window Functions) · GitHub Actions · `requests` · `psycopg2` · `logging`

## Local Setup
```bash
git clone [https://github.com/mrjay45/fx-pulse.git](https://github.com/mrjay45/fx-pulse.git)
cd fx-pulse
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Add SUPABASE_DB_URL to .env
python -m src.pipeline