# -*- coding: utf-8 -*-
"""Перезаписать названия команд в БД в UTF-8 (Белые / Черные) — убирает кракозябры."""
from django.core.management.base import BaseCommand
from teams.models import Game

# Явно UTF-8 строки в исходнике
TEAM1 = 'Белые'
TEAM2 = 'Черные'


class Command(BaseCommand):
    help = 'Перезаписать у всех игр названия команд на Белые/Черные (UTF-8)'

    def handle(self, *args, **options):
        n = Game.objects.all().update(team1_name=TEAM1, team2_name=TEAM2)
        self.stdout.write(self.style.SUCCESS(f'Обновлено игр: {n}. Команды: {TEAM1} / {TEAM2}.'))
