from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("matching", "0021_star_units")]
    operations = [
        migrations.AddField(
            model_name="aicallattempt", name="timing",
            field=models.JSONField(null=True, blank=True),
        ),
    ]
