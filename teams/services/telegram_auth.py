# -*- coding: utf-8 -*-
"""Валидация initData от Telegram Mini App."""
import json
import os
import logging
from hmac import new as hmac_new
from hashlib import sha256
from urllib.parse import parse_qs, unquote_plus

logger = logging.getLogger(__name__)

# Максимальный возраст initData в секундах (24 часа)
MAX_AUTH_AGE = 24 * 60 * 60


def validate_init_data(init_data: str, bot_token: str | None = None) -> dict | None:
    """
    Валидирует initData по алгоритму Telegram (HMAC-SHA256).
    Возвращает словарь с данными или None при ошибке.
    """
    if not init_data or not isinstance(init_data, str):
        return None
    bot_token = bot_token or os.environ.get('BOT_TOKEN')
    if not bot_token:
        logger.warning('BOT_TOKEN не установлен — валидация initData недоступна')
        return None

    # Парсим строку key=value&...
    data_dict = {}
    hash_value = None
    for part in init_data.split('&'):
        if '=' not in part:
            continue
        key, value = part.split('=', 1)
        value = unquote_plus(value)
        if key == 'hash':
            hash_value = value
        else:
            data_dict[key] = value

    if not hash_value:
        return None

    # Собираем data_check_string (все пары кроме hash, отсортированные по ключу)
    data_check_parts = [f'{k}={data_dict[k]}' for k in sorted(data_dict.keys())]
    data_check_string = '\n'.join(data_check_parts)

    # secret_key = HMAC-SHA256(key="WebAppData", message=bot_token)
    secret_key = hmac_new(b'WebAppData', bot_token.encode(), sha256).digest()
    # data_check_hash = HMAC-SHA256(key=secret_key, message=data_check_string)
    computed_hash = hmac_new(secret_key, data_check_string.encode(), sha256).hexdigest()

    if computed_hash != hash_value:
        return None

    # Проверяем auth_date (опционально)
    auth_date = data_dict.get('auth_date')
    if auth_date:
        try:
            ts = int(auth_date)
            import time
            if int(time.time()) - ts > MAX_AUTH_AGE:
                logger.info('initData устарел (auth_date слишком старый)')
                return None
        except (ValueError, TypeError):
            pass

    return data_dict


def get_user_from_init_data(validated: dict) -> dict | None:
    """
    Извлекает данные пользователя из валидированного initData.
    user — JSON строка с id, first_name, last_name?, username?, language_code?
    """
    user_str = validated.get('user')
    if not user_str:
        return None
    try:
        return json.loads(user_str)
    except (json.JSONDecodeError, TypeError):
        return None
