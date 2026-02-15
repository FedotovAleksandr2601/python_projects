import logging
from functools import wraps


logger = logging.getLogger(__name__)


def log_action(action_name: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.info("Action started: %s", action_name)
            result = func(*args, **kwargs)
            logger.info("Action finished: %s", action_name)
            return result

        return wrapper

    return decorator
