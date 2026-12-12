from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("matching", "0018_alter_aicallattempt_format_action")]

    operations = [
        migrations.AddField(
            model_name="vacancyanalysis",
            name="is_provisional",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="vacancyanalysis",
            name="quality_context",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
