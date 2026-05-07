# Generated manually for Max Messenger support

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('teams', '0009_add_player_encoded_id'),
    ]

    operations = [
        migrations.AddField(
            model_name='player',
            name='max_id',
            field=models.CharField(
                blank=True,
                help_text='ID пользователя в Max Messenger',
                max_length=32,
                null=True,
                unique=True,
                verbose_name='Max ID',
            ),
        ),
        migrations.AddField(
            model_name='player',
            name='max_username',
            field=models.CharField(
                blank=True,
                help_text='Username в Max (без @)',
                max_length=64,
                null=True,
                unique=True,
                verbose_name='Max @username',
            ),
        ),
    ]
