from __future__ import annotations

import argparse

from valutatrade_hub.core.usecases import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    login,
    register,
    buy,
    sell,
    InsufficientFundsError,
    CurrencyNotFoundError,
    get_or_create_portfolio,
    get_rate,
    RatesExpiredError,
    get_portfolio_value,
)
from valutatrade_hub.infra.users_storage import find_user
from valutatrade_hub.infra.rates_storage import RatesNotFoundError, load_rates
from valutatrade_hub.parser_service.api_clients import ApiRequestError
from valutatrade_hub.parser_service.updater import RatesUpdater







def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="valutatrade-hub",
        description="CLI-сервис ValutaTrade Hub",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

        # show-portfolio
    show_portfolio_parser = subparsers.add_parser(
        "show-portfolio",
        help="Показать портфель пользователя",
    )
    show_portfolio_parser.add_argument(
        "username",
        type=str,
        help="Имя пользователя",
    )

    get_rate_parser = subparsers.add_parser(
        "get-rate",
        help="Показать курс между валютами",
    )
    get_rate_parser.add_argument("base", type=str, help="Базовая валюта")
    get_rate_parser.add_argument("quote", type=str, help="Котируемая валюта")

    subparsers.add_parser(
    "update-rates",
    help="Обновить курсы валют через Parser Service",
)

    subparsers.add_parser(
    "show-rates",
    help="Показать текущие курсы из кеша",
)


    # register
    register_parser = subparsers.add_parser("register", help="Регистрация пользователя")
    register_parser.add_argument("username", type=str, help="Имя пользователя")
    register_parser.add_argument("password", type=str, help="Пароль")

    # login
    login_parser = subparsers.add_parser("login", help="Вход пользователя")
    login_parser.add_argument("username", type=str, help="Имя пользователя")
    login_parser.add_argument("password", type=str, help="Пароль")

    # buy
    buy_parser = subparsers.add_parser("buy", help="Покупка валюты")
    buy_parser.add_argument("username", type=str, help="Имя пользователя")
    buy_parser.add_argument("currency", type=str, help="Код валюты")
    buy_parser.add_argument("amount", type=float, help="Сумма покупки")

    # sell
    sell_parser = subparsers.add_parser("sell", help="Продажа валюты")
    sell_parser.add_argument("username", type=str, help="Имя пользователя")
    sell_parser.add_argument("currency", type=str, help="Код валюты")
    sell_parser.add_argument("amount", type=float, help="Сумма продажи")

    return parser


def main_cli() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "register":
        _handle_register(args.username, args.password)
    elif args.command == "login":
        _handle_login(args.username, args.password)
    elif args.command == "show-portfolio":
        _handle_show_portfolio(args.username)
    elif args.command == "buy":
        _handle_buy(args.username, args.currency, args.amount)
    elif args.command == "sell":
        _handle_sell(args.username, args.currency, args.amount)
    elif args.command == "get-rate":
        _handle_get_rate(args.base, args.quote)
    elif args.command == "update-rates":
        _handle_update_rates()
    elif args.command == "show-rates":
        _handle_show_rates()




def _handle_register(username: str, password: str) -> None:
    try:
        user = register(username=username, password=password)
    except UserAlreadyExistsError as exc:
        print(f"Ошибка: {exc}")
        return
    except ValueError as exc:
        print(f"Ошибка валидации: {exc}")
        return

    print(f"Пользователь '{user.username}' успешно зарегистрирован.")


def _handle_login(username: str, password: str) -> None:
    try:
        user, _ = login(username=username, password=password)
    except InvalidCredentialsError:
        print("Ошибка: неверное имя пользователя или пароль.")
        return

    print(f"Вход выполнен. Привет, {user.username}!")

def _get_user_or_print_error(username: str):
    user = find_user(username)
    if user is None:
        print(f"Ошибка: пользователь '{username}' не найден.")
        return None
    return user


def _handle_show_portfolio(username: str) -> None:
    user = _get_user_or_print_error(username)
    if user is None:
        return

    portfolio = get_or_create_portfolio(user)
    wallets = portfolio.wallets

    if not wallets:
        print(f"Портфель пользователя '{username}' пуст.")
        return

    print(f"Портфель пользователя '{username}':")
    for code, wallet in wallets.items():
        print(f"  {code}: {wallet.balance}")
    
    try:
        value_info = get_portfolio_value(user)
        print(
            f"Итого в {value_info['base_currency']}: "
            f"{value_info['total_value']}",
        )
    except RatesExpiredError:
        print("Внимание: курсы устарели, обновите их командой update-rates.")
    except (CurrencyNotFoundError, ValueError) as exc:
        print(f"Не удалось посчитать стоимость портфеля: {exc}")




def _handle_buy(username: str, currency: str, amount: float) -> None:
    user = _get_user_or_print_error(username)
    if user is None:
        return

    try:
        wallet = buy(user=user, currency=currency, amount=amount)
    except ValueError as exc:
        print(f"Ошибка валидации: {exc}")
        return

    print(
        f"Покупка выполнена: {wallet.currency} "
        f"теперь {wallet.balance}.",
    )


def _handle_sell(username: str, currency: str, amount: float) -> None:
    user = _get_user_or_print_error(username)
    if user is None:
        return

    try:
        wallet = sell(user=user, currency=currency, amount=amount)
    except ValueError as exc:
        print(f"Ошибка валидации: {exc}")
        return
    except CurrencyNotFoundError as exc:
        print(f"Ошибка: {exc}")
        return
    except InsufficientFundsError as exc:
        print(f"Ошибка: {exc}")
        return

    print(
        f"Продажа выполнена: {wallet.currency} "
        f"теперь {wallet.balance}.",
    )

def _handle_get_rate(base: str, quote: str) -> None:
    try:
        rate = get_rate(base_currency=base, quote_currency=quote)
    except RatesExpiredError as exc:
        print(f"Ошибка: {exc}")
        return
    except CurrencyNotFoundError as exc:
        print(f"Ошибка: {exc}")
        return

    print(f"Курс {base.upper()} -> {quote.upper()}: {rate}")

def _handle_update_rates() -> None:
    updater = RatesUpdater()
    try:
        result = updater.run_update()
    except ApiRequestError as exc:
        print(f"Ошибка обновления курсов: {exc}")
        return

    print(
        f"Курсы обновлены. Базовая валюта: {result.base}. "
        f"Количество валют: {len(result.rates)}. "
        f"Время обновления: {result.updated_at.isoformat()}",
    )


def _handle_show_rates() -> None:
    try:
        rates = load_rates()
    except RatesNotFoundError as exc:
        print(f"Ошибка: {exc}")
        return

    print(
        f"Курсы относительно {rates.base}, "
        f"обновлены: {rates.updated_at.isoformat()}, "
        f"TTL: {rates.ttl_seconds} с.",
    )
    for code, value in rates.rates.items():
        print(f"  {code}: {value}")
