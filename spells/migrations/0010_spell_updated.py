import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('spells', '0009_edition_ready_schema'),
    ]

    operations = [
        migrations.AddField(
            model_name='spell',
            name='updated',
            field=models.DateTimeField(auto_now=True),
        ),
    ]
