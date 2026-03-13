from difflib import SequenceMatcher

from config.settings import FUZZY_NAME_THRESHOLD
from scrapers.base import RawBusiness
from utils.logger import get_logger

log = get_logger("deduplicator")


def _name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _merge_records(existing: RawBusiness, new: RawBusiness) -> RawBusiness:
    if not existing.email and new.email:
        existing.email = new.email
    if not existing.address and new.address:
        existing.address = new.address

    existing_sources = set(existing.source_platform.split(","))
    new_sources = set(new.source_platform.split(","))
    existing.source_platform = ",".join(sorted(existing_sources | new_sources))
    return existing


def deduplicate(records: list[RawBusiness]) -> list[RawBusiness]:
    phone_index: dict[str, int] = {}
    unique: list[RawBusiness] = []

    for record in records:
        # Primary: exact phone match
        if record.phone in phone_index:
            idx = phone_index[record.phone]
            unique[idx] = _merge_records(unique[idx], record)
            continue

        # Secondary: fuzzy name match within same city
        found_dup = False
        for i, existing in enumerate(unique):
            if existing.city.lower() != record.city.lower():
                continue
            if _name_similarity(existing.name, record.name) >= FUZZY_NAME_THRESHOLD:
                unique[i] = _merge_records(existing, record)
                found_dup = True
                break

        if not found_dup:
            phone_index[record.phone] = len(unique)
            unique.append(record)

    log.info("Deduplicated %d -> %d records", len(records), len(unique))
    return unique
