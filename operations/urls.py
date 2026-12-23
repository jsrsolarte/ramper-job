from django.urls import path

from . import views, quality_views

app_name = "operations"
urlpatterns = [
    path("salud-calidad/", quality_views.health, name="quality"),
    path("", views.admin_center, name="admin_center"),
    path("vacantes/manuales/", views.manual_vacancies, name="manual_vacancies"),
    path("usuarios/", views.users, name="users"),
    path("usuarios/<int:user_id>/estadisticas/", views.applicant_statistics, name="applicant_statistics"),
    path("usuarios/crear/", views.create_user, name="create_user"),
    path("usuarios/invitar/", views.create_invitation, name="create_invitation"),
    path("usuarios/invitaciones/<int:invitation_id>/revocar/", views.revoke_invitation, name="revoke_invitation"),
    path("usuarios/<int:user_id>/estado/", views.toggle_user, name="toggle_user"),
    path("usuarios/<int:user_id>/restablecer/", views.request_password_reset, name="request_password_reset"),
    path("observabilidad/", views.dashboard, name="dashboard"),
    path("estadisticas/", views.platform_statistics, name="platform_statistics"),
    path("reportes-calificacion/", views.vacancy_analysis_reports, name="vacancy_analysis_reports"),
    path("parametros/", views.parameters, name="parameters"),
    path("comandos/ejecutar/", views.run_command, name="run_command"),
]
