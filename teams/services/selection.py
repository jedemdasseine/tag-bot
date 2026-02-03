# -*- coding: utf-8 -*-
"""Сервис выбора игроков в сессии (добавить/убрать/очистить)."""
from typing import List, Tuple


class SelectionService:
    """Работа с выбранными игроками в сессии — без привязки к request."""

    SESSION_KEY = 'selected_players'

    @staticmethod
    def toggle(selected_ids: List[int], player_id: int) -> Tuple[List[int], str]:
        """
        Переключает выбор игрока: добавляет или убирает из списка.
        Возвращает (новый список id, действие: 'added' | 'removed').
        """
        selected_ids = list(selected_ids)
        if player_id in selected_ids:
            selected_ids.remove(player_id)
            return selected_ids, 'removed'
        selected_ids.append(player_id)
        return selected_ids, 'added'

    @staticmethod
    def clear() -> List[int]:
        """Возвращает пустой список выбранных (для очистки)."""
        return []

    @staticmethod
    def get_selected_ids(session_data: dict) -> List[int]:
        """Возвращает список выбранных id из данных сессии."""
        return session_data.get(SelectionService.SESSION_KEY, [])
