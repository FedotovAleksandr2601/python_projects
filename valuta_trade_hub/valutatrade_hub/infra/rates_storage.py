from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional


DATA_DIR = Path("data")
RATES_FILE = DATA_DIR / "rates.json"


@dataclass
class Rates:
    base: str
    updated_at: datetime
    ttl_seconds: int
    rates: Dict[str, float]


class RatesNotFoundError(Exception):
    pass


def load_rates() -> Rates:
    if not RATES_FILE.exists():
        raise RatesNotFoundError("Rates file not found.")

    with RATES_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    updated_at = datetime.fromisoformat(data["updated_at"])
    return Rates(
        base=data["base"].upper(),
        updated_at=updated_at,
        ttl_seconds=int(data.get("ttl_seconds", 0)),
        rates={code.upper(): float(value) for code, value in data["rates"].items()},
    )


def is_expired(rates: Rates, now: Optional[datetime] = None) -> bool:
    if rates.ttl_seconds <= 0:
        return False

    now = now or datetime.now(timezone.utc)
    age = (now - rates.updated_at).total_seconds()
    return age > rates.ttl_seconds
