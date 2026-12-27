import csv
import os
from pathlib import Path
from datetime import datetime, timezone
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from src.logger import get_logger

load_dotenv()
logger = get_logger("load")

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
CSV_FILE = DATA_DIR / "fx_rates.csv"
FIELDNAMES = ["date", "base", "quote", "rate", "ingested_at"]


def save_to_csv(rows: list[dict]) -> int:
    """Idempotently append FX rates to data/fx_rates.csv, deduplicating on (date, base, quote)."""
    existing = {}
    if CSV_FILE.exists():
        with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = (row["date"], row["base"], row["quote"])
                existing[key] = row

    ingested_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for row in rows:
        key = (row["date"], row["base"], row["quote"])
        existing[key] = {
            "date": row["date"],
            "base": row["base"],
            "quote": row["quote"],
            "rate": str(row["rate"]),
            "ingested_at": ingested_at,
        }

    # Write sorted so git diffs stay clean
    sorted_rows = sorted(
        existing.values(), key=lambda r: (r["date"], r["base"], r["quote"])
    )
    with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(sorted_rows)

    logger.info(
        f"CSV LOAD PASSED: Saved {len(sorted_rows)} total unique rows to {CSV_FILE}."
    )
    return len(rows)


def save_to_postgres(rows: list[dict]) -> None:
    """Upsert FX rates into Supabase PostgreSQL using ON CONFLICT."""
    db_url = os.getenv("SUPABASE_DB_URL")
    if not db_url:
        logger.warning("SUPABASE_DB_URL not set — skipping PostgreSQL load (CSV only).")
        return

    ingested_at = datetime.now(timezone.utc)
    values = [(r["date"], r["base"], r["quote"], r["rate"], ingested_at) for r in rows]

    upsert_sql = """
        INSERT INTO fx_rates (rate_date, base, quote, rate, ingested_at)
        VALUES %s
        ON CONFLICT (rate_date, base, quote)
        DO UPDATE SET
            rate = EXCLUDED.rate,
            ingested_at = EXCLUDED.ingested_at;
    """

    with psycopg2.connect(db_url) as conn:
        with conn.cursor() as cur:
            execute_values(cur, upsert_sql, values)
            cur.execute(
                """
                INSERT INTO pipeline_audit_log (run_at, rows_processed, status, message)
                VALUES (%s, %s, %s, %s);
                """,
                (ingested_at, len(rows), "SUCCESS", "Daily FX upsert completed"),
            )
    logger.info(f"POSTGRES LOAD PASSED: Upserted {len(rows)} rows into Supabase.")
