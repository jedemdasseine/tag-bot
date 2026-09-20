# -*- coding: utf-8 -*-
"""Селекторы — сложные read-only запросы и сборка контекста для views."""

from teams.selectors.games import get_game_detail_context, games_for_lineup_history

__all__ = ['get_game_detail_context', 'games_for_lineup_history']
