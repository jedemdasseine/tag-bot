from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from .models import Player, Game, GamePlayerStats, GameSignup


class PlayerRoleListFilter(SimpleListFilter):
    """Фильтр по роли: Полевые / Вратари."""
    title = 'Роль'
    parameter_name = 'role'

    def lookups(self, request, model_admin):
        return (
            ('field', '⚽ Полевые'),
            ('goalkeeper', '🥅 Вратари'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'field':
            return queryset.filter(goalkeeper=False)
        if self.value() == 'goalkeeper':
            return queryset.filter(goalkeeper=True)
        return queryset


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    change_list_template = 'admin/teams/player/change_list.html'
    list_display = ('name', 'telegram_username', 'encoded_id', 'telegram_id', 'rating', 'trophies', 'goals', 'goalkeeper', 'get_emoji_display')
    list_editable = ('goalkeeper',)  # Менять Вратарь/Полевой прямо в списке
    list_filter = (PlayerRoleListFilter, 'rating', 'trophies', 'goals')
    search_fields = ('name', 'position', 'notes', 'telegram_id', 'telegram_username')
    ordering = ('goalkeeper', '-rating', 'name')  # Сначала полевые, потом вратари — группы вместе
    readonly_fields = ('rating',)
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'avatar', 'rating', 'trophies', 'goals', 'position'),
            'description': 'Рейтинг пересчитывается автоматически из навыков (1..5). Голы синхронизируются из статистики матчей. Роль — в списке игроков (колонка Вратарь ✓/☐).'
        }),
        ('Роль на поле', {
            'fields': ('goalkeeper',),
            'description': '✓ Вратарь / ☐ Полевой'
        }),
        ('Связь с Telegram', {
            'fields': ('telegram_username', 'telegram_id',),
            'description': 'Username (без @) или ID — запись «+» в чате привязывается к игроку. ID можно узнать через @userinfobot.'
        }),
        ('Оценки навыков', {
            'fields': ('technique', 'speed', 'shot', 'stamina', 'passing', 'defense'),
            'description': 'Оценки от 1 до 10'
        }),
        ('Дополнительно', {
            'fields': ('notes',),
            'classes': ('wide',)
        }),
    )
    
    def get_emoji_display(self, obj):
        return obj.get_emoji()
    get_emoji_display.short_description = 'Достижения'


class GamePlayerStatsInline(admin.TabularInline):
    model = GamePlayerStats
    extra = 0
    fields = ('player', 'team_number', 'goals', 'assists', 'match_rating', 'played')
    readonly_fields = ()


class GameSignupInline(admin.TabularInline):
    model = GameSignup
    extra = 0
    fields = ('player', 'is_paid', 'created_at')
    readonly_fields = ('created_at',)
    can_delete = True


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('date', 'team1_name', 'team1_score', 'team2_score', 'team2_name', 'created_at')
    list_filter = ('date', 'created_at')
    search_fields = ('team1_name', 'team2_name', 'notes')
    ordering = ('-date', '-created_at')
    inlines = [GameSignupInline, GamePlayerStatsInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('date', 'team1_name', 'team2_name', 'team1_score', 'team2_score')
        }),
        ('Дополнительно', {
            'fields': ('notes',),
            'classes': ('wide',)
        }),
    )


@admin.register(GamePlayerStats)
class GamePlayerStatsAdmin(admin.ModelAdmin):
    list_display = ('game', 'player', 'team_number', 'goals', 'assists', 'match_rating', 'played')
    list_filter = ('team_number', 'played', 'game__date')
    search_fields = ('player__name', 'game__team1_name', 'game__team2_name')
    ordering = ('-game__date', 'team_number', 'player__name')


@admin.register(GameSignup)
class GameSignupAdmin(admin.ModelAdmin):
    list_display = ('game', 'player', 'is_paid', 'created_at', 'delete_link')
    list_editable = ('is_paid',)
    list_filter = ('game__date', 'is_paid')
    search_fields = ('player__name', 'player__telegram_username')
    ordering = ('-game__date', 'created_at')
    list_per_page = 50
    actions = None  # Полностью отключаем стандартные действия
    
    def get_actions(self, request):
        """Полностью отключаем панель действий."""
        actions = super().get_actions(request)
        return {}  # Возвращаем пустой словарь
    
    def delete_link(self, obj):
        """Красная кнопка удаления для каждой записи."""
        from django.utils.html import format_html
        from django.urls import reverse
        url = reverse('admin:teams_gamesignup_delete', args=[obj.pk])
        return format_html(
            '<a href="{}" class="button delete-button" style="background-color: #dc3545 !important; color: white !important; padding: 5px 10px !important; text-decoration: none !important; border-radius: 4px !important; border: none !important; display: inline-block !important;">🗑️ Удалить</a>',
            url
        )
    delete_link.short_description = 'Действия'
    
    class Media:
        css = {
            'all': ('admin/css/custom_delete_buttons.css',)
        }