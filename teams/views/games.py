# -*- coding: utf-8 -*-
"""Представления, связанные с играми и расписанием."""
from datetime import date
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from teams.models import Player, Game, GameSignup
from teams.utils import db_retry
from teams.services import balance_teams, GameService, SelectionService


@cache_page(60)
def games_list(request):
    """Список всех игр."""
    games = Game.objects.all()
    return render(request, 'teams/games/games_list.html', {'games': games})


@cache_page(60)
def schedule(request):
    """Расписание игр — предстоящие игры, по клику можно записаться."""
    today = date.today()
    upcoming = (
        Game.objects.filter(date__gte=today)
        .order_by('date')
        .prefetch_related('signups')
    )
    return render(request, 'teams/games/schedule.html', {'games': upcoming})


def game_detail(request, game_id):
    """Детальная страница игры."""
    game = get_object_or_404(Game, id=game_id)
    team1_stats = game.player_stats.filter(team_number=1).select_related('player')
    team2_stats = game.player_stats.filter(team_number=2).select_related('player')
    signups = game.signups.select_related('player').order_by('created_at')
    signed_up_ids = list(signups.values_list('player_id', flat=True))
    players_for_signup = Player.objects.exclude(id__in=signed_up_ids).order_by('name')
    is_upcoming = game.date >= date.today()
    context = {
        'game': game,
        'team1_stats': team1_stats,
        'team2_stats': team2_stats,
        'signups': signups,
        'players_for_signup': players_for_signup,
        'is_upcoming': is_upcoming,
    }
    return render(request, 'teams/games/game_detail.html', context)


@db_retry
def game_create(request):
    """Создание новой игры из сформированных команд."""
    selected_ids = SelectionService.get_selected_ids(request.session)
    if len(selected_ids) < 2:
        messages.error(request, 'Нужно минимум 2 игрока для создания игры!')
        return redirect('index')

    selected_players = Player.objects.filter(id__in=selected_ids)
    team1, team2, difference = balance_teams(list(selected_players))

    if request.method == 'POST':
        game = GameService.create_game_with_stats(team1, team2, request.POST)
        request.session[SelectionService.SESSION_KEY] = SelectionService.clear()
        request.session.modified = True
        messages.success(request, 'Игра успешно создана!')
        return redirect('game_detail', game_id=game.id)

    context = {
        'team1': team1,
        'team2': team2,
        'team1_rating': sum(p.rating for p in team1),
        'team2_rating': sum(p.rating for p in team2),
        'difference': difference,
        'default_date': str(date.today()),
    }
    return render(request, 'teams/games/game_create.html', context)


@db_retry
def game_edit(request, game_id):
    """Редактирование игры."""
    game = get_object_or_404(Game, id=game_id)
    team1_stats = game.player_stats.filter(team_number=1).select_related('player')
    team2_stats = game.player_stats.filter(team_number=2).select_related('player')

    if request.method == 'POST':
        GameService.update_game_and_stats(game, list(team1_stats), list(team2_stats), request.POST)
        messages.success(request, 'Игра успешно обновлена!')
        return redirect('game_detail', game_id=game.id)

    context = {'game': game, 'team1_stats': team1_stats, 'team2_stats': team2_stats}
    return render(request, 'teams/games/game_edit.html', context)


@require_http_methods(['POST'])
@db_retry
def game_signup_add(request, game_id):
    """Записаться на игру: только игроки из базы."""
    game = get_object_or_404(Game, id=game_id)
    player_id = request.POST.get('player_id')
    if not player_id:
        messages.error(request, 'Выберите игрока из списка. Если вас нет в базе — попросите администратора добавить (кнопка «Администратор»).')
        return redirect('game_detail', game_id=game_id)
    try:
        player_id = int(player_id)
    except ValueError:
        messages.error(request, 'Неверный игрок.')
        return redirect('game_detail', game_id=game_id)
    player = get_object_or_404(Player, id=player_id)
    created = GameService.add_signup(game, player)
    if created:
        messages.success(request, f'{player.name} записан на игру!')
    else:
        messages.info(request, f'{player.name} уже записан.')
    return redirect('game_detail', game_id=game_id)


@require_http_methods(['POST'])
@db_retry
def game_signup_remove(request, game_id):
    """Отменить запись на игру."""
    game = get_object_or_404(Game, id=game_id)
    player_id = request.POST.get('player_id')
    if not player_id:
        return redirect('game_detail', game_id=game_id)
    try:
        player_id = int(player_id)
    except ValueError:
        return redirect('game_detail', game_id=game_id)
    if GameService.remove_signup(game, player_id):
        messages.success(request, 'Запись отменена.')
    return redirect('game_detail', game_id=game_id)


@db_retry
def signups_list(request):
    """Список всех записей на игры."""
    signups = GameSignup.objects.select_related('game', 'player').order_by('-game__date', '-created_at')
    context = {'signups': signups}
    return render(request, 'teams/games/signups_list.html', context)
