# -*- coding: utf-8 -*-
"""Модель игрока."""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class PlayerRole(models.TextChoices):
    """Роль игрока на поле."""
    FIELD = 'field', 'Полевой'
    GOALKEEPER = 'goalkeeper', 'Вратарь'


class Player(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Имя игрока")
    rating = models.IntegerField(default=1, verbose_name="Рейтинг")
    trophies = models.IntegerField(default=0, verbose_name="Трофеи")
    goals = models.IntegerField(default=0, verbose_name="Голы")

    technique = models.IntegerField(
        default=5, verbose_name="Техника", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    speed = models.IntegerField(
        default=5, verbose_name="Скорость", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    shot = models.IntegerField(
        default=5, verbose_name="Удар", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    stamina = models.IntegerField(
        default=5, verbose_name="Выносливость", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    passing = models.IntegerField(
        default=5, verbose_name="Пас", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    defense = models.IntegerField(
        default=5, verbose_name="Защита", help_text="Оценка от 1 до 10",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    goalkeeper = models.BooleanField(default=False, verbose_name="Вратарь")

    position = models.CharField(max_length=50, blank=True, verbose_name="Позиция")
    notes = models.TextField(blank=True, verbose_name="Заметки")
    telegram_id = models.CharField(
        max_length=32, blank=True, null=True, unique=True,
        verbose_name="Telegram ID", help_text="ID пользователя в Telegram",
    )
    telegram_username = models.CharField(
        max_length=64, blank=True, null=True, unique=True,
        verbose_name="Telegram @username", help_text="Username в Telegram (без @) для привязки по списку",
    )
    encoded_id = models.CharField(
        max_length=128, unique=True, blank=True, null=True, editable=False,
        verbose_name="ID из никнейма (DES)",
        help_text="Шифрованный ID из никнейма для URL",
    )

    class Meta:
        verbose_name = "Игрок"
        verbose_name_plural = "Игроки"
        ordering = ['-rating', 'name']

    def __str__(self):
        return self.name

    @property
    def url_id(self):
        """ID для URL: encoded_id (DES) или pk для обратной совместимости."""
        return self.encoded_id or str(self.pk)

    @property
    def role(self) -> PlayerRole:
        """Текущая роль: Вратарь или Полевой."""
        return PlayerRole.GOALKEEPER if self.goalkeeper else PlayerRole.FIELD

    def get_emoji(self):
        """Возвращает эмодзи для игрока."""
        emoji = ""
        if self.trophies > 0:
            emoji += "🏆" * self.trophies
        if self.goals > 0:
            emoji += "⚽️" * self.goals
        return emoji

    def calculate_rating(self):
        """Вычисляет рейтинг на основе трофеев и голов (максимум 5)."""
        rating = 1 + (self.trophies * 2) + self.goals
        return min(rating, 5)

    def _compute_encoded_id(self) -> str:
        """Генерирует encoded_id из никнейма (telegram_username или name)."""
        from teams.services.player_id_encode import encode_player_id
        nick = (self.telegram_username or self.name or '').strip()
        if not nick:
            return ''
        return encode_player_id(nick)

    def save(self, *args, **kwargs):
        """Автоматически пересчитывает рейтинг и encoded_id при сохранении."""
        self.rating = self.calculate_rating()
        enc = self._compute_encoded_id()
        if enc:
            self.encoded_id = enc
        super().save(*args, **kwargs)
