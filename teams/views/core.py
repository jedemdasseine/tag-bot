# -*- coding: utf-8 -*-
"""Главная, здоровье, роли, выбор игроков (сессия)."""
import logging
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache, cache_page

from teams.models import Player
from teams.utils import db_retry
from teams.services import HealthService, PlayerService, SelectionService

logger = logging.getLogger(__name__)


@never_cache
def health(request):
    """Проверка доступности приложения и БД для мониторинга / балансировщиков."""
    if HealthService.check_db():
        return JsonResponse({'status': 'ok', 'db': 'ok'})
    logger.exception('Health check failed')
    return JsonResponse({'status': 'error', 'db': 'down'}, status=503)


@cache_page(60)
def role_model_page(request):
    """Страница с описанием ролевой модели (доступна всем)."""
    return render(request, 'teams/pages/roles.html')


def index(request):
    """Главная страница — выбор игроков."""
    PlayerService.ensure_players_loaded()
    search_query = request.GET.get('search', '').strip()
    sort_by = request.GET.get('sort', 'name')
    players = PlayerService.get_players_for_index(search_query=search_query, sort_by=sort_by)
    selected_ids = SelectionService.get_selected_ids(request.session)
    context = {
        'players': players,
        'selected_ids': selected_ids,
        'selected_count': len(selected_ids),
        'search_query': search_query,
        'sort_by': sort_by,
    }
    return render(request, 'teams/pages/index.html', context)


@cache_page(60)
def status(request):
    """Страница статуса всех игроков."""
    players = PlayerService.get_players_for_index()
    return render(request, 'teams/pages/status.html', {'players': players})


@require_http_methods(['POST'])
@db_retry
def toggle_player(request):
    """Переключение выбора игрока."""
    player_id = request.POST.get('player_id')
    if not player_id:
        return JsonResponse({'error': 'player_id required'}, status=400)
    try:
        player_id = int(player_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid player_id'}, status=400)

    selected_ids = SelectionService.get_selected_ids(request.session)
    new_ids, action = SelectionService.toggle(selected_ids, player_id)
    request.session[SelectionService.SESSION_KEY] = new_ids
    request.session.modified = True
    return JsonResponse({'action': action, 'selected_count': len(new_ids)})


@require_http_methods(['POST'])
@db_retry
def clear_selection(request):
    """Очистка выбранных игроков."""
    request.session[SelectionService.SESSION_KEY] = SelectionService.clear()
    request.session.modified = True
    return JsonResponse({'success': True})
