from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from secrets import token_hex
from decimal import Decimal, InvalidOperation
from typing import Any, Dict


@dataclass
class UserData:
    username: str
    password_hash: str
    salt: str
    registered_at: str


class User:
    def __init__(self, username: str, password: str) -> None:
        if not username:
            raise ValueError("Username must not be empty.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters long.")

        self._username = username
        self._salt = self._generate_salt()
        self._password_hash = self._hash_password(password, self._salt)
        self._registered_at = datetime.now(timezone.utc)

    @property
    def username(self) -> str:
        return self._username

    @property
    def registered_at(self) -> datetime:
        return self._registered_at

    def verify_password(self, password: str) -> bool:
        """Проверить, что пароль совпадает с сохранённым хешем."""
        return self._password_hash == self._hash_password(password, self._salt)

    def get_user_info(self) -> dict[str, Any]:
        """Информация о пользователе без пароля."""
        return {
            "username": self._username,
            "registered_at": self._registered_at.isoformat(),
        }

    def to_dict(self) -> dict[str, Any]:
        """Полные данные для сохранения в users.json."""
        return {
            "username": self._username,
            "password_hash": self._password_hash,
            "salt": self._salt,
            "registered_at": self._registered_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "User":
        """Восстановление пользователя из словаря (из users.json)."""
        obj = cls.__new__(cls)
        obj._username = data["username"]
        obj._password_hash = data["password_hash"]
        obj._salt = data["salt"]
        obj._registered_at = datetime.fromisoformat(data["registered_at"])
        return obj

    @staticmethod
    def _generate_salt() -> str:
        return token_hex(16)

    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return sha256(f"{salt}{password}".encode("utf-8")).hexdigest()


class Wallet:
    def __init__(
        self,
        currency: str,
        initial_balance: float | str | Decimal = 0,
    ) -> None:
        if not currency:
            raise ValueError("Currency code must not be empty.")

        self._currency = currency.upper()
        self._balance = Decimal("0")

        # если начальный баланс > 0 — зачислим, иначе оставим ноль
        if initial_balance not in (0, "0", 0.0):
            self.deposit(initial_balance)

    @property
    def currency(self) -> str:
        return self._currency

    @property
    def balance(self) -> Decimal:
        return self._balance

    def deposit(self, amount: float | str | Decimal) -> None:
        value = self._to_decimal(amount)
        if value <= 0:
            raise ValueError("Deposit amount must be positive.")
        self._balance += value

    def _set_balance_from_storage(self, value: float | str | Decimal) -> None:
        self._balance = self._to_decimal(value)


    def withdraw(self, amount: float | str | Decimal) -> None:
        value = self._to_decimal(amount)
        if value <= 0:
            raise ValueError("Withdraw amount must be positive.")
        if value > self._balance:
            raise ValueError("Insufficient funds.")
        self._balance -= value

    def get_balance_info(self) -> dict[str, Any]:
        return {
            "currency": self._currency,
            "balance": str(self._balance),
        }

    @staticmethod
    def _to_decimal(value: float | str | Decimal) -> Decimal:
        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("Amount must be a numeric value.") from exc
        

class Portfolio:
    def __init__(self, user: User) -> None:
        self._user = user
        self._wallets: Dict[str, Wallet] = {}

    @property
    def user(self) -> User:
        return self._user

    @property
    def wallets(self) -> dict[str, Wallet]:
        # Защита от внешнего изменения внутреннего словаря
        return dict(self._wallets)

    def add_currency(self, currency: str) -> Wallet:
        code = currency.upper()
        if code not in self._wallets:
            self._wallets[code] = Wallet(code)
        return self._wallets[code]

    def get_wallet(self, currency: str) -> Wallet:
        code = currency.upper()
        if code not in self._wallets:
            raise ValueError(f"Wallet for currency {code} does not exist.")
        return self._wallets[code]

    def get_total_value(self, base: str = "USD") -> dict[str, Any]:
        return {
            "base_currency": base.upper(),
            "total_value": "0",
            "details": {},
        }