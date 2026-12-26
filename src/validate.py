from datetime import date
from decimal import Decimal
from src.logger import get_logger

logger = get_logger("validate")
EXPECTED_QUOTES = {"USD", "EUR", "GBP", "AED", "JPY"}
REQUIRED_KEY = {"date", "base", "quote", "rate"}


def validate_fx_rates(rows: list[dict]) -> list[dict]:
    if not rows:
        logger.error("DQ FAILED: API returned an empty list")
        raise ValueError("Empty FX payload received")

    seen_quotes = set()
    today_str = date.today().isoformat()

    for idx, row in enumerate(rows):
        missing_keys = REQUIRED_KEY - set(row.keys())
        if missing_keys:
            logger.error(f"DQ FAILED at row {idx}: Missing keys {missing_keys}")
            raise ValueError(f"Schema drift detected: missing {missing_keys}")

        rate = row["rate"]
        if rate is None or not isinstance(rate, (Decimal, int, float)) or rate <= 0:
            logger.error(f"DQ FAILED for {row.get('quote')}: Invalid rate '{rate}'")
            raise ValueError(f"Invalid rate for {row.get('quote')}: {rate}")

        seen_quotes.add(row["quote"].upper())
        if row["date"] < today_str:
            logger.warning(
                f"STALE DATA WARNINGl {rows['quote']} rate is from {row['date']} (today is {today_str})"
                "NOrmal on weekends/holidays"
            )

    missing_quotes = EXPECTED_QUOTES - seen_quotes
    if missing_quotes:
        logger.error(f"DQ FAILED: Missing expected currencies: {missing_quotes}")
        raise ValueError(f"Missing currencies: {missing_quotes}")

    logger.info(
        f"DQ PASSED: {len(rows)} rows validate successful for quotes {sorted(seen_quotes)}"
    )
    return rows
