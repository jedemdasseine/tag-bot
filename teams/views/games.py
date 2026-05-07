# -*- coding: utf-8 -*-
"""Представления, связанные с играми и расписанием."""
from datetime import date, timedelta
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from teams.models import Player, Game, GameSignup
from teams.utils import db_retry
from teams.services import balance_teams, effective_team_rating, GameService, SelectionService


def games_list(request):
    """Список всех игр."""
    games = Game.objects.all()
    return render(request, 'teams/games/games_list.html', {'games': games})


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
    game = get_object_or_404(Game, date_id=game_id)
    team1_stats = game.player_stats.filter(team_number=1).select_related('player')
    team2_stats = game.player_stats.filter(team_number=2).select_related('player')
    has_stats = team1_stats.exists() or team2_stats.exists()
    has_score = (game.team1_score or 0) + (game.team2_score or 0) > 0
    if has_score and not has_stats:
        GameService._recalculate_scores_from_stats(game)
        game.save()
        messages.warning(
            request,
            'Счёт был сброшен: без составов счёт не отображается. Заполните статистику в редактировании.'
        )
    signups = game.signups.select_related('player').order_by('created_at')
    signed_up_ids = list(signups.values_list('player_id', flat=True))
    players_for_signup = Player.objects.exclude(id__in=signed_up_ids).order_by('name')
    is_upcoming = game.date >= date.today()

    current_player = None
    show_one_tap = False
    telegram_player_id = request.session.get('telegram_player_id')
    if telegram_player_id:
        try:
            current_player = Player.objects.get(id=telegram_player_id)
            if current_player and current_player.id not in signed_up_ids and is_upcoming:
                show_one_tap = True
        except Player.DoesNotExist:
            pass

    context = {
        'game': game,
        'team1_stats': team1_stats,
        'team2_stats': team2_stats,
        'signups': signups,
        'players_for_signup': players_for_signup,
        'is_upcoming': is_upcoming,
        'current_player': current_player,
        'show_one_tap': show_one_tap,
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
        return redirect('game_detail', game_id=game.date_id)

    context = {
        'team1': team1,
        'team2': team2,
        'team1_rating': effective_team_rating(team1),
        'team2_rating': effective_team_rating(team2),
        'difference': difference,
        'default_date': str(date.today()),
    }
    return render(request, 'teams/games/game_create.html', context)


@db_retry
def game_edit(request, game_id):
    """Редактирование игры."""
    game = get_object_or_404(Game, date_id=game_id)
    team1_stats = game.player_stats.filter(team_number=1).select_related('player')
    team2_stats = game.player_stats.filter(team_number=2).select_related('player')
    has_stats = team1_stats.exists() or team2_stats.exists()
    signups = game.signups.select_related('player').all()
    can_create_lineup = not has_stats and signups.count() >= 2

    if request.method == 'POST':
        if 'create_lineup' in request.POST and can_create_lineup:
            try:
                count = GameService.create_lineup_from_signups(game)
                messages.success(request, f'Составы созданы для {count} игроков.')
                return redirect('game_edit', game_id=game.date_id)
            except Exception as e:
                messages.error(request, f'Ошибка: {str(e)}')
        else:
            try:
                from datetime import datetime
                today = date.today()
                week_ahead = today + timedelta(days=7)
                date_val = request.POST.get('date')
                game_date = game.date
                if date_val:
                    try:
                        game_date = datetime.strptime(str(date_val), '%Y-%m-%d').date()
                    except (ValueError, TypeError):
                        pass
                is_future_game = today <= game_date <= week_ahead
                has_any_players = team1_stats.exists() or team2_stats.exists()
                if is_future_game and not has_any_players:
                    messages.error(
                        request,
                        'Нельзя сохранить будущую игру (1 неделя) с пустыми составами. '
                        'Запишите игроков на игру и создайте составы.'
                    )
                else:
                    GameService.update_game_and_stats(
                        game, list(team1_stats), list(team2_stats), request.POST
                    )
                    messages.success(request, 'Игра успешно обновлена!')
                    return redirect('game_detail', game_id=game.date_id)
            except Exception as e:
                messages.error(
                    request,
                    f'Ошибка сохранения: {str(e)}. Проверьте данные и попробуйте снова.'
                )
                team1_stats = game.player_stats.filter(team_number=1).select_related('player')
                team2_stats = game.player_stats.filter(team_number=2).select_related('player')

    today = date.today()
    week_ahead = today + timedelta(days=7)
    is_future_game = today <= game.date <= week_ahead
    block_empty_save = is_future_game and not (team1_stats.exists() or team2_stats.exists())

    context = {
        'game': game,
        'team1_stats': team1_stats,
        'team2_stats': team2_stats,
        'can_create_lineup': can_create_lineup,
        'signups_count': signups.count(),
        'block_empty_save': block_empty_save,
    }
    return render(request, 'teams/games/game_edit.html', context)


@require_http_methods(['POST'])
@db_retry
def game_signup_add(request, game_id):
    """Записаться на игру: только игроки из базы."""
    game = get_object_or_404(Game, date_id=game_id)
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
def game_delete(request, game_id):
    """Удаление игры (если не состоялась)."""
    game = get_object_or_404(Game, date_id=game_id)
    date_str = game.date.strftime('%d.%m.%Y')
    game.delete()
    messages.success(request, f'Игра от {date_str} удалена.')
    return redirect('games_list')


@require_http_methods(['POST'])
@db_retry
def game_signup_remove(request, game_id):
    """Отменить запись на игру."""
    game = get_object_or_404(Game, date_id=game_id)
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
    """Список всех записей на игры с пагинацией (30 на страницу)."""
    from django.core.paginator import Paginator
    qs = GameSignup.objects.select_related('game', 'player').order_by('-game__date', '-created_at')
    paginator = Paginator(qs, 30)
    page_num = request.GET.get('page', 1)
    try:
        page = paginator.page(int(page_num))
    except (ValueError, TypeError):
        page = paginator.page(1)
    context = {'signups': page, 'page_obj': page, 'paginator': paginator}
    return render(request, 'teams/games/signups_list.html', context)


def lineup_history(request):
    """История составов — прошедшие игры с раскладками команд."""
    today = date.today()
    past_games = (
        Game.objects.filter(date__lt=today)
        .prefetch_related('player_stats__player')
        .order_by('-date')[:50]
    )
    games_with_lineups = []
    for game in past_games:
        team1 = list(game.player_stats.filter(team_number=1).select_related('player'))
        team2 = list(game.player_stats.filter(team_number=2).select_related('player'))
        games_with_lineups.append({
            'game': game,
            'team1_players': [s.player for s in team1],
            'team2_players': [s.player for s in team2],
        })
    return render(
        request,
        'teams/games/lineup_history.html',
        {'games_with_lineups': games_with_lineups}
    )
