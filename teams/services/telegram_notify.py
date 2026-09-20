# -*- coding: utf-8 -*-
"""Утилиты отправки сообщений о составах в Telegram."""
import os
from datetime import datetime
from pathlib import Path
from urllib import error, parse, request


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def get_env_value(key: str) -> str:
    """Берёт переменную из окружения, fallback — из .env в корне проекта."""
    val = (os.getenv(key) or '').strip()
    if val:
        return val
    env_path = PROJECT_ROOT / '.env'
    if not env_path.exists():
        return ''
    try:
        with env_path.open('r', encoding='utf-8') as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                k, v = line.split('=', 1)
                if k.strip() == key:
                    return v.strip().strip('"').strip("'")
    except OSError:
        return ''
    return ''


def player_label(player) -> str:
    nick = (getattr(player, 'telegram_username', None) or '').strip()
    return f'@{nick}' if nick else player.name


def build_lineup_message(
    *,
    game_date,
    team1_name: str,
    team2_name: str,
    team1_players,
    team2_players,
    difference: float | None = None,
    include_kickoff: bool = False,
) -> str:
    lines = [f'⚽️ <b>Составы на игру {game_date.strftime("%d.%m.%Y")}</b>']
    if include_kickoff:
        kickoff = datetime(game_date.year, game_date.month, game_date.day, 20, 30)
        lines.append(f'🕒 Игра: <b>{kickoff.strftime("%d.%m.%Y %H:%M")} (МСК)</b>')
    lines.append('')
    lines.append(f'🔵 <b>{team1_name}</b> ({len(team1_players)}):')
    lines.extend([f'{i + 1}. {player_label(p)}' for i, p in enumerate(team1_players)])
    lines.append('')
    lines.append(f'🔴 <b>{team2_name}</b> ({len(team2_players)}):')
    lines.extend([f'{i + 1}. {player_label(p)}' for i, p in enumerate(team2_players)])
    if difference is not None:
        lines.append(f'⚖️ Разница рейтинга: <b>{difference}</b>')
    lines.append('✅ Максимально ровные составы')
    return '\n'.join(lines)


def send_to_telegram(text: str) -> tuple[bool, str]:
    token = get_env_value('BOT_TOKEN')
    chat_id = get_env_value('CHAT_ID')
    if not token or not chat_id:
        return False, 'BOT_TOKEN/CHAT_ID не заданы в окружении.'

    url = f'https://api.telegram.org/bot{token}/sendMessage'
    payload = parse.urlencode(
        {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'HTML',
            'disable_web_page_preview': 'true',
        }
    ).encode('utf-8')
    req = request.Request(url, data=payload, method='POST')
    try:
        with request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode('utf-8', errors='ignore')
            if '"ok":true' in body:
                return True, 'OK'
            return False, f'Telegram API error: {body[:300]}'
    except error.URLError as exc:
        return False, f'Ошибка отправки в Telegram: {exc}'
