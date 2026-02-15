from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict

import requests

from valutatrade_hub.parser_service.config import get_parser_config


class ApiRequestError(Exception):
    pass


class BaseApiClient(ABC):
    @abstractmethod
    def fetch_rates(self) -> Dict[str, float]:
        """Загрузить курсы валют: currency -> rate к базовой валюте."""
        raise NotImplementedError


class CoinGeckoClient(BaseApiClient):
    # сопоставление тикеров и id в CoinGecko
    CRYPTO_ID_MAP = {
        "BTC": "bitcoin",
        "ETH": "ethereum",
    }

    def fetch_rates(self) -> Dict[str, float]:
        config = get_parser_config()
        symbols = [c for c in config.currencies if c in self.CRYPTO_ID_MAP]

        if not symbols:
            return {}

        ids = ",".join(self.CRYPTO_ID_MAP[s] for s in symbols)
        vs_currency = config.base_currency.lower()

        url = f"{config.coingecko_base_url}/simple/price"
        params = {"ids": ids, "vs_currencies": vs_currency}

        try:
            response = requests.get(url, params=params, timeout=config.api_timeout_seconds)
        except requests.RequestException as exc:
            raise ApiRequestError(f"CoinGecko request failed: {exc}") from exc

        if response.status_code == 429:
            raise ApiRequestError("CoinGecko: too many requests (429).")
        if response.status_code == 401:
            raise ApiRequestError("CoinGecko: unauthorized (401).")
        if not response.ok:
            raise ApiRequestError(f"CoinGecko: HTTP {response.status_code}.")

        data = response.json()
        rates: Dict[str, float] = {}
        for symbol in symbols:
            coin_id = self.CRYPTO_ID_MAP[symbol]
            try:
                rate = float(data[coin_id][vs_currency])
            except (KeyError, TypeError, ValueError):
                continue
            rates[symbol] = rate


        return rates


class ExchangeRateApiClient(BaseApiClient):
    def fetch_rates(self) -> Dict[str, float]:
        config = get_parser_config()
        base = config.base_currency.upper()
        symbols = ",".join(c for c in config.currencies if c != base)

        url = f"{config.exchangerate_base_url}/latest"
        params = {"base": base, "symbols": symbols}

        try:
            response = requests.get(url, params=params, timeout=config.api_timeout_seconds)
        except requests.RequestException as exc:
            raise ApiRequestError(f"ExchangeRate request failed: {exc}") from exc

        if response.status_code == 429:
            raise ApiRequestError("ExchangeRate: too many requests (429).")
        if response.status_code == 401:
            raise ApiRequestError("ExchangeRate: unauthorized (401).")
        if not response.ok:
            raise ApiRequestError(f"ExchangeRate: HTTP {response.status_code}.")

        data = response.json()
        if "rates" not in data:
            raise ApiRequestError("ExchangeRate: unexpected response format.")

        rates_raw = data["rates"]
        rates: Dict[str, float] = {}
        for code, value in rates_raw.items():
            try:
                rates[code.upper()] = float(value)
            except (TypeError, ValueError):
                continue

        return rates
