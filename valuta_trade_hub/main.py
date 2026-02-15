from logging_config import setup_logging
from valutatrade_hub.cli.interface import main_cli


def main() -> None:
    setup_logging()
    main_cli()