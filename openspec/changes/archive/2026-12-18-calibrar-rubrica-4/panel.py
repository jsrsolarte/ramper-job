"""Solo staging. Datos sintéticos revertidos, sin Celery ni proveedores."""
import os
if os.environ.get("RAMPER_SYNTHETIC_STAGING") != "1":
    raise RuntimeError("Ejecutar únicamente con RAMPER_SYNTHETIC_STAGING=1 en staging sintético.")
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.db import transaction, connection
from django.db.migrations.recorder import MigrationRecorder
from django.test import RequestFactory
from django.utils import timezone
from bs4 import BeautifulSoup
from matching.models import MatchingConfig, VacancyAnalysis, RUBRIC_CRITERIA, HISTORICAL_RUBRIC_CRITERIA_V3
from matching.schemas import save_validated_analysis
from profiles.models import Profile, ProfileRevision
from dashboard.models import VacancyFollowUp as F
from dashboard.services import dashboard_tabs
from dashboard import views
from jobs.models import Vacancy

assert ("dashboard", "0010_score_managed") in MigrationRecorder(connection).applied_migrations()
cfg = MatchingConfig.objects.get(is_active=True)
assert cfg.rubric_version == 4 and cfg.prompt_version == 20
old = MatchingConfig.objects.filter(rubric_version=3).order_by("-pk").first()
assert old and not old.is_active
assert cfg.parameters["rubric"]["criteria"].keys() == RUBRIC_CRITERIA.keys()
rf = RequestFactory()
token = "synthetic-" + uuid4().hex
with transaction.atomic():
    u = get_user_model().objects.create_user(token)
    p = Profile.objects.create(owner=u, cv_file="synthetic/mock.pdf", revision_number=1, min_score=4, search_enabled=False)
    r = ProfileRevision.objects.create(profile=p, version=1)
    def vacancy(name):
        return Vacancy.objects.create(source="computrabajo_co", title=name, original_url="https://example.invalid/"+uuid4().hex)
    first = vacancy("Histórica")
    v = vacancy("Actual")
    history = VacancyAnalysis.objects.create(profile=p, profile_revision=r, matching_config=old, vacancy=first,
        score=5, completed_at=timezone.now(), status="completed",
        score_breakdown={k:dict(score=c["max_score"],status="cumple",evidence="Histórica") for k,c in HISTORICAL_RUBRIC_CRITERIA_V3.items()})
    def rate(high):
        a = VacancyAnalysis.objects.create(profile=p, profile_revision=r, matching_config=cfg, vacancy=v)
        b = {k:dict(score=c["max_score"],status="cumple",evidence="Prueba") for k,c in RUBRIC_CRITERIA.items()}
        if not high:
            b["functions"].update(status="contradicho",score=0)
        data = dict(rubric_version=4,score_breakdown=b,critical_requirements=[],reasons=[],gaps=[],level_gap={"target":"","duty":""})
        save_validated_analysis(a,data,profile_evidence=[dict(id="f1",source_excerpt="Analista")],
            vacancy_facts=dict(title=v.title,responsibilities="Analizar procesos y elaborar informes para la dirección.",quality={"detail_status":"confirmed"}))
        a.refresh_from_db()
        assert a.score_stars == (5 if high else 2)
        return a
    def check(expected):
        tabs = dashboard_tabs(p)
        assert not tabs.pending
        assert tabs.counts[expected] == (2 if expected == "pending" else 1)
        assert sum(tabs.counts.values()) == 2
    def action(status):
        req = rf.post("/seguimiento/", {"status":status})
        req.user = u
        req.session = {}
        req._messages = FallbackStorage(req)
        assert views.update_follow_up(req, v.pk).status_code == 302
    rate(False)
    check("discarded")
    rate(True)
    check("pending")
    req = rf.get("/",HTTP_HOST="localhost")
    req.user = u
    req.session = {}
    response = views.home(req)
    html = BeautifulSoup(response.content,"html.parser")
    assert sorted(len(ul.select("li")) for ul in html.select(".rubric-breakdown")) == [5,7]
    assert "Confianza alta" in html.get_text()
    rate(False)
    action("restore")
    rate(False)
    check("pending")
    action("discarded")
    rate(True)
    check("discarded")
    action("restore")
    for status in ["applied","in_progress","interview","finalized"]:
        action(status)
        rate(False)
        check(status)
    history.refresh_from_db()
    assert history.score_stars == 5 and history.matching_config_id == old.pk
    assert VacancyAnalysis.objects.filter(profile=p).count() == 10
    transaction.set_rollback(True)
assert not get_user_model().objects.filter(username=token).exists()
print("OK migration, v3/v4 UI, confidence, auto/manual, workflow, history, rollback")
