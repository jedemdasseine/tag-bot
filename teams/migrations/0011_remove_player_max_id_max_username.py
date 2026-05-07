# Generated manually - remove Max integration

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('teams', '0010_add_max_id_max_username'),
    ]

    operations = [
        migrations.RemoveField(model_name='player', name='max_id'),
        migrations.RemoveField(model_name='player', name='max_username'),
    ]
