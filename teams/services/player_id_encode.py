# -*- coding: utf-8 -*-
"""Генерация зашифрованного ID игрока из никнейма (DES + перестановка)."""
import base64
import hashlib
from typing import Optional

from django.conf import settings


def _get_des_key() -> bytes:
    """Ключ DES 8 байт из SECRET_KEY."""
    raw = (settings.SECRET_KEY or 'default-key').encode('utf-8')
    return hashlib.sha256(raw).digest()[:8]


def _transpose(s: str) -> str:
    """Переставляем символы: пары меняем местами abcd -> badc."""
    chars = list(s)
    i = 0
    while i + 1 < len(chars):
        chars[i], chars[i + 1] = chars[i + 1], chars[i]
        i += 2
    return ''.join(chars)


def _untranspose(s: str) -> str:
    """Обратная перестановка."""
    return _transpose(s)


def encode_player_id(nickname: str) -> str:
    """Шифрует никнейм DES + перестановка → URL-safe base64."""
    if not nickname or not nickname.strip():
        return ''
    try:
        from Crypto.Cipher import DES
        from Crypto.Util.Padding import pad

        key = _get_des_key()
        data = nickname.strip().encode('utf-8')
        data = pad(data, DES.block_size)
        cipher = DES.new(key, DES.MODE_ECB)
        encrypted = cipher.encrypt(data)
        b64 = base64.urlsafe_b64encode(encrypted).decode('ascii').rstrip('=')
        return _transpose(b64)
    except Exception:
        # fallback: хеш
        h = hashlib.sha256(nickname.encode()).hexdigest()[:16]
        return _transpose(h)


def decode_player_id(encoded: str) -> Optional[str]:
    """Расшифровывает encoded_id обратно в никнейм (для проверки)."""
    if not encoded:
        return None
    try:
        from Crypto.Cipher import DES
        from Crypto.Util.Padding import unpad

        key = _get_des_key()
        raw = _untranspose(encoded)
        padding = 4 - len(raw) % 4
        if padding != 4:
            raw += '=' * padding
        encrypted = base64.urlsafe_b64decode(raw)
        cipher = DES.new(key, DES.MODE_ECB)
        decrypted = unpad(cipher.decrypt(encrypted), DES.block_size)
        return decrypted.decode('utf-8')
    except Exception:
        return None
