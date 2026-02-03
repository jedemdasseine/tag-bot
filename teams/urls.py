from django.urls import path
from . import views

urlpatterns = [
    path('health/', views.health, name='health'),
    path('', views.index, name='index'),
    path('roles/', views.role_model_page, name='role_model'),
    path('status/', views.status, name='status'),
    path('teams/', views.make_teams, name='teams'),
    path('player/<int:player_id>/', views.player_detail, name='player_detail'),
    path('games/', views.games_list, name='games_list'),
    path('schedule/', views.schedule, name='schedule'),
    path('game/create/', views.game_create, name='game_create'),
    path('game/<int:game_id>/', views.game_detail, name='game_detail'),
    path('game/<int:game_id>/edit/', views.game_edit, name='game_edit'),
    path('game/<int:game_id>/signup/', views.game_signup_add, name='game_signup_add'),
    path('game/<int:game_id>/unsignup/', views.game_signup_remove, name='game_signup_remove'),
    path('signups/', views.signups_list, name='signups_list'),
    path('api/toggle/', views.toggle_player, name='toggle_player'),
    path('api/clear/', views.clear_selection, name='clear_selection'),
]
