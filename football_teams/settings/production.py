"""Настройки для production."""
import os
from .base import *  # noqa: F401, F403

DEBUG = os.environ.get('DJANGO_DEBUG', 'false').lower() in ('1', 'true', 'yes')
ALLOWED_HOSTS = (
    os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',')
    if os.environ.get('DJANGO_ALLOWED_HOSTS')
    else ['*']
)
