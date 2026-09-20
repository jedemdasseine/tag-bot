# -*- coding: utf-8 -*-
"""Представления, связанные с играми и расписанием."""
from datetime import date, timedelta

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from teams.forms import GameCreateForm, GameEditForm
from teams.models import Game, GameSignup, Player
from teams.selectors.games import games_for_lineup_history, get_game_detail_context
from teams.services import (
    balance_teams,
    effective_team_rating,
    GameService,
    SelectionService,
    TOTAL_GOALKEEPERS,
    TOTAL_NON_GOALKEEPERS,
    TOTAL_PLAYERS,
    validate_match_requirements,
)
from teams.services.telegram_notify import build_lineup_message, send_to_telegram
from teams.utils import db_retry


def _next_friday(from_date: date) -> date:
    """Возвращает ближайшую пятницу (включая текущий день, если это пятница)."""
    days = (4 - from_date.weekday()) % 7
    return from_date + timedelta(days=days)


def games_list(request):
    """Список всех игр."""
    games = Game.objects.all()
    return render(request, 'teams/games/games_list.html', {'games': games})


def schedule(request):
    """Расписание игр — предстоящие игры, по клику можно записаться."""
    today = date.today()
    upcoming = Game.objects.upcoming_for_schedule(today)
    return render(request, 'teams/games/schedule.html', {'games': upcoming})


def game_detail(request, game_id):
    """Детальная страница игры."""
    game = get_object_or_404(Game, date_id=game_id)
    has_stats = game.player_stats.exists()
    has_score = (game.team1_score or 0) + (game.team2_score or 0) > 0
    if has_score and not has_stats:
        game.recalculate_scores_from_stats()
        messages.warning(
            request,
            'Счёт был сброшен: без составов счёт не отображается. Заполните статистику в редактировании.',
        )
    context = get_game_detail_context(game, request)
    context['has_lineups'] = bool(context['team1_stats'] or context['team2_stats'])
    return render(request, 'teams/games/game_detail.html', context)


@db_retry
def game_create(request):
    """Создание новой игры из сформированных команд."""
    selected_ids = SelectionService.get_selected_ids(request.session)
    if len(selected_ids) < 2:
        messages.error(request, 'Нужно минимум 2 игрока для создания игры!')
        return redirect('index')

    selected_players = Player.objects.filter(id__in=selected_ids)
    selected_players_list = list(selected_players)
    match_error = validate_match_requirements(selected_players_list, exact_total=True)
    if match_error:
        messages.error(
            request,
            f'Для создания игры нужен формат {TOTAL_PLAYERS} игроков: '
            f'{TOTAL_GOALKEEPERS} вратаря и {TOTAL_NON_GOALKEEPERS} полевых/запасных. {match_error}',
        )
        return redirect('index')
    team1, team2, difference = balance_teams(selected_players_list)

    if request.method == 'POST':
        form = GameCreateForm(team1, team2, data=request.POST)
        if form.is_valid():
            game = form.save()
            request.session[SelectionService.SESSION_KEY] = SelectionService.clear()
            request.session.modified = True
            messages.success(request, 'Игра успешно создана!')
            return redirect('game_detail', game_id=game.date_id)
        for err in form.non_field_errors():
            messages.error(request, err)
        for field, errs in form.errors.items():
            for e in errs:
                messages.error(request, f'{field}: {e}')
    else:
        form = GameCreateForm(team1, team2)

    context = {
        'team1': team1,
        'team2': team2,
        'team1_rating': effective_team_rating(team1),
        'team2_rating': effective_team_rating(team2),
        'difference': difference,
        'default_date': str(_next_friday(date.today())),
        'form': form,
    }
    return render(request, 'teams/games/game_create.html', context)


@db_retry
def game_edit(request, game_id):
    """Редактирование игры."""
    game = get_object_or_404(Game, date_id=game_id)
    team1_stats = list(game.player_stats.filter(team_number=1).select_related('player'))
    team2_stats = list(game.player_stats.filter(team_number=2).select_related('player'))
    has_stats = bool(team1_stats) or bool(team2_stats)
    signups = list(game.signups.select_related('player').order_by('created_at'))
    signups_count = len(signups)
    paid_signups_count = sum(1 for s in signups if s.is_paid)
    can_create_lineup = not has_stats and signups_count >= TOTAL_PLAYERS
    form = GameEditForm(game)

    if request.method == 'POST':
        if 'create_lineup' in request.POST and can_create_lineup:
            try:
                count = GameService.create_lineup_from_signups(game)
                messages.success(request, f'Составы созданы для {count} игроков.')
                return redirect('game_edit', game_id=game.date_id)
            except Exception as e:
                messages.error(request, f'Ошибка: {str(e)}')
        else:
            form = GameEditForm(game, data=request.POST)
            if form.is_valid():
                today = date.today()
                err = form.validate_future_game_window(
                    today=today,
                    team1_stats=team1_stats,
                    team2_stats=team2_stats,
                )
                if err:
                    messages.error(request, err)
                else:
                    try:
                        form.save(team1_stats, team2_stats)
                        messages.success(request, 'Игра успешно обновлена!')
                        return redirect('game_detail', game_id=game.date_id)
                    except Exception as e:
                        messages.error(
                            request,
                            f'Ошибка сохранения: {str(e)}. Проверьте данные и попробуйте снова.',
                        )
            else:
                for field, errs in form.errors.items():
                    for e in errs:
                        messages.error(request, f'{field}: {e}')

    team1_stats = list(game.player_stats.filter(team_number=1).select_related('player'))
    team2_stats = list(game.player_stats.filter(team_number=2).select_related('player'))
    today = date.today()
    week_ahead = today + timedelta(days=7)
    is_future_game = today <= game.date <= week_ahead
    block_empty_save = is_future_game and not (team1_stats or team2_stats)

    context = {
        'game': game,
        'team1_stats': team1_stats,
        'team2_stats': team2_stats,
        'can_create_lineup': can_create_lineup,
        'signups': signups,
        'signups_count': signups_count,
        'paid_signups_count': paid_signups_count,
        'block_empty_save': block_empty_save,
        'form': form,
    }
    return render(request, 'teams/games/game_edit.html', context)


@require_http_methods(['POST'])
@db_retry
def game_signup_add(request, game_id):
    """Записаться на игру: только игроки из базы."""
    game = get_object_or_404(Game, date_id=game_id)
    player_id = request.POST.get('player_id')
    if not player_id:
        messages.error(
            request,
            'Выберите игрока из списка. Если вас нет в базе — попросите администратора добавить (кнопка «Администратор»).',
        )
        return redirect('game_detail', game_id=game_id)
    try:
        player_id = int(player_id)
    except ValueError:
        messages.error(request, 'Неверный игрок.')
        return redirect('game_detail', game_id=game_id)
    player = get_object_or_404(Player, id=player_id)
    if GameSignup.objects.filter(game=game, player=player).exists():
        messages.info(request, f'{player.name} уже записан.')
        return redirect('game_detail', game_id=game_id)

    signups_qs = game.signups.select_related('player')
    total = signups_qs.count()
    gk_count = signups_qs.filter(player__goalkeeper=True).count()
    non_gk_count = total - gk_count
    if total >= TOTAL_PLAYERS:
        messages.error(request, f'Лимит записи достигнут: {TOTAL_PLAYERS} игроков.')
        return redirect('game_detail', game_id=game_id)
    if player.goalkeeper and gk_count >= TOTAL_GOALKEEPERS:
        messages.error(request, f'Лимит вратарей достигнут: {TOTAL_GOALKEEPERS}.')
        return redirect('game_detail', game_id=game_id)
    if not player.goalkeeper and non_gk_count >= TOTAL_NON_GOALKEEPERS:
        messages.error(
            request,
            f'Лимит полевых/запасных достигнут: {TOTAL_NON_GOALKEEPERS}.',
        )
        return redirect('game_detail', game_id=game_id)

    created = GameService.add_signup(game, player)
    if created:
        messages.success(request, f'{player.name} записан на игру!')
    else:
        messages.info(request, f'{player.name} уже записан.')
    return redirect('game_detail', game_id=game_id)


@require_http_methods(['POST'])
@db_retry
def game_signup_toggle_paid(request, game_id):
    """Обновляет статус оплаты у записи на игру."""
    game = get_object_or_404(Game, date_id=game_id)
    signup_id = request.POST.get('signup_id')
    if not signup_id:
        return redirect('game_detail', game_id=game_id)
    try:
        signup_id = int(signup_id)
    except ValueError:
        return redirect('game_detail', game_id=game_id)
    signup = get_object_or_404(GameSignup, id=signup_id, game=game)
    signup.is_paid = request.POST.get('is_paid') == 'on'
    signup.save(update_fields=['is_paid'])
    if signup.is_paid:
        messages.success(request, f'{signup.player.name}: отмечено "Оплатил".')
    else:
        messages.info(request, f'{signup.player.name}: отмечено "Не оплатил".')
    return redirect('game_detail', game_id=game_id)


@require_http_methods(['POST'])
@db_retry
def game_send_telegram(request, game_id):
    """Отправляет сформированные составы конкретной игры в Telegram."""
    game = get_object_or_404(Game, date_id=game_id)
    team1 = [s.player for s in game.player_stats.filter(team_number=1).select_related('player')]
    team2 = [s.player for s in game.player_stats.filter(team_number=2).select_related('player')]
    text = ''
    if team1 or team2:
        text = build_lineup_message(
            game_date=game.date,
            team1_name=game.team1_name,
            team2_name=game.team2_name,
            team1_players=team1,
            team2_players=team2,
            include_kickoff=True,
        )
    if not text:
        messages.error(request, 'Сначала сформируйте составы игры, затем отправляйте в Telegram.')
        return redirect('game_detail', game_id=game_id)
    ok, info = send_to_telegram(text)
    if ok:
        messages.success(request, 'Составы отправлены в Telegram.')
    else:
        messages.error(request, f'Не удалось отправить в Telegram: {info}')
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
    games_with_lineups = games_for_lineup_history(date.today(), limit=50)
    return render(
        request,
        'teams/games/lineup_history.html',
        {'games_with_lineups': games_with_lineups},
    )
