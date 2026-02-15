from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from valutatrade_hub.core.models import Portfolio, User


DATA_DIR = Path("data")
PORTFOLIOS_FILE = DATA_DIR / "portfolios.json"


def load_portfolios(users: List[User]) -> List[Portfolio]:
    if not PORTFOLIOS_FILE.exists():
        return []

    with PORTFOLIOS_FILE.open("r", encoding="utf-8") as file:
        try:
            raw = json.load(file)
        except json.JSONDecodeError:
            return []

    portfolios: List[Portfolio] = []
    users_map = {user.username: user for user in users}

    for item in raw:
        username = item["username"]
        user = users_map.get(username)
        if user is None:
            continue

        portfolio = Portfolio(user=user)
        wallets_data: Dict[str, str] = item.get("wallets", {})
        for currency, balance in wallets_data.items():
            wallet = portfolio.add_currency(currency)
            if balance is not None:
                # восстанавливаем баланс напрямую, без deposit()
                wallet._set_balance_from_storage(balance)
        portfolios.append(portfolio)

    return portfolios


def save_portfolios(portfolios: List[Portfolio]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    payload = []
    for portfolio in portfolios:
        wallets_dict = {
            code: str(wallet.balance)
            for code, wallet in portfolio.wallets.items()
        }
        payload.append(
            {
                "username": portfolio.user.username,
                "wallets": wallets_dict,
            },
        )

    with PORTFOLIOS_FILE.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def find_portfolio(username: str, portfolios: List[Portfolio]) -> Optional[Portfolio]:
    for portfolio in portfolios:
        if portfolio.user.username == username:
            return portfolio
    return None
