from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from valutatrade_hub.parser_service.api_clients import (
    ApiRequestError,
    BaseApiClient,
    CoinGeckoClient,
    ExchangeRateApiClient,
)
from valutatrade_hub.parser_service.config import get_parser_config
from valutatrade_hub.parser_service.storage import CombinedRates, append_history, save_current_rates


class RatesUpdater:
    def __init__(self, clients: List[BaseApiClient] | None = None) -> None:
        self._config = get_parser_config()
        if clients is None:
            self._clients = [
                ExchangeRateApiClient(),
                CoinGeckoClient(),
            ]
        else:
            self._clients = clients

    def run_update(self) -> CombinedRates:
        combined: Dict[str, float] = {}
        errors: List[str] = []

        for client in self._clients:
            try:
                rates = client.fetch_rates()
            except ApiRequestError as exc:
                errors.append(str(exc))
                continue

            for code, value in rates.items():
                # если курс уже есть, можно выбрать, например, последнее значение
                combined[code] = value

        if not combined:
            messages = "; ".join(errors) if errors else "No rates fetched."
            raise ApiRequestError(f"Failed to update rates: {messages}")

        now = datetime.now(timezone.utc)
        result = CombinedRates(
            base=self._config.base_currency,
            updated_at=now,
            rates=combined,
        )

        # TTL можно брать из конфига/ENV, пока — фиксированное значение
        ttl_seconds = 3600
        save_current_rates(result, ttl_seconds=ttl_seconds)
        append_history(result)

        return result
