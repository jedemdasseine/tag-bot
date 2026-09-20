# -*- coding: utf-8 -*-
"""Модель игрока."""
from typing import Optional
from urllib.parse import quote
import os

from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from PIL import Image


class PlayerQuerySet(models.QuerySet):
    """Запросы к игрокам для списков и поиска."""

    def for_index(self, search_query: Optional[str] = None, sort_by: str = 'name') -> 'PlayerQuerySet':
        qs = self.all()
        if search_query and search_query.strip():
            normalized = search_query.strip().lstrip('@')
            q = (
                Q(name__icontains=search_query.strip()) |
                Q(position__icontains=search_query.strip()) |
                Q(telegram_username__icontains=normalized)
            )
            qs = qs.filter(q)
        if sort_by == 'rating':
            return qs.order_by('-rating', 'name')
        return qs.order_by('name')


class PlayerManager(models.Manager.from_queryset(PlayerQuerySet)):
    """Менеджер игроков (слой чтения для MVT)."""

    pass


class PlayerRole(models.TextChoices):
    """Роль игрока на поле."""
    FIELD = 'field', 'Полевой'
    GOALKEEPER = 'goalkeeper', 'Вратарь'


class Player(models.Model):
    objects = PlayerManager()

    name = models.CharField(max_length=100, unique=True, verbose_name="Имя игрока")
    rating = models.IntegerField(
        default=1,
        verbose_name="Рейтинг",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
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
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='Аватар',
        help_text='Загрузите изображение игрока (jpg/png/webp).',
    )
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

    @property
    def avatar_url(self) -> str:
        """
        URL аватарки по имени/нику (без хранения файла в БД).
        Используем ui-avatars как стабильный fallback.
        """
        if self.avatar:
            try:
                mtime = int(os.path.getmtime(self.avatar.path))
                return f"{self.avatar.url}?v={mtime}"
            except OSError:
                return self.avatar.url
        label = (self.telegram_username or self.name or "Player").strip()
        seed = quote(label, safe="")
        return f"https://ui-avatars.com/api/?name={seed}&background=random&color=fff&size=128"

    def get_emoji(self):
        """Возвращает эмодзи для игрока."""
        emoji = ""
        if self.trophies > 0:
            emoji += "🏆" * self.trophies
        if self.goals > 0:
            emoji += "⚽️" * self.goals
        return emoji

    def calculate_rating(self):
        """Вычисляет рейтинг на основе навыков (диапазон 1..5)."""
        from teams.domain.rating import calculate_skill_based_rating
        return calculate_skill_based_rating(
            self.technique,
            self.speed,
            self.shot,
            self.stamina,
            self.passing,
            self.defense,
        )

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
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            fields = set(update_fields)
            fields.add('rating')
            if enc:
                fields.add('encoded_id')
            kwargs['update_fields'] = list(fields)
        super().save(*args, **kwargs)
        self._resize_avatar_if_needed()

    def _resize_avatar_if_needed(self) -> None:
        """Ужимает аватар до максимум 900x1200 px, сохраняя пропорции."""
        if not self.avatar:
            return
        try:
            with Image.open(self.avatar.path) as img:
                max_size = (900, 1200)
                if img.width <= max_size[0] and img.height <= max_size[1]:
                    return
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                fmt = (img.format or 'JPEG').upper()
                if fmt in ('JPEG', 'JPG') and img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                img.save(self.avatar.path, format=fmt, optimize=True, quality=90)
        except Exception:
            # Ошибка обработки изображения не должна ломать сохранение игрока.
            return

    def force_resize_avatar(self) -> bool:
        """Принудительно ресайзит текущий аватар. True, если файл есть и обработан."""
        if not self.avatar:
            return False
        self._resize_avatar_if_needed()
        return True
