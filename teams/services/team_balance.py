# -*- coding: utf-8 -*-
"""Балансировка команд: распределение игроков по рейтингу с точностью до 0.1."""

FIELD_PLAYERS_PER_TEAM = 7
SUBSTITUTES_PER_TEAM = 1
GOALKEEPERS_PER_TEAM = 1
NON_GOALKEEPERS_PER_TEAM = FIELD_PLAYERS_PER_TEAM + SUBSTITUTES_PER_TEAM  # 8
TOTAL_PLAYERS = 18
TOTAL_GOALKEEPERS = GOALKEEPERS_PER_TEAM * 2  # 2
TOTAL_NON_GOALKEEPERS = NON_GOALKEEPERS_PER_TEAM * 2  # 16
MAX_PLAYERS_PER_TEAM = NON_GOALKEEPERS_PER_TEAM + GOALKEEPERS_PER_TEAM  # 9
MIN_DIFFERENCE = 0.1  # Хороший баланс — разница не более 0.1


def _effective_rating(player):
    """Рейтинг с точностью до 0.1: rating + доля от навыков (technique, speed, shot и т.д.)."""
    base = float(getattr(player, 'rating', 1))
    skills = (
        getattr(player, 'technique', 5) + getattr(player, 'speed', 5) +
        getattr(player, 'shot', 5) + getattr(player, 'stamina', 5) +
        getattr(player, 'passing', 5) + getattr(player, 'defense', 5)
    )
    # Навыки 6–60 дают дробную часть 0.01–0.1
    fraction = round((skills - 30) / 300, 2)
    return round(base + fraction, 1)


def effective_team_rating(players):
    """Сумма эффективного рейтинга команды с точностью до 0.1."""
    return round(sum(_effective_rating(player) for player in players), 1)


def _improve_balance(team1, team2, get_rating):
    """Пытаемся улучшить баланс перестановкой игроков между командами."""
    r1 = sum(get_rating(p) for p in team1)
    r2 = sum(get_rating(p) for p in team2)
    diff = abs(r1 - r2)
    improved = True
    while improved:
        improved = False
        for a in team1:
            for b in team2:
                new_r1 = r1 - get_rating(a) + get_rating(b)
                new_r2 = r2 - get_rating(b) + get_rating(a)
                new_diff = abs(new_r1 - new_r2)
                if new_diff < diff:
                    team1.remove(a)
                    team2.remove(b)
                    team1.append(b)
                    team2.append(a)
                    r1, r2 = new_r1, new_r2
                    diff = new_diff
                    improved = True
                    break
            if improved:
                break
    return diff


def select_match_players(players):
    """
    Возвращает ровно 18 игроков в формате матча:
    2 вратаря + 16 остальных (по 7 полевых и 1 запасной на команду).
    Если игроков больше лимита — лишние отсекаются.
    """
    goalkeepers = [p for p in players if getattr(p, 'goalkeeper', False)]
    others = [p for p in players if not getattr(p, 'goalkeeper', False)]
    selected_goalkeepers = goalkeepers[:TOTAL_GOALKEEPERS]
    selected_others = others[:TOTAL_NON_GOALKEEPERS]
    return selected_others + selected_goalkeepers


def select_match_players_from_signups(signups):
    """
    Отбирает 18 игроков из записей на игру с приоритетом оплаты:
    сначала оплатившие, затем неоплатившие; внутри группы — по времени записи.
    """
    ordered = sorted(
        signups,
        key=lambda s: (not bool(getattr(s, 'is_paid', False)), getattr(s, 'created_at', None)),
    )
    goalkeepers = [s.player for s in ordered if getattr(s.player, 'goalkeeper', False)]
    others = [s.player for s in ordered if not getattr(s.player, 'goalkeeper', False)]
    selected_goalkeepers = goalkeepers[:TOTAL_GOALKEEPERS]
    selected_others = others[:TOTAL_NON_GOALKEEPERS]
    return selected_others + selected_goalkeepers


def validate_match_requirements(players, *, exact_total: bool = False):
    """Проверяет требования к составу на матч 18 человек."""
    goalkeepers = [p for p in players if getattr(p, 'goalkeeper', False)]
    others = [p for p in players if not getattr(p, 'goalkeeper', False)]
    total = len(players)
    if exact_total and total != TOTAL_PLAYERS:
        return f'Нужно ровно {TOTAL_PLAYERS} игроков, сейчас {total}.'
    if not exact_total and total < TOTAL_PLAYERS:
        return f'Нужно ровно {TOTAL_PLAYERS} игроков, сейчас {total}.'
    if len(goalkeepers) < TOTAL_GOALKEEPERS:
        return f'Нужно {TOTAL_GOALKEEPERS} вратаря, сейчас {len(goalkeepers)}.'
    if len(others) < TOTAL_NON_GOALKEEPERS:
        return f'Нужно {TOTAL_NON_GOALKEEPERS} полевых/запасных, сейчас {len(others)}.'
    return None


def balance_teams(players):
    """
    Балансировка команд с точностью до 0.1 (минимум разницы 0.1).
    Формат: 2 вратаря + 16 полевых/запасных (по 9 игроков в команде).
    """
    if len(players) < 2:
        return players, [], 0

    goalkeepers = sorted(
        [p for p in players if getattr(p, 'goalkeeper', False)],
        key=lambda p: _effective_rating(p),
        reverse=True,
    )
    field_players = sorted(
        [p for p in players if not getattr(p, 'goalkeeper', False)],
        key=lambda p: _effective_rating(p),
        reverse=True,
    )
    field_players = field_players[:TOTAL_NON_GOALKEEPERS]

    get_r = _effective_rating
    team1_field = []
    team2_field = []
    team1_rating = 0.0
    team2_rating = 0.0

    for player in field_players:
        r = get_r(player)
        if len(team1_field) >= NON_GOALKEEPERS_PER_TEAM:
            team2_field.append(player)
            team2_rating += r
        elif len(team2_field) >= NON_GOALKEEPERS_PER_TEAM:
            team1_field.append(player)
            team1_rating += r
        elif team1_rating <= team2_rating:
            team1_field.append(player)
            team1_rating += r
        else:
            team2_field.append(player)
            team2_rating += r

    difference = _improve_balance(team1_field, team2_field, get_r)

    team1 = list(team1_field)
    team2 = list(team2_field)
    if len(goalkeepers) >= 2:
        team1.append(goalkeepers[0])
        team2.append(goalkeepers[1])
        difference = abs(
            sum(get_r(p) for p in team1) - sum(get_r(p) for p in team2)
        )
    elif len(goalkeepers) == 1:
        g = goalkeepers[0]
        if sum(get_r(p) for p in team1) <= sum(get_r(p) for p in team2):
            team1.append(g)
        else:
            team2.append(g)
        difference = abs(
            sum(get_r(p) for p in team1) - sum(get_r(p) for p in team2)
        )

    return team1, team2, round(difference, 1)
