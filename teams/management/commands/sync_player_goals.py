# -*- coding: utf-8 -*-
"""Синхронизация Player.goals с суммой голов из матчей (GamePlayerStats)."""
from django.db.models import Sum
from django.core.management.base import BaseCommand

from teams.models import Player, GamePlayerStats


class Command(BaseCommand):
    help = 'Синхронизирует голы игроков с фактическими голами в матчах'

    def handle(self, *args, **options):
        updated = 0
        for player in Player.objects.all():
            total = (
                GamePlayerStats.objects.filter(player=player, played=True)
                .aggregate(s=Sum('goals'))['s'] or 0
            )
            total = int(total)
            if player.goals != total:
                old_val = player.goals
                player.goals = total
                player.save()
                updated += 1
                self.stdout.write(
                    self.style.WARNING(f'  {player.name}: {old_val} → {total} голов')
                )
        self.stdout.write(
            self.style.SUCCESS(f'Готово. Обновлено игроков: {updated}')
        )
