# -*- coding: utf-8 -*-
"""Авторизация по initData Telegram Mini App."""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.cache import never_cache

from teams.models import Player
from teams.services.telegram_auth import validate_init_data, get_user_from_init_data

SESSION_KEY = 'telegram_player_id'


@require_http_methods(['POST'])
@ensure_csrf_cookie
@never_cache
def auth_telegram(request):
    """
    POST /api/auth/telegram/ с JSON { "init_data": "..." }.
    Валидирует initData, находит игрока по telegram_id/username, сохраняет в сессию.
    """
    import json
    try:
        body = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)

    init_data = body.get('init_data') or body.get('initData')
    if not init_data:
        return JsonResponse({'ok': False, 'error': 'init_data_required'}, status=400)

    validated = validate_init_data(init_data)
    if not validated:
        return JsonResponse({'ok': False, 'error': 'invalid_init_data'}, status=403)

    user_data = get_user_from_init_data(validated)
    if not user_data:
        return JsonResponse({'ok': False, 'error': 'no_user_in_init_data'}, status=400)

    telegram_id = str(user_data.get('id', ''))
    username = (user_data.get('username') or '').strip().lstrip('@')

    player = None
    if telegram_id:
        player = Player.objects.filter(telegram_id=telegram_id).first()
    if not player and username:
        player = Player.objects.filter(telegram_username__iexact=username).first()

    if not player:
        return JsonResponse({
            'ok': False,
            'error': 'player_not_found',
            'message': 'Игрок с таким Telegram не найден в базе. Обратитесь к администратору.',
        }, status=404)

    request.session[SESSION_KEY] = player.id
    request.session.modified = True
    return JsonResponse({
        'ok': True,
        'player_id': player.id,
        'player_name': player.name,
    })
