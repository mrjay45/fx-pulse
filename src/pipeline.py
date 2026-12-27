from src.extract import fetch_fx_rates
from src.validate import validate_fx_rates
from src.load import save_to_csv, save_to_postgres
from src.logger import get_logger

logger = get_logger("pipeline")


def run_pipeline() -> None:
    logger.info("=== FX-Pulse pipeline started ===")
    raw_rows = fetch_fx_rates()
    clean_rows = validate_fx_rates(raw_rows)
    save_to_csv(clean_rows)
    save_to_postgres(clean_rows)
    logger.info("=== FX-Pulse pipeline completed ===")


if __name__ == "__main__":
    run_pipeline()
