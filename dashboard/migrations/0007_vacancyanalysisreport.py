import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("dashboard", "0006_pushsubscription_pushdailyattempt"),
        ("matching", "0019_vacancyanalysis_quality_context"),
        ("profiles", "0009_recommendation_tracking"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="VacancyAnalysisReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reason", models.CharField(choices=[("score_too_high", "Puntaje demasiado alto"), ("score_too_low", "Puntaje demasiado bajo"), ("vacancy_data", "Datos de la oferta incorrectos"), ("explanation", "Explicación o evidencia incorrecta"), ("other", "Otro motivo")], max_length=24)),
                ("explanation", models.CharField(blank=True, max_length=1200)),
                ("status", models.CharField(choices=[("pending", "Pendiente"), ("in_review", "En revisión"), ("addressed", "Atendido"), ("closed", "Cerrado sin cambios")], default="pending", max_length=16)),
                ("score_snapshot", models.DecimalField(blank=True, decimal_places=1, max_digits=4, null=True)),
                ("stars_snapshot", models.DecimalField(blank=True, decimal_places=1, max_digits=2, null=True)),
                ("provisional_snapshot", models.BooleanField(default=False)),
                ("rubric_version_snapshot", models.PositiveSmallIntegerField(default=0)),
                ("analysis_completed_at", models.DateTimeField(blank=True, null=True)),
                ("internal_note", models.CharField(blank=True, max_length=1200)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("state_changed_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("analysis", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reports", to="matching.vacancyanalysis")),
                ("profile", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="analysis_reports", to="profiles.profile")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_vacancy_analysis_reports", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "reporte de calificación", "verbose_name_plural": "reportes de calificación", "ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddConstraint(
            model_name="vacancyanalysisreport",
            constraint=models.UniqueConstraint(condition=models.Q(status__in=["pending", "in_review"]), fields=("profile", "analysis"), name="unique_active_analysis_report"),
        ),
        migrations.AddIndex(model_name="vacancyanalysisreport", index=models.Index(fields=["status", "created_at"], name="analysis_report_status_created_idx")),
        migrations.AddIndex(model_name="vacancyanalysisreport", index=models.Index(fields=["reason", "created_at"], name="analysis_report_reason_created_idx")),
    ]
