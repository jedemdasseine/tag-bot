"""
Кастомные фильтры для работы с датами в русском формате
"""
from django import template
from datetime import date

register = template.Library()

RUSSIAN_MONTHS = {
    1: 'Январь',
    2: 'Февраль',
    3: 'Март',
    4: 'Апрель',
    5: 'Май',
    6: 'Июнь',
    7: 'Июль',
    8: 'Август',
    9: 'Сентябрь',
    10: 'Октябрь',
    11: 'Ноябрь',
    12: 'Декабрь',
}

RUSSIAN_MONTHS_SHORT = {
    1: 'Янв',
    2: 'Фев',
    3: 'Мар',
    4: 'Апр',
    5: 'Май',
    6: 'Июн',
    7: 'Июл',
    8: 'Авг',
    9: 'Сен',
    10: 'Окт',
    11: 'Ноя',
    12: 'Дек',
}


@register.filter
def russian_month(value):
    """Возвращает русское название месяца"""
    if isinstance(value, date):
        return RUSSIAN_MONTHS.get(value.month, '')
    return ''


@register.filter
def russian_month_short(value):
    """Возвращает короткое русское название месяца"""
    if isinstance(value, date):
        return RUSSIAN_MONTHS_SHORT.get(value.month, '')
    return ''


@register.filter
def stars(value):
    """Возвращает строку со звездами по рейтингу (1-5)"""
    try:
        rating = int(value)
        return '⭐' * min(max(rating, 0), 5)
    except (ValueError, TypeError):
        return ''
