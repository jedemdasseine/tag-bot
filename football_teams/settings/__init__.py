"""
Настройки проекта: загрузка по окружению.

DJANGO_ENV=production — production, иначе — development.
Либо задайте DJANGO_SETTINGS_MODULE=football_teams.settings.production явно.
"""
import os

env = os.environ.get('DJANGO_ENV', 'development').lower()
if env == 'production':
    from .production import *  # noqa: F401, F403
else:
    from .development import *  # noqa: F401, F403
