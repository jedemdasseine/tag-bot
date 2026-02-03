"""
Создать единственного суперпользователя admin с паролем admin.

Все остальные пользователи с правами суперпользователя или staff лишаются этих прав —
остаётся только admin/admin.

Использование:
  python manage.py create_admin_user

Логин: admin
Пароль: admin
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin'
ADMIN_EMAIL = 'admin@example.com'


class Command(BaseCommand):
    help = 'Сделать admin/admin единственным суперпользователем (остальных лишить прав)'

    def handle(self, *args, **options):
        # 1. Убрать суперпользователя и staff у всех, кроме admin
        others = User.objects.exclude(username=ADMIN_USERNAME).filter(
            Q(is_superuser=True) | Q(is_staff=True)
        )
        count = others.count()
        if count:
            others.update(is_superuser=False, is_staff=False)
            self.stdout.write(self.style.WARNING(f'Сняты права суперпользователя/staff у {count} пользователей.'))

        # 2. Создать или обновить admin
        if User.objects.filter(username=ADMIN_USERNAME).exists():
            user = User.objects.get(username=ADMIN_USERNAME)
            user.set_password(ADMIN_PASSWORD)
            user.is_staff = True
            user.is_superuser = True
            user.email = ADMIN_EMAIL or user.email
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Пользователь «{ADMIN_USERNAME}» обновлён, пароль «{ADMIN_PASSWORD}».'))
        else:
            User.objects.create_superuser(
                username=ADMIN_USERNAME,
                email=ADMIN_EMAIL,
                password=ADMIN_PASSWORD,
            )
            self.stdout.write(self.style.SUCCESS(f'Создан суперпользователь: логин «{ADMIN_USERNAME}», пароль «{ADMIN_PASSWORD}».'))

        self.stdout.write('')
        self.stdout.write('Единственный суперпользователь:')
        self.stdout.write('  Вход: http://localhost:8000/admin/login/')
        self.stdout.write(f'  Логин: {ADMIN_USERNAME}')
        self.stdout.write(f'  Пароль: {ADMIN_PASSWORD}')
