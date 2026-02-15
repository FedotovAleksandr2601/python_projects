from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List, Optional

from valutatrade_hub.core.models import User


DATA_DIR = Path("data")
USERS_FILE = DATA_DIR / "users.json"


def load_users() -> List[User]:
    if not USERS_FILE.exists():
        return []

    with USERS_FILE.open("r", encoding="utf-8") as file:
        try:
            raw = json.load(file)
        except json.JSONDecodeError:
            return []

    users: List[User] = []
    for item in raw:
        users.append(User.from_dict(item))
    return users


def save_users(users: Iterable[User]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = [user.to_dict() for user in users]
    with USERS_FILE.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def find_user(username: str) -> Optional[User]:
    username = username.strip()
    for user in load_users():
        if user.username == username:
            return user
    return None
