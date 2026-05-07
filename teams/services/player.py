# -*- coding: utf-8 -*-
"""Сервис игроков: загрузка из JSON и подготовка списка для отображения."""
import logging
from typing import Optional

from django.db.models import Q, QuerySet

from teams.models import Player
from teams.services.player_loader import load_players_from_json

logger = logging.getLogger(__name__)


class PlayerService:
    """Работа с игроками: загрузка и фильтрация для страниц."""

    @staticmethod
    def ensure_players_loaded() -> None:
        """
        Если в БД нет игроков — загружает их из players_db.json.
        Ошибки логируются, приложение не падает.
        """
        try:
            if Player.objects.count() == 0:
                load_players_from_json()
        except Exception as e:
            logger.exception('Загрузка игроков при старте: %s', e)

    @staticmethod
    def get_players_for_index(
        search_query: Optional[str] = None,
        sort_by: str = 'name',
    ) -> QuerySet:
        """
        Возвращает queryset игроков для главной страницы: фильтр по поиску и сортировка.
        sort_by: 'name' | 'rating'
        """
        qs = Player.objects.all()
        if search_query and search_query.strip():
            normalized = search_query.strip().lstrip('@')
            q = (
                Q(name__icontains=search_query.strip()) |
                Q(position__icontains=search_query.strip()) |
                Q(telegram_username__icontains=normalized)
            )
            qs = qs.filter(q)
        if sort_by == 'rating':
            qs = qs.order_by('-rating', 'name')
        else:
            qs = qs.order_by('name')
        return qs
