from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("jobs", "0009_vacancy_url_identity_and_detail_state")]

    operations = [
        migrations.AddField(
            model_name="vacancy",
            name="quality_facts",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
