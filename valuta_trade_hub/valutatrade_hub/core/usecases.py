from __future__ import annotations

from typing import Tuple, Any

from valutatrade_hub.core.models import User, Portfolio, Wallet
from valutatrade_hub.infra.users_storage import find_user, load_users, save_users
from valutatrade_hub.infra.portfolios_storage import (
    find_portfolio,
    load_portfolios,
    save_portfolios,
)
from valutatrade_hub.infra.rates_storage import (
    is_expired,
    load_rates,
)
from decorators import log_action



class UserAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InsufficientFundsError(Exception):
    pass


class CurrencyNotFoundError(Exception):
    pass


class RatesExpiredError(Exception):
    pass


@log_action("register")
def register(username: str, password: str) -> User:
    username = username.strip()
    if find_user(username) is not None:
        raise UserAlreadyExistsError(f"User '{username}' already exists.")

    user = User(username=username, password=password)
    users = load_users()
    users.append(user)
    save_users(users)
    return user

@log_action("login")
def login(username: str, password: str) -> Tuple[User, str]:
    username = username.strip()
    user = find_user(username)
    if user is None or not user.verify_password(password):
        raise InvalidCredentialsError("Invalid username or password.")

    # Пока вместо токена просто вернём username,
    # позже можно будет сделать более сложную механику сессий.
    return user, user.username

def get_or_create_portfolio(user: User) -> Portfolio:
    users = load_users()
    portfolios = load_portfolios(users)
    portfolio = find_portfolio(user.username, portfolios)
    if portfolio is None:
        portfolio = Portfolio(user=user)
        portfolios.append(portfolio)
        save_portfolios(portfolios)
    return portfolio

@log_action("buy")
def buy(user: User, currency: str, amount: float) -> Wallet:
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    users = load_users()
    portfolios = load_portfolios(users)
    portfolio = find_portfolio(user.username, portfolios)
    if portfolio is None:
        portfolio = Portfolio(user=user)
        portfolios.append(portfolio)

    wallet = portfolio.add_currency(currency)
    wallet.deposit(amount)

    save_portfolios(portfolios)
    return wallet

@log_action("sell")
def sell(user: User, currency: str, amount: float) -> Wallet:
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    users = load_users()
    portfolios = load_portfolios(users)
    portfolio = find_portfolio(user.username, portfolios)
    if portfolio is None:
        raise CurrencyNotFoundError("Portfolio not found for user.")

    try:
        wallet = portfolio.get_wallet(currency)
    except ValueError as exc:
        raise CurrencyNotFoundError(str(exc)) from exc

    try:
        wallet.withdraw(amount)
    except ValueError as exc:
        # Это именно недостаточно средств
        raise InsufficientFundsError(str(exc)) from exc

    save_portfolios(portfolios)
    return wallet

def get_rate(base_currency: str, quote_currency: str) -> float:
    rates = load_rates()

    base = base_currency.upper()
    quote = quote_currency.upper()

    if is_expired(rates):
        raise RatesExpiredError("Exchange rates are expired. Please update them.")

    # поддержим случай, когда base не совпадает с rates.base
    if base == rates.base:
        try:
            return rates.rates[quote]
        except KeyError as exc:
            raise CurrencyNotFoundError(f"Rate for {quote} not found.") from exc

    if quote == rates.base:
        try:
            value = rates.rates[base]
        except KeyError as exc:
            raise CurrencyNotFoundError(f"Rate for {base} not found.") from exc
        return 1 / value

    try:
        base_to_ref = rates.rates[base]
        quote_to_ref = rates.rates[quote]
    except KeyError as exc:
        raise CurrencyNotFoundError(f"Rate not found: {exc}") from exc

    # если ref = rates.base, то base→quote = quote_to_ref / base_to_ref
    return quote_to_ref / base_to_ref

def get_portfolio_value(user: User, base: str = "USD") -> dict[str, Any]:
    users = load_users()
    portfolios = load_portfolios(users)
    portfolio = find_portfolio(user.username, portfolios)
    if portfolio is None:
        portfolio = Portfolio(user=user)

    base_code = base.upper()
    total = 0.0
    details: dict[str, str] = {}

    for currency, wallet in portfolio.wallets.items():
        rate = get_rate(currency, base_code)
        value_in_base = float(wallet.balance) * rate
        total += value_in_base
        details[currency] = str(value_in_base)

    return {
        "base_currency": base_code,
        "total_value": str(total),
        "details": details,
    }

