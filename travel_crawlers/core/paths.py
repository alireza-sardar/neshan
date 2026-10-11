"""Keep agency data separate and retain existing source checkout archives."""

import os
from pathlib import Path


def agency_data_dir(slug: str) -> Path:
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for c in slug):
        raise ValueError("Agency slug must contain only lowercase letters, digits, '_' or '-'")
    configured = os.environ.get("TRAVEL_CRAWL_DATA_DIR")
    if configured:
        return Path(configured).expanduser().resolve() / slug
    source_root = Path(__file__).resolve().parents[2]
    root = source_root if (source_root / "pyproject.toml").is_file() else Path.cwd()
    return root / "var" / slug
