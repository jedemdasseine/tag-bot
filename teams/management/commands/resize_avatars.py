# -*- coding: utf-8 -*-
"""Принудительный ресайз всех загруженных аватаров игроков до 900x1200."""
from django.core.management.base import BaseCommand

from teams.models import Player


class Command(BaseCommand):
    help = 'Принудительно ресайзит все загруженные аватары (max 900x1200)'

    def handle(self, *args, **options):
        resized = 0
        scanned = 0
        for player in Player.objects.exclude(avatar='').exclude(avatar__isnull=True):
            scanned += 1
            if player.force_resize_avatar():
                resized += 1
        self.stdout.write(
            self.style.SUCCESS(
                f'Готово: обработано аватаров {resized} из {scanned}.'
            )
        )
