# -*- coding: utf-8 -*-
"""Утилиты для отказоустойчивости: повтор при временных ошибках БД."""

import logging
import time

from django.db import OperationalError

logger = logging.getLogger(__name__)

# Количество попыток и пауза между ними (секунды)
DB_RETRY_ATTEMPTS = 3
DB_RETRY_DELAY = 0.3


def db_retry(func):
    """Декоратор: повторяет вызов при OperationalError (SQLite locked/busy)."""
    def wrapper(*args, **kwargs):
        last_error = None
        for attempt in range(1, DB_RETRY_ATTEMPTS + 1):
            try:
                return func(*args, **kwargs)
            except OperationalError as e:
                last_error = e
                if attempt < DB_RETRY_ATTEMPTS:
                    logger.warning(
                        "DB error (attempt %s/%s), retry in %.1fs: %s",
                        attempt, DB_RETRY_ATTEMPTS, DB_RETRY_DELAY, e
                    )
                    time.sleep(DB_RETRY_DELAY)
                else:
                    logger.exception("DB error after %s attempts", DB_RETRY_ATTEMPTS)
        raise last_error
    return wrapper
