from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from valutatrade_hub.parser_service.config import get_parser_config


@dataclass
class CombinedRates:
    base: str
    updated_at: datetime
    rates: Dict[str, float]


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")

    with tmp_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    tmp_path.replace(path)


def save_current_rates(rates: CombinedRates, ttl_seconds: int) -> None:
    config = get_parser_config()

    # гарантируем наличие курса базовой валюты
    if rates.base == "USD":
        rates.rates.setdefault("USD", 1.0)

    payload = {
        "base": rates.base,
        "updated_at": rates.updated_at.replace(tzinfo=timezone.utc).isoformat(),
        "ttl_seconds": ttl_seconds,
        "rates": rates.rates,
    }
    _atomic_write(config.rates_file, payload)


def append_history(rates: CombinedRates) -> None:
    config = get_parser_config()
    history_path = config.history_file

    history: List[dict]
    if history_path.exists():
        with history_path.open("r", encoding="utf-8") as file:
            try:
                history = json.load(file)
            except json.JSONDecodeError:
                history = []
    else:
        history = []

    record = {
        "base": rates.base,
        "updated_at": rates.updated_at.replace(tzinfo=timezone.utc).isoformat(),
        "rates": rates.rates,
    }
    history.append(record)
    _atomic_write(history_path, history)
