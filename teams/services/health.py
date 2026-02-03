# -*- coding: utf-8 -*-
"""Сервис проверки доступности приложения и БД (health check)."""
from django.db import connection


class HealthService:
    """Проверка состояния приложения и подключения к БД."""

    @staticmethod
    def check_db():
        """
        Проверяет подключение к БД. Возвращает True при успехе, False при ошибке.
        """
        try:
            connection.ensure_connection()
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
            return True
        except Exception:
            return False
