"""
Генерация составов для ближайшей игры по записям на игру.
Команды: по 8 полевых и до 1 вратаря в каждой (18 игроков, Белые / Черные).

Запись в Telegram: в чате пишут "+" (запись открыта с понедельника 12:00 по Москве).
Записи хранятся в signups_next.json; маппинг Telegram → игрок — в telegram_players.json.

Запуск по расписанию: каждую среду в 20:00 по Москве.
  Windows: Планировщик заданий — запуск: python manage.py generate_teams
  Linux: cron — 0 20 * * 3 (среда 20:00, часовой пояс МСК)
"""
import json
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from django.core.management.base import BaseCommand
from teams.models import Game, GameSignup, Player, replace_game_lineups_from_balanced_teams
from teams.services import (
    balance_teams,
    select_match_players_from_signups,
    validate_match_requirements,
    TOTAL_PLAYERS,
    TOTAL_GOALKEEPERS,
    TOTAL_NON_GOALKEEPERS,
)
from teams.services.telegram_notify import build_lineup_message, send_to_telegram

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SIGNUPS_FILE = PROJECT_ROOT / "signups_next.json"
TELEGRAM_PLAYERS_FILE = PROJECT_ROOT / "telegram_players.json"
MOSCOW = ZoneInfo("Europe/Moscow")


def next_friday(from_date: date) -> date:
    """Ближайшая пятница (включая сегодня)."""
    days = (4 - from_date.weekday()) % 7
    return from_date + timedelta(days=days)


def moscow_today() -> date:
    """Текущая дата по Москве."""
    return datetime.now(MOSCOW).date()


def load_signups_from_file():
    """Читает signups_next.json. Возвращает { game_date, signups } или None."""
    if not SIGNUPS_FILE.exists():
        return None
    try:
        with open(SIGNUPS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def load_telegram_players_mapping():
    """telegram_id (str) -> player name в БД."""
    if not TELEGRAM_PLAYERS_FILE.exists():
        return {}
    try:
        with open(TELEGRAM_PLAYERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def sync_signups_to_django(game_date: date, data: dict, dry_run: bool) -> int:
    """
    Синхронизирует записи из signups_next.json в GameSignup для игры game_date.
    Связь Telegram → игрок: сначала по Player.telegram_id в БД, затем telegram_players.json, затем по имени.
    Возвращает количество добавленных записей.
    """
    if not data or data.get("game_date") != game_date.isoformat():
        return 0
    signups = data.get("signups") or []
    mapping = load_telegram_players_mapping()
    game = Game.objects.filter(date=game_date).first()
    if not game:
        return 0
    added = 0
    for s in signups:
        tid = str(s.get("telegram_id") or "").strip()
        username_raw = (s.get("username") or "").strip().lstrip("@")
        player = None
        # 1) По telegram_id в БД
        if tid:
            player = Player.objects.filter(telegram_id=tid).first()
        # 2) По telegram_username в БД (из списка @username)
        if not player and username_raw:
            player = Player.objects.filter(telegram_username__iexact=username_raw).first()
        # 3) По telegram_players.json
        if not player and tid:
            player_name = mapping.get(tid)
            if player_name:
                player = Player.objects.filter(name=player_name).first()
        # 4) По имени из профиля Telegram
        if not player:
            first = (s.get("first_name") or "").strip()
            last = (s.get("last_name") or "").strip()
            player_name = (first + " " + last).strip() or first
            if player_name:
                player = Player.objects.filter(name=player_name).first()
                if not player:
                    player = Player.objects.filter(name__icontains=player_name).first()
        if not player:
            continue
        if dry_run:
            added += 1
            continue
        _, created = GameSignup.objects.get_or_create(game=game, player=player)
        if created:
            added += 1
    return added


class Command(BaseCommand):
    help = (
        'Генерирует составы для ближайшей пятничной игры по записям. '
        'Запускать по средам в 20:00 МСК.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            default=None,
            help='Дата игры в формате YYYY-MM-DD (по умолчанию — ближайшая пятница)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, какие игры и составы будут обработаны',
        )

    def handle(self, *args, **options):
        if options['date']:
            try:
                game_date = date.fromisoformat(options['date'])
            except ValueError:
                self.stdout.write(self.style.ERROR('Неверный формат даты. Используйте YYYY-MM-DD.'))
                return
        else:
            game_date = next_friday(moscow_today())

        dry_run = options.get('dry_run', False)

        # Синхронизация записей из Telegram (signups_next.json) в Django GameSignup
        # Используем дату из файла — чтобы записи попали в ту игру, на которую люди писали «+»
        signups_data = load_signups_from_file()
        if signups_data and signups_data.get('game_date'):
            try:
                file_game_date = date.fromisoformat(signups_data['game_date'])
                added = sync_signups_to_django(file_game_date, signups_data, dry_run)
                if added and not dry_run:
                    self.stdout.write(self.style.SUCCESS(f'Из чата добавлено записей на игру {file_game_date}: {added}'))
            except (ValueError, TypeError):
                pass

        games = Game.objects.filter(date=game_date).prefetch_related('signups')

        if not games.exists():
            self.stdout.write(self.style.WARNING(f'Игр на {game_date} не найдено.'))
            return

        for game in games:
            signups = list(game.signups.select_related('player').order_by('created_at'))
            players = [s.player for s in signups]
            if len(players) < TOTAL_PLAYERS:
                self.stdout.write(
                    self.style.WARNING(
                        f'Игра {game_date} (date_id={game.date_id}): записано {len(players)} — '
                        f'нужно {TOTAL_PLAYERS} ({TOTAL_GOALKEEPERS} вр + {TOTAL_NON_GOALKEEPERS} полевых/запасных).'
                    )
                )
                continue
            players = select_match_players_from_signups(signups)
            validation_error = validate_match_requirements(players)
            if validation_error:
                self.stdout.write(
                    self.style.WARNING(
                        f'Игра {game_date} (date_id={game.date_id}): {validation_error}'
                    )
                )
                continue

            team1, team2, difference = balance_teams(players)
            if dry_run:
                self.stdout.write(f'Игра {game_date} (date_id={game.date_id}): Белые {len(team1)}, Черные {len(team2)}, разница рейтинга {difference}')
                for p in team1:
                    self.stdout.write(f'  Белые: {p.name}')
                for p in team2:
                    self.stdout.write(f'  Черные: {p.name}')
                continue

            replace_game_lineups_from_balanced_teams(game, team1, team2)
            message = build_lineup_message(
                game_date=game.date,
                team1_name=game.team1_name,
                team2_name=game.team2_name,
                team1_players=team1,
                team2_players=team2,
                difference=difference,
            )
            sent, info = send_to_telegram(message)
            self.stdout.write(
                self.style.SUCCESS(
                    f'Игра {game_date}: составы сгенерированы — Белые {len(team1)}, Черные {len(team2)} (разница {difference})'
                )
            )
            if sent:
                self.stdout.write(self.style.SUCCESS(f'Игра {game_date}: составы отправлены в Telegram.'))
            else:
                self.stdout.write(self.style.WARNING(f'Игра {game_date}: отправка в Telegram не выполнена ({info})'))

        if not dry_run:
            self.stdout.write(self.style.SUCCESS('Готово.'))
