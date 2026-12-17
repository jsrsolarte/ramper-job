from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from dashboard.models import VacancyFollowUp
from dashboard.services import dashboard_tabs, discard_follow_up
from jobs.models import Vacancy
from matching.models import MatchingConfig, VacancyAnalysis
from matching.schemas import save_validated_analysis
from matching.tests.test_calibration import perfect
from profiles.models import Profile, ProfileRevision


class ScoreFollowUpTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user("synthetic-follow-up")
        self.p = Profile.objects.create(owner=user, min_score=4, revision_number=1)
        self.r = ProfileRevision.objects.create(profile=self.p, version=1)
        self.v = Vacancy.objects.create(source="test", title="Analista", original_url="https://example.invalid/a")
        self.cfg = MatchingConfig.objects.create(version=1, rubric_version=4, prompt_version=20,
                                                 analysis_prompt="Sintético", organization_prompt="Sintético")

    def rate(self, high):
        a = VacancyAnalysis.objects.create(profile=self.p, profile_revision=self.r, vacancy=self.v,
                                            matching_config=self.cfg)
        payload = perfect()
        if not high:
            payload["score_breakdown"]["functions"].update(score=0, status="contradicho")
        save_validated_analysis(a, payload)
        a.refresh_from_db()
        return a

    def test_only_automatic_decisions_follow_the_latest_score(self):
        old = self.rate(False)
        self.assertTrue(VacancyFollowUp.objects.get().score_managed)
        self.assertEqual(dashboard_tabs(self.p).counts["discarded"], 1)
        self.rate(True)
        self.assertEqual(dashboard_tabs(self.p).counts["pending"], 1)
        self.rate(False)
        self.assertEqual(dashboard_tabs(self.p).counts["discarded"], 1)
        self.rate(True)
        discard_follow_up(self.p, self.v)
        self.rate(True)
        self.assertEqual(dashboard_tabs(self.p).counts["discarded"], 1)
        old.refresh_from_db()
        self.assertEqual(old.score_stars, 2)
        self.assertEqual(VacancyAnalysis.objects.count(), 5)

    def test_recalculation_respects_manual_restores_archives_and_applications(self):
        f = VacancyFollowUp.objects.create(profile=self.p, vacancy=self.v)
        for status in VacancyFollowUp.Status.values:
            f.status = status
            f.save()
            self.rate(status == "discarded")
            f.refresh_from_db()
            self.assertEqual(f.status, status)
        f.status = "discarded"
        f.archived_at = timezone.now()
        f.score_managed = True
        f.save()
        self.rate(True)
        f.refresh_from_db()
        self.assertEqual(f.status, "discarded")

    def test_recalculation_uses_current_minimum(self):
        self.rate(False)
        self.p.min_score = 2
        self.p.save(update_fields=["min_score"])
        self.rate(False)
        self.assertEqual(dashboard_tabs(self.p).counts["pending"], 1)
