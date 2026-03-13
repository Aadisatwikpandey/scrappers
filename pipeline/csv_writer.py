import csv
import os
import tempfile

from config.settings import OUTPUT_DIR, OUTPUT_FILE
from scrapers.base import RawBusiness
from utils.logger import get_logger

log = get_logger("csv_writer")

HEADERS = ["business_name", "phone", "email", "city", "category", "source_platform"]


def write_csv(records: list[RawBusiness]):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

    # Atomic write: write to temp file, then rename
    fd, tmp_path = tempfile.mkstemp(dir=OUTPUT_DIR, suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
            for r in records:
                writer.writerow([
                    r.name,
                    r.phone,
                    r.email,
                    r.city,
                    r.category,
                    r.source_platform,
                ])
        os.replace(tmp_path, output_path)
        log.info("Wrote %d records to %s", len(records), output_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
