from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('teams', '0011_remove_player_max_id_max_username'),
    ]

    operations = [
        migrations.AddField(
            model_name='player',
            name='avatar',
            field=models.ImageField(
                blank=True,
                help_text='Загрузите изображение игрока (jpg/png/webp).',
                null=True,
                upload_to='avatars/',
                verbose_name='Аватар',
            ),
        ),
    ]
