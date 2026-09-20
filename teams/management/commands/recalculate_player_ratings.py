# -*- coding: utf-8 -*-
"""Пересчёт рейтингов игроков на основе текущих навыков."""
from django.core.management.base import BaseCommand

from teams.models import Player


class Command(BaseCommand):
    help = "Пересчитывает и сохраняет рейтинг игроков из оценок навыков (диапазон 1..5)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--player-id",
            type=int,
            help="Пересчитать только одного игрока по ID",
        )

    def handle(self, *args, **options):
        player_id = options.get("player_id")
        queryset = Player.objects.all().order_by("id")
        if player_id:
            queryset = queryset.filter(id=player_id)

        total = 0
        changed = 0
        for player in queryset:
            total += 1
            old_rating = player.rating
            new_rating = player.calculate_rating()
            if new_rating != old_rating:
                player.rating = new_rating
                player.save(update_fields=["rating"])
                changed += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"Player #{player.id}: {old_rating} -> {new_rating}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово. Проверено: {total}. Изменено рейтингов: {changed}."
            )
        )
