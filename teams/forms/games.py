# -*- coding: utf-8 -*-
"""Формы создания и редактирования игры (основные поля + передача player_* из POST)."""
from datetime import date
from typing import Any, Dict, List, Optional

from django import forms

from teams.models import Game, GamePlayerStats, Player


class GameCreateForm(forms.Form):
    """Создание игры из сформированных команд (team1/team2 фиксированы до POST)."""

    date = forms.DateField(required=True)
    team1_name = forms.CharField(max_length=100, required=False, initial='Белые')
    team2_name = forms.CharField(max_length=100, required=False, initial='Черные')
    team1_score = forms.CharField(required=False, initial='0')
    team2_score = forms.CharField(required=False, initial='0')
    notes = forms.CharField(required=False, widget=forms.Textarea, initial='')

    def __init__(
        self,
        team1: List[Player],
        team2: List[Player],
        data: Optional[Dict[str, Any]] = None,
        *args,
        **kwargs,
    ):
        self.team1 = list(team1)
        self.team2 = list(team2)
        self._raw: Dict[str, Any] = dict(data) if data is not None else {}
        super().__init__(data=data, *args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if not self.team1 or not self.team2:
            raise forms.ValidationError('Нужны две непустые команды.')
        game_date = cleaned.get('date')
        if game_date and Game.objects.filter(date=game_date).exists():
            raise forms.ValidationError('На эту дату игра уже существует. Разрешена только одна игра в день.')
        for key in ('team1_score', 'team2_score'):
            raw = (cleaned.get(key) or '').strip() if isinstance(cleaned.get(key), str) else cleaned.get(key)
            if raw in (None, ''):
                cleaned[key] = 0
            else:
                try:
                    cleaned[key] = max(0, int(raw))
                except (TypeError, ValueError):
                    cleaned[key] = 0
        return cleaned

    def build_post_dict(self) -> Dict[str, Any]:
        """Словарь в формате, ожидаемом Game.objects.create_with_teams_post."""
        d = self.cleaned_data.copy()
        d['date'] = d['date'].isoformat()
        d['team1_name'] = d.get('team1_name') or 'Белые'
        d['team2_name'] = d.get('team2_name') or 'Черные'
        d['team1_score'] = d.get('team1_score', 0)
        d['team2_score'] = d.get('team2_score', 0)
        d['notes'] = d.get('notes') or ''
        for key, val in self._raw.items():
            if key.startswith('player_'):
                d[key] = val
        return d

    def save(self) -> Game:
        return Game.objects.create_with_teams_post(self.team1, self.team2, self.build_post_dict())


class GameEditForm(forms.Form):
    """Редактирование игры: дата, названия, заметки; player_* из POST."""

    date = forms.DateField(required=True)
    team1_name = forms.CharField(max_length=100, required=False)
    team2_name = forms.CharField(max_length=100, required=False)
    notes = forms.CharField(required=False, widget=forms.Textarea)

    def __init__(self, game: Game, data: Optional[Dict[str, Any]] = None, *args, **kwargs):
        self.game = game
        self._raw: Dict[str, Any] = dict(data) if data is not None else {}
        if data is None:
            initial = {
                'date': game.date,
                'team1_name': game.team1_name,
                'team2_name': game.team2_name,
                'notes': game.notes or '',
            }
            kwargs.setdefault('initial', initial)
        super().__init__(data=data, *args, **kwargs)

    def build_post_dict(self) -> Dict[str, Any]:
        d = self.cleaned_data.copy()
        d['date'] = d['date'].isoformat()
        d['team1_name'] = d.get('team1_name') or self.game.team1_name
        d['team2_name'] = d.get('team2_name') or self.game.team2_name
        d['notes'] = d.get('notes') or ''
        for key, val in self._raw.items():
            if key.startswith('player_'):
                d[key] = val
        return d

    def clean(self):
        cleaned = super().clean()
        game_date = cleaned.get('date')
        if game_date and Game.objects.filter(date=game_date).exclude(pk=self.game.pk).exists():
            raise forms.ValidationError('На эту дату уже есть игра. Разрешена только одна игра в день.')
        return cleaned

    def validate_future_game_window(
        self,
        *,
        today: date,
        team1_stats: List[GamePlayerStats],
        team2_stats: List[GamePlayerStats],
    ) -> Optional[str]:
        """
        Возвращает текст ошибки, если сохранение будущей игры с пустыми составами запрещено.
        """
        from datetime import timedelta

        game_date = self.cleaned_data['date']
        week_ahead = today + timedelta(days=7)
        is_future_game = today <= game_date <= week_ahead
        has_any_players = bool(team1_stats) or bool(team2_stats)
        if is_future_game and not has_any_players:
            return (
                'Нельзя сохранить будущую игру (1 неделя) с пустыми составами. '
                'Запишите игроков на игру и создайте составы.'
            )
        return None

    def save(
        self,
        team1_stats: List[GamePlayerStats],
        team2_stats: List[GamePlayerStats],
    ) -> None:
        self.game.apply_update_from_post(team1_stats, team2_stats, self.build_post_dict())
