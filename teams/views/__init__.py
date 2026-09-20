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
    game_delete,
    game_create,
    game_signup_add,
    game_send_telegram,
    game_signup_toggle_paid,
    game_signup_remove,
    signups_list,
)
from .team_picker import make_teams
from .auth import auth_telegram
from .stats import stats_page
from .games import lineup_history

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
    'game_delete',
    'game_create',
    'game_signup_add',
    'game_send_telegram',
    'game_signup_toggle_paid',
    'game_signup_remove',
    'signups_list',
    'make_teams',
    'auth_telegram',
    'stats_page',
    'lineup_history',
]
