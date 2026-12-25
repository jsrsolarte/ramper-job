from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from jobs.models import Vacancy
from matching.models import MatchingConfig, VacancyAnalysis
from profiles.models import Profile, ProfileRevision


class GeneratedStarScoreTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user('synthetic-star-score')
        profile = Profile.objects.create(owner=user, revision_number=1)
        revision = ProfileRevision.objects.create(profile=profile, version=1)
        vacancy = Vacancy.objects.create(source='test', title='Vacante sintética', original_url='https://example.test/star-score')
        config = MatchingConfig.objects.create(version=1, analysis_prompt='Prueba', organization_prompt='Prueba')
        self.analysis = VacancyAnalysis.objects.create(profile=profile, profile_revision=revision,
            vacancy=vacancy, matching_config=config, score=Decimal('3.25'))

    def test_every_half_star_minimum_round_trips(self):
        profile = self.analysis.profile
        for step in range(11):
            minimum = Decimal(step) / 2
            Profile.objects.filter(pk=profile.pk).update(min_score=minimum)
            profile.refresh_from_db()
            self.assertEqual(profile.min_score, minimum)

    def test_precision_and_visible_score(self):
        for raw, visible in [('3.25', '3.5'), ('2.95', '3.0'), ('2.74', '2.5')]:
            VacancyAnalysis.objects.filter(pk=self.analysis.pk).update(score=Decimal(raw))
            self.analysis.refresh_from_db()
            self.assertEqual(self.analysis.score, Decimal(raw))
            self.assertEqual(self.analysis.score_stars, Decimal(visible))

    def test_new_result_retains_unrounded_stars(self):
        from matching.schemas import save_validated_analysis

        config = self.analysis.matching_config
        config.rubric_version = 4
        config.parameters = {'rubric': {'critical_requirement_deduction': '1.0'}}
        config.save(update_fields=['rubric_version', 'parameters'])
        from matching.tests.test_calibration import perfect
        payload = perfect()
        payload["score_breakdown"]["skills"].update(score=0.25, status="parcial")
        from matching.audit import verified
        facts = {"title": "Analista", "description": "Desarrollo de software"}
        save_validated_analysis(self.analysis, payload, vacancy_facts=facts, profile_evidence=[])
        self.analysis.refresh_from_db()
        self.assertTrue(verified(self.analysis.scoring_snapshot))
        self.assertEqual(self.analysis.scoring_snapshot["vacancy"], facts)
        self.analysis.refresh_from_db()
        self.assertEqual(self.analysis.score, Decimal('4.25'))
        self.assertEqual(self.analysis.score_stars, Decimal('4.5'))
        self.assertEqual(self.analysis.score_breakdown['skills']['score'], 0.25)

    def test_threshold_matches_display_at_rounding_boundary(self):
        from dashboard.models import VacancyFollowUp
        from matching.models import ProfileVacancyDiscovery
        from matching.schemas import save_validated_analysis
        from matching.tests.test_calibration import perfect

        analysis = self.analysis
        analysis.matching_config.rubric_version = 4
        ProfileVacancyDiscovery.objects.create(
            profile=analysis.profile, vacancy=analysis.vacancy, auto_discard_threshold=3,
        )
        data = perfect()
        data["score_breakdown"]["functions"].update(score=0.25, status="parcial")
        data["score_breakdown"]["skills"].update(score=0.45, status="parcial")
        data["score_breakdown"]["experience"].update(score=0.5, status="parcial")
        save_validated_analysis(analysis, data)
        analysis.refresh_from_db()
        self.assertEqual(analysis.score, Decimal("2.95"))
        self.assertEqual(analysis.score_stars, Decimal("3"))
        self.assertFalse(VacancyFollowUp.objects.filter(status="discarded").exists())

    def test_all_legacy_tenths_match_the_conversion_rule(self):
        from matching.score_scale import historical_score_to_stars

        for tenth in range(101):
            score = Decimal(tenth) / Decimal(10)
            VacancyAnalysis.objects.filter(pk=self.analysis.pk).update(score=score / 2)
            self.analysis.refresh_from_db()
            with self.subTest(score=score):
                self.assertEqual(self.analysis.score_stars, historical_score_to_stars(score))

    def test_null_and_out_of_range_values_do_not_become_valid_stars(self):
        for value in (None, Decimal('10.1'), Decimal('-1')):
            with self.subTest(value=value):
                VacancyAnalysis.objects.filter(pk=self.analysis.pk).update(score=value)
                self.analysis.refresh_from_db()
                self.assertEqual(self.analysis.score, value)
                self.assertIsNone(self.analysis.score_stars)


class StarScoreMigrationTests(__import__('django.test', fromlist=['TransactionTestCase']).TransactionTestCase):
    def test_old_records_convert_without_modification_and_rollback_preserves_them(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        executor = MigrationExecutor(connection)
        other_leaves = [node for node in executor.loader.graph.leaf_nodes()
                        if node[0] not in {'matching', 'jobs', 'dashboard', 'operations'}]
        # operations.0020 references matching.0022 and cannot be a target during rollback.
        other_leaves.append(('operations', '0019_details_reused_count'))
        # jobs.0009 depends on matching.0015, so hold both apps at a compatible
        # pre-score state while testing this single-column migration.
        previous = other_leaves + [
            ('jobs', '0008_alter_manualvacancysubmission_source_and_more'),
            ('matching', '0013_analysis_source_query'),
            ('dashboard', '0004_vacancyfollowup_archived_at'),
        ]
        current = other_leaves + [
            ('jobs', '0008_alter_manualvacancysubmission_source_and_more'),
            ('matching', '0014_vacancyanalysis_score_stars'),
            ('dashboard', '0004_vacancyfollowup_archived_at'),
        ]
        try:
            # Create the historical record on the current schema before
            # rolling back. jobs.0009 depends on matching.0015, so migrating
            # matching to 0013 also rolls the jobs table back to 0008; using
            # current ORM models after that rollback writes columns that no
            # longer exist.
            user = get_user_model().objects.create(username='migration-synthetic')
            profile = Profile.objects.create(owner=user, revision_number=1)
            revision = ProfileRevision.objects.create(profile=profile, version=1)
            vacancy = Vacancy.objects.create(source='test', title='Prueba', original_url='https://example.test/migration')
            config = MatchingConfig.objects.create(version=1, analysis_prompt='Prueba', organization_prompt='Prueba')
            original = VacancyAnalysis.objects.create(profile=profile, profile_revision=revision,
                vacancy=vacancy, matching_config=config, score=Decimal('3.25'),
                score_breakdown={'evidence': 'sintética'})

            executor.migrate(previous)
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            new_apps = executor.loader.project_state(current).apps
            result = new_apps.get_model('matching', 'VacancyAnalysis').objects.get(pk=original.pk)
            self.assertEqual(result.score, Decimal('6.5'))
            self.assertEqual(result.score_stars, Decimal('3.5'))
            self.assertEqual(result.score_breakdown, {'evidence': 'sintética'})
            executor = MigrationExecutor(connection)
            executor.migrate(previous)
            restored = executor.loader.project_state(previous).apps.get_model('matching', 'VacancyAnalysis').objects.get(pk=original.pk)
            self.assertEqual(restored.score, Decimal('6.5'))
            self.assertEqual(restored.score_breakdown, {'evidence': 'sintética'})
        finally:
            restore = MigrationExecutor(connection)
            restore.migrate(restore.loader.graph.leaf_nodes())

    def test_stars_and_captured_minimum_round_trip_without_reprocessing(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        from matching.models import ProfileVacancyDiscovery
        from dashboard.models import VacancyAnalysisReport

        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        previous = [node for node in latest if node[0] not in {"profiles", "matching", "dashboard", "operations"}] + [
            ("operations", "0019_details_reused_count"),
            ("profiles", "0009_recommendation_tracking"),
            ("matching", "0020_http_token_budget"),
            ("dashboard", "0008_vacancyanalysisreportstatusevent"),
        ]
        user = get_user_model().objects.create(username="stars-round-trip")
        profile = Profile.objects.create(owner=user, min_score=Decimal("3.5"))
        revision = ProfileRevision.objects.create(profile=profile, version=1)
        vacancy = Vacancy.objects.create(title="Synthetic", source="test", original_url="https://example.test/round-trip")
        config = MatchingConfig.objects.create(version=1, analysis_prompt="a", organization_prompt="b")
        analysis = VacancyAnalysis.objects.create(profile=profile, profile_revision=revision,
            vacancy=vacancy, matching_config=config, score=Decimal("2.95"))
        discovery = ProfileVacancyDiscovery.objects.create(profile=profile, vacancy=vacancy, auto_discard_threshold=3)
        report = VacancyAnalysisReport.objects.create(profile=profile, analysis=analysis, reason="test",
            score_snapshot=Decimal("2.95"), stars_snapshot=3)
        try:
            executor.migrate(previous)
            apps = executor.loader.project_state(previous).apps
            self.assertEqual(apps.get_model("profiles", "Profile").objects.get(pk=profile.pk).min_score, 7)
            self.assertEqual(apps.get_model("matching", "VacancyAnalysis").objects.get(pk=analysis.pk).score, Decimal("5.9"))
            self.assertEqual(apps.get_model("dashboard", "VacancyAnalysisReport").objects.get(pk=report.pk).score_snapshot, Decimal("5.9"))
        finally:
            MigrationExecutor(connection).migrate(latest)
        for obj in (analysis, profile, discovery, report):
            obj.refresh_from_db()
        self.assertEqual((analysis.score, analysis.score_stars), (Decimal("2.95"), 3))
        self.assertEqual((report.score_snapshot, report.stars_snapshot), (Decimal("2.95"), 3))
        self.assertEqual((profile.min_score, discovery.auto_discard_threshold), (Decimal("3.5"), 3))
        self.assertIsNone(discovery.auto_discard_evaluated_at)
