# -*- coding: utf-8 -*-
"""Загрузка игроков из JSON в БД."""
import json
from pathlib import Path

from teams.models import Player


def get_players_json_path():
    """Путь к players_db.json в корне проекта."""
    return Path(__file__).resolve().parent.parent.parent / 'players_db.json'


def load_players_from_json():
    """Загружает игроков из JSON файла в БД."""
    json_path = get_players_json_path()
    if not json_path.exists():
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        players_data = json.load(f)

    for name, data in players_data.items():
        Player.objects.update_or_create(
            name=name,
            defaults={
                'trophies': data.get('trophies', 0),
                'goals': data.get('goals', 0),
                'goalkeeper': data.get('goalkeeper', False),
            },
        )
