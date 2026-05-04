from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Any

from langchain.tools import tool

from app.services import file_service
from app.utils.logger import logger


@tool("filter_csv_data", description=(
    "Filter rows from a CSV/XLSX file using a simple natural-language condition. "
    "The function accepts two string parameters: `file_path` (absolute or relative path to the file) "
    "and `condition` (short natural-language instruction in Vietnamese or English describing the filter). "
    "Return value is a JSON-compatible dict with keys: `processed_path` (string or null), `rows` (int or null), and `message` (string)."
))
def filter_csv_data(file_path: str, condition: str) -> Dict[str, Any]:
    """
    Filter rows from a CSV/XLSX file according to a short natural-language condition.

    This tool is intended to be called by the agent when the LLM decides that a dataset
    needs to be filtered as part of a user's request (for example: "sinh nhật trong tháng 5",
    "đã từng mua sản phẩm X", "email contains @gmail.com"). The LLM should provide a concise
    `condition` string that the underlying filter processor can understand.

    Args:
        file_path (str): Path to the CSV or Excel file to process. Can be absolute or workspace-relative.
        condition (str): Short natural-language condition describing the filter to apply. Examples:
            - "sinh nhật trong tháng 5"
            - "mua sản phẩm X"
            - "@gmail.com"

    Returns:
        Dict[str, Any]: A JSON-serializable dict with the following keys:
            - `processed_path` (str | None): Path to the filtered output file (Excel), or None on failure.
            - `rows` (int | None): Number of rows in the filtered result, or None on failure.
            - `message` (str): Short human-readable status or error message.

    Notes for the LLM:
        - Call this tool when you need the code to actually filter a tabular file and return the
          filtered file path and row count. Do not call if the user only asks for an explanation.
        - Keep `condition` compact. The backend understands Vietnamese phrases like
          "sinh nhật trong tháng 5", "đã từng mua sản phẩm X", or simple domain filters like "@gmail.com".
    """
    try:
        # Normalize path relative to project root if needed
        fp = Path(file_path)
        if not fp.exists():
            # Try relative to repository root
            repo_root = Path(__file__).resolve().parents[2]
            fp = (repo_root / file_path).resolve()

        if not fp.exists():
            return {"processed_path": None, "rows": None, "message": f"File not found: {file_path}"}

        # Delegate to existing file_service logic which already understands simple Vietnamese conditions
        result = file_service.process_uploaded_file(str(fp), condition)

        # file_service.process_uploaded_file is async in this codebase. If the result is a coroutine, run it.
        if hasattr(result, "__await__"):
            import asyncio

            result = asyncio.get_event_loop().run_until_complete(result)

        return result

    except Exception as e:  # pragma: no cover - defensive
        logger.exception("filter_csv_data failed")
        return {"processed_path": None, "rows": None, "message": f"Exception: {e}"}


@tool("generate_report", description=(
    "Generate a small report file for a user. Parameters: `user_id` and `report_type`. "
    "Return a dict with keys: `report_path`, `report_type`, `message`."
))
def generate_report(user_id: str, report_type: str) -> Dict[str, Any]:
    """
    Generate a report for a given user and report type.

    This tool is intended to be called when the LLM decides that an actionable report should
    be created (for example: "monthly_sales_summary", "onboarding_checklist"). The function
    will create a simple CSV report in the `uploaded_files/reports/` folder and return the path.

    Args:
        user_id (str): Identifier of the user the report concerns. Can be an internal user id or email.
        report_type (str): Short identifier for the report template. Examples: "monthly_sales_summary", "activity_log".

    Returns:
        Dict[str, Any]: A JSON-serializable dict with keys:
            - `report_path` (str | None): Path to the generated report file, or None on failure.
            - `report_type` (str): Echo of the requested report_type.
            - `message` (str): Status or error message.

    Notes for the LLM:
        - Use this tool when you want the backend to create a tangible artifact (a CSV/Excel file)
          that can be downloaded or attached to messages.
        - Keep `report_type` concise; the backend will choose a simple template if it recognizes the type.
    """
    try:
        repo_root = Path(__file__).resolve().parents[2]
        reports_dir = repo_root / "uploaded_files" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        # Define a simple CSV content based on report_type
        import csv

        filename = f"report_{report_type}_{user_id}.csv"
        out_path = reports_dir / filename

        # Simple templated rows
        if report_type == "monthly_sales_summary":
            rows = [
                ["user_id", "month", "total_sales"],
                [user_id, "2026-04", "12345"],
            ]
        elif report_type == "onboarding_checklist":
            rows = [
                ["user_id", "item", "status"],
                [user_id, "create_account", "done"],
                [user_id, "orientation", "pending"],
            ]
        else:
            rows = [["user_id", "note"], [user_id, f"Generated generic {report_type}"]]

        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(rows)

        return {"report_path": str(out_path), "report_type": report_type, "message": "OK"}

    except Exception as e:  # pragma: no cover - defensive
        logger.exception("generate_report failed")
        return {"report_path": None, "report_type": report_type, "message": f"Exception: {e}"}
