from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('teams', '0014_player_rating_max_5'),
    ]

    operations = [
        migrations.AddField(
            model_name='gamesignup',
            name='is_paid',
            field=models.BooleanField(default=False, verbose_name='Оплатил'),
        ),
    ]
