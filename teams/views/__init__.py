# -*- coding: utf-8 -*-
"""Представления приложения teams — реэкспорт для urls."""
from .core import (
    health,
    role_model_page,
    index,
    status,
    toggle_player,
    clear_selection,
)
from .players import player_detail
from .games import (
    games_list,
    schedule,
    game_detail,
    game_edit,
    game_create,
    game_signup_add,
    game_signup_remove,
    signups_list,
)
from .team_picker import make_teams

__all__ = [
    'health',
    'role_model_page',
    'index',
    'status',
    'toggle_player',
    'clear_selection',
    'player_detail',
    'games_list',
    'schedule',
    'game_detail',
    'game_edit',
    'game_create',
    'game_signup_add',
    'game_signup_remove',
    'signups_list',
    'make_teams',
]
