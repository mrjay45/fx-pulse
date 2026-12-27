import time
from decimal import Decimal
import requests
from src.logger import get_logger

logger = get_logger("extract")

API_URL = "https://api.frankfurter.dev/v2/rates"
BASE_CURRENCY = "INR"
QUOTE_CURRENCIES = "USD,EUR,GBP,AED,JPY"


def fetch_fx_rates(max_retries: int = 3, timeout: int = 10) -> list[dict]:
    """Fetch latest FX rates using Decimal parsing and simple retry backoff."""
    params = {"base": BASE_CURRENCY, "quotes": QUOTE_CURRENCIES}

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(API_URL, params=params, timeout=timeout)
            response.raise_for_status()
            # Money-safe parsing: Decimal instead of float
            data = response.json(parse_float=Decimal)
            return data
        except (requests.Timeout, requests.ConnectionError) as exc:
            print(f"[Attempt {attempt}/{max_retries}] Network issue: {exc}")
            if attempt < max_retries:
                time.sleep(2**attempt)
            else:
                raise
        except requests.HTTPError as exc:
            print(f"HTTP error {response.status_code}: {exc}")
            raise


if __name__ == "__main__":
    rows = fetch_fx_rates()
    print(f"Fetched {len(rows)} rows:")
    for row in rows:
        logger.info(row)
