import re

from scrapers.base import RawBusiness
from utils.logger import get_logger

log = get_logger("validator")

INDIAN_PHONE_RE = re.compile(r"^[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


def is_valid_phone(phone: str) -> bool:
    return bool(INDIAN_PHONE_RE.match(phone))


def is_valid_email(email: str) -> bool:
    if not email:
        return True  # email is optional
    return bool(EMAIL_RE.match(email))


def validate_record(record: RawBusiness) -> bool:
    if record.has_website:
        return False

    record.phone = normalize_phone(record.phone)
    if not is_valid_phone(record.phone):
        return False

    if not record.name.strip():
        return False

    if record.email and not is_valid_email(record.email):
        record.email = ""

    return True


def filter_records(records: list[RawBusiness]) -> list[RawBusiness]:
    valid = []
    for r in records:
        if validate_record(r):
            valid.append(r)
    log.info("Validated %d / %d records", len(valid), len(records))
    return valid
