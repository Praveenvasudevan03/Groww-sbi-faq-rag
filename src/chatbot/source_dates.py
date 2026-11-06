
import json
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_last_updated_date():
    """Return the latest successful source-fetch date."""

    manifest_path = PROJECT_ROOT / "data" / "raw" / "manifest.json"

    if not manifest_path.exists():
        return "Unavailable"

    with manifest_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    successful_dates = []

    for record in records:
        if record.get("status") != "success":
            continue

        fetched_at = record.get("fetched_at")

        if fetched_at:
            successful_dates.append(
                datetime.fromisoformat(fetched_at)
            )

    if not successful_dates:
        return "Unavailable"

    latest_date = max(successful_dates)

    return latest_date.strftime("%-d %B %Y")


if __name__ == "__main__":
    print(
        "Last updated from sources:",
        get_last_updated_date()
    )
