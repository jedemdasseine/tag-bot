# -*- coding: utf-8 -*-
"""
Доменная логика без HTTP.

Важно: не импортируйте здесь модули, тянущие Django ORM, если пакет читают скрипты вне Django
(например bot.py) — используйте прямой импорт из подмодулей, например `teams.domain.rating`.
"""
from teams.domain.rating import calculate_player_rating

__all__ = ['calculate_player_rating']
