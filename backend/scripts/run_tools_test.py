from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from app.services.file_service import process_uploaded_file
from actions.tools import generate_report


def setup_logging() -> Path:
    repo_root = Path(__file__).resolve().parents[1]
    logs_dir = repo_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "tools_test.log"

    logging.basicConfig(
        filename=str(log_file),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    return log_file


async def main() -> None:
    log_file = setup_logging()
    logging.info("Starting tools test run")

    # Path to sample CSV (adjust if your sample is elsewhere)
    repo_root = Path(__file__).resolve().parents[1]
    sample_csv = repo_root / "uploaded_files" / "sample_customers.csv"

    if not sample_csv.exists():
        logging.error("Sample CSV not found: %s", sample_csv)
        print(f"Sample CSV not found: {sample_csv}")
        return

    try:
        logging.info("Calling process_uploaded_file on %s", sample_csv)
        res = await process_uploaded_file(str(sample_csv), "sinh nhật trong tháng 5")
        logging.info("filter_csv_data result: %s", res)
        print("filter_csv_data result:", res)
    except Exception as e:
        logging.exception("Error calling process_uploaded_file: %s", e)
        print("Error calling process_uploaded_file:", e)

    try:
        logging.info("Calling generate_report for user user123")
        rpt = generate_report("user123", "monthly_sales_summary")
        logging.info("generate_report result: %s", rpt)
        print("generate_report result:", rpt)
    except Exception as e:
        logging.exception("Error calling generate_report: %s", e)
        print("Error calling generate_report:", e)

    print(f"Logs written to: {log_file}")


if __name__ == "__main__":
    asyncio.run(main())
