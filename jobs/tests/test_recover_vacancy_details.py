import json
from dataclasses import replace
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from dashboard.models import VacancyFollowUp
from dashboard.services import dashboard_tabs
from jobs.connectors.base import JobListing, mark_details_confirmed, SourceUnavailable
from jobs.connectors.computrabajo import ComputrabajoConnector
from jobs.management.commands.recover_vacancy_details import candidates, persist
from jobs.resumable import _keep_card_summary
from jobs.services import confirmed_listing_details, save_listing
from matching.models import ProfileVacancyDiscovery, VacancyAnalysis
from matching.services import get_active_matching_config
from matching.tasks import create_analysis
from profiles.models import Profile, ProfileRevision

TEXT = "Funciones: analizar inventarios y controlar las entregas nacionales. Se requiere experiencia en SAP y Excel."
CMD = "jobs.management.commands.recover_vacancy_details."


class RecoveryTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user("synthetic-recovery")
        self.p = Profile.objects.create(owner=user, cv_file="synthetic.pdf", revision_number=1)
        self.r = ProfileRevision.objects.create(profile=self.p, version=1, cv_file_path="synthetic.pdf")
        self.card = JobListing("computrabajo_co", "1", "Analista", None, None, None,
                               "https://co.computrabajo.com/ofertas-de-trabajo/analista-1")
        self.v, _ = save_listing(mark_details_confirmed(self.card))
        self.d = ProfileVacancyDiscovery.objects.create(profile=self.p, vacancy=self.v)
        self.a = VacancyAnalysis.objects.create(profile=self.p, profile_revision=self.r, vacancy=self.v,
            matching_config=get_active_matching_config(), status="completed", score=3,
            is_provisional=True, completed_at=timezone.now())
        self.result = replace(self.card, description=TEXT)

    def test_unique_structured_description(self):
        item = dict(title="Analista", description="<p>"+TEXT+"</p>", **{"@type": "JobPosting"})
        for data, ok in [(item, True), ({"@graph": [item]}, True), ([item, item], False),
                         (dict(item, title="Otro"), False), (dict(item, **{"@type": "Review"}), False)]:
            html = '<main><h1>Analista</h1><script type="application/ld+json">'+json.dumps(data)+'</script></main>'
            details = ComputrabajoConnector().parse_detail(html)
            self.assertEqual(details.get("description"), TEXT if ok else None)

    def test_card_survives_cached_detail_and_reopens_only_provisional(self):
        self.assertEqual(_keep_card_summary(self.result, self.card).raw_data["listing_description"], TEXT)
        v, _ = save_listing(confirmed_listing_details(self.result))
        self.assertTrue(v._materially_changed)
        self.assertEqual(v.quality_facts["quality"]["essential_content_source"], "listing_description")
        new = create_analysis(self.p, v, force=True)
        self.assertEqual(new.status, "pending")
        self.assertEqual(create_analysis(self.p, v, force=True), new)
        self.assertTrue(VacancyAnalysis.objects.get(pk=self.a.pk).is_provisional)

    @patch(CMD+"time.sleep")
    @patch(CMD+"fetch")
    def test_dry_run_recovery_and_idempotence(self, fetch, sleep):
        fetch.return_value = self.result
        call_command("recover_vacancy_details", stdout=StringIO())
        fetch.assert_not_called()
        for _ in range(2):
            call_command("recover_vacancy_details", apply=True, stdout=StringIO())
        fetch.assert_called_once()
        self.assertEqual(self.v.analyses.filter(status="pending").count(), 1)
        self.a.refresh_from_db()
        self.assertTrue(self.a.is_provisional)
        self.assertEqual(self.a.score, 3)

    @patch(CMD+"time.sleep")
    @patch(CMD+"fetch", side_effect=SourceUnavailable("blocked"))
    def test_unavailable_and_wrong_url(self, fetch, sleep):
        call_command("recover_vacancy_details", apply=True, stdout=StringIO())
        self.assertEqual(persist(self.v, replace(self.result, original_url=self.card.original_url+"2")), "identity_or_stale")
        self.assertEqual(persist(self.v, self.card), "insufficient")
        self.assertEqual(self.v.analyses.count(), 1)
        self.v.refresh_from_db()
        self.assertFalse(self.v.description)

    def test_expiry_and_manual_follow_up(self):
        self.d.first_found_at = timezone.now() - timedelta(days=365)
        self.d.save()
        self.assertFalse(candidates().exists())
        self.a.is_provisional = False
        self.a.score_breakdown = {"skills": {"score": 1}}
        self.a.save()
        self.assertEqual(dashboard_tabs(self.p).scored, [])
        follow = VacancyFollowUp.objects.create(profile=self.p, vacancy=self.v, score_managed=True, status="discarded")
        self.assertEqual(dashboard_tabs(self.p).counts["discarded"], 0)
        for state in ("discarded", "applied", "interview", "in_progress", "finalized", "pending"):
            follow.status, follow.score_managed = state, False
            follow.save()
            self.assertEqual(dashboard_tabs(self.p).counts[state], 1)
        follow.archived_at = timezone.now()
        follow.save()
        self.assertEqual(dashboard_tabs(self.p).scored, [])

    def test_expired_or_closed_pending(self):
        self.a.status = "pending"
        self.a.save()
        self.assertEqual(len(dashboard_tabs(self.p).pending), 1)
        self.v.is_active = False
        self.v.save()
        self.assertEqual(dashboard_tabs(self.p).pending, [])
        self.v.is_active = True
        self.v.save()
        self.d.first_found_at = timezone.now() - timedelta(days=365)
        self.d.save()
        self.assertEqual(dashboard_tabs(self.p).pending, [])

    def test_daily_cleanup_cannot_reintroduce_expired_items(self):
        from dashboard.tasks import discard_stale_recommendations

        self.d.first_found_at = timezone.now() - timedelta(days=10)
        self.d.save()
        self.a.is_provisional = False
        self.a.score_breakdown = {"skills": {"score": 1}}
        self.a.save()
        discard_stale_recommendations.run()
        follow = VacancyFollowUp.objects.get(profile=self.p, vacancy=self.v)
        self.assertTrue(follow.score_managed)
        self.assertEqual(dashboard_tabs(self.p).scored, [])
