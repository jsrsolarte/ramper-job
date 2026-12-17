from django.db import migrations, models


def identify_threshold_discards(apps, schema_editor):
    # First threshold evaluation used exactly the same instant for both writes.
    db = schema_editor.connection.alias
    discovery = apps.get_model("matching", "ProfileVacancyDiscovery").objects.using(db).filter(
        profile_id=models.OuterRef("profile_id"), vacancy_id=models.OuterRef("vacancy_id"),
        auto_discard_evaluated_at=models.OuterRef("state_changed_at"), auto_discard_threshold__gt=0,
    )
    apps.get_model("dashboard", "VacancyFollowUp").objects.using(db).filter(
        models.Exists(discovery), status="discarded", previous_status="pending", archived_at__isnull=True,
    ).update(score_managed=True)


class Migration(migrations.Migration):
    dependencies = [("dashboard", "0009_star_units"), ("matching", "0021_star_units")]
    operations = [
        migrations.AddField(model_name="vacancyfollowup", name="score_managed",
                            field=models.BooleanField(default=False, db_default=False)),
        migrations.RunPython(identify_threshold_discards, migrations.RunPython.noop),
    ]
