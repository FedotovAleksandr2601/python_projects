# ValutaTrade Hub

CLI‑сервис для управления валютными портфелями и обновления курсов.

## Установка

```bash
make install
```
Требуется Python 3.12 и установленный Poetry.

## Запуск

make project
# или
poetry run project

```bash
## Основные команды 
# Регистрация и вход
project register alice secret123
project login alice secret123

# Операции с портфелем
project buy alice USD 100
project sell alice USD 50
project show-portfolio alice

# Курсы
project get-rate USD EUR
project update-rates
project show-rates
```

Команда show-portfolio показывает все кошельки пользователя и общую стоимость портфеля в базовой валюте (по умолчанию USD). Если курсы устарели, будет предложено обновить их через update-rates.

## Кэш курсов и TTL
Курсы хранятся в файле data/rates.json в формате:
```bash
{
  "base": "USD",
  "updated_at": "2026-02-15T18:00:00Z",
  "ttl_seconds": 3600,
  "rates": {
    "USD": 1.0,
    "EUR": 0.92,
    "RUB": 90.0
  }
}
```
Поле ttl_seconds задаёт время жизни курсов в секундах.

При истечении TTL команды, использующие курсы, сообщат, что данные устарели.

Обновить курсы можно командой:

```bash
project update-rates
```
История обновлений сохраняется в data/exchange_rates.json.

## Parser Service и конфигурация
Parser Service опрашивает внешние API (фиат и крипто), объединяет данные и обновляет rates.json.

Основные настройки задаются через переменные окружения:

VTH_BASE_CURRENCY — базовая валюта, по умолчанию USD.

VTH_CURRENCIES — список валют через запятую, по умолчанию USD,EUR,RUB,BTC.

VTH_COINGECKO_URL — базовый URL CoinGecko API.

VTH_EXCHANGERATE_URL — базовый URL API курсов.

VTH_API_TIMEOUT — таймаут HTTP‑запросов в секундах.

## Логирование
Логи пишутся в logs/app.log с ротацией. Основные действия (register, login, buy, sell) логируются через декоратор @log_action.

## Демонстрация
Пример полного сценария работы:
```bash
project register alice secret123
project login alice secret123

project update-rates
project get-rate USD EUR

project buy alice USD 100
project buy alice EUR 50
project show-portfolio alice

project sell alice USD 30
project show-portfolio alice
```
