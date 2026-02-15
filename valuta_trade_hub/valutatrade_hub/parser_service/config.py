from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List


DATA_DIR = Path("data")


@dataclass
class ParserConfig:
    base_currency: str
    currencies: List[str]
    coingecko_base_url: str
    exchangerate_base_url: str
    api_timeout_seconds: int
    rates_file: Path
    history_file: Path


def get_parser_config() -> ParserConfig:
    base_currency = os.getenv("VTH_BASE_CURRENCY", "USD").upper()
    currencies_raw = os.getenv("VTH_CURRENCIES", "USD,EUR,RUB,BTC")
    currencies = [code.strip().upper() for code in currencies_raw.split(",") if code.strip()]

    coingecko_base_url = os.getenv(
        "VTH_COINGECKO_URL",
        "https://api.coingecko.com/api/v3",
    )
    exchangerate_base_url = os.getenv(
        "VTH_EXCHANGERATE_URL",
        "https://api.exchangerate.host",
    )

    timeout = int(os.getenv("VTH_API_TIMEOUT", "10"))

    rates_file = DATA_DIR / "rates.json"
    history_file = DATA_DIR / "exchange_rates.json"

    return ParserConfig(
        base_currency=base_currency,
        currencies=currencies,
        coingecko_base_url=coingecko_base_url,
        exchangerate_base_url=exchangerate_base_url,
        api_timeout_seconds=timeout,
        rates_file=rates_file,
        history_file=history_file,
    )
