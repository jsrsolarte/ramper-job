from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from profiles.models import Profile, ProfileRevision
from profiles.tests.helpers import mark_tour_completed


class ProfileRevisionTests(TestCase):
    def setUp(self):
        self.first_user = get_user_model().objects.create_user("first", password="LongPass-2026!")
        self.second_user = get_user_model().objects.create_user("second", password="LongPass-2026!")
        mark_tour_completed(self.first_user, self.second_user)

    def test_profile_updates_create_immutable_revisions(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            upload = SimpleUploadedFile("resume.pdf", b"first cv", content_type="application/pdf")
            self.client.force_login(self.first_user)
            response = self.client.post(
                reverse("profiles:edit"),
                {"search_phrases": "Analista en Bogotá", "locations": "Bogotá", "cv_file": upload},
            )
            self.assertRedirects(response, reverse("profiles:edit"))
            profile = Profile.objects.get(owner=self.first_user)
            first_revision = profile.revisions.get(version=1)

            self.client.post(reverse("profiles:edit"), {"search_phrases": "Líder de datos", "locations": "Bogotá"})
            profile.refresh_from_db()
            self.assertEqual(profile.revision_number, 2)
            self.assertEqual(first_revision.search_phrases, ["Analista en Bogotá"])
            self.assertEqual(first_revision.locations, ["Bogotá"])
            self.assertEqual(profile.revisions.count(), 2)

    @patch("jobs.tasks.refresh_profile_sources.delay")
    @patch("matching.tasks.schedule_profile_analyses.delay")
    def test_profile_update_queues_search_and_analysis_after_commit(self, schedule_analysis, refresh_search):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.first_user)
            upload = SimpleUploadedFile("resume.pdf", b"first cv", content_type="application/pdf")
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("profiles:edit"),
                    {"search_phrases": "Analista de procesos", "locations": "Cali", "cv_file": upload},
                )

        self.assertEqual(response.status_code, 302)
        profile = Profile.objects.get(owner=self.first_user)
        schedule_analysis.assert_called_once_with(profile.pk)
        refresh_search.assert_called_once_with(profile.pk)

    @patch("jobs.tasks.refresh_profile_sources.delay")
    @patch("matching.tasks.schedule_profile_analyses.delay")
    def test_pausing_search_only_saves_preference_without_revision_or_work(
        self, schedule_analysis, refresh_search,
    ):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            profile = Profile.objects.create(
                owner=self.first_user,
                revision_number=1,
                search_phrases=["Analista de procesos"],
                locations=["Cali"],
            )
            profile.cv_file.save("resume.pdf", SimpleUploadedFile("resume.pdf", b"cv"), save=True)
            ProfileRevision.objects.create(
                profile=profile,
                version=1,
                search_phrases=profile.search_phrases,
                locations=profile.locations,
                cv_file_path=profile.cv_file.name,
            )
            self.client.force_login(self.first_user)

            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("profiles:edit"),
                    {
                        "search_enabled_submitted": "1",
                        "search_phrases": "Analista de procesos",
                        "locations": "Cali",
                    },
                )

        self.assertRedirects(response, reverse("profiles:edit"))
        profile.refresh_from_db()
        self.assertFalse(profile.search_enabled)
        self.assertEqual(profile.revision_number, 1)
        self.assertEqual(profile.revisions.count(), 1)
        schedule_analysis.assert_not_called()
        refresh_search.assert_not_called()

    def test_search_control_is_accessible_and_explains_pause_behavior(self):
        self.client.force_login(self.first_user)
        response = self.client.get(reverse("profiles:edit"))

        self.assertContains(response, 'type="checkbox" name="search_enabled"')
        self.assertContains(response, 'name="search_enabled_submitted" value="1"')
        self.assertContains(response, "Incluir este perfil en búsquedas automáticas")
        self.assertContains(response, "siguiente ciclo normal")

    @patch("jobs.tasks.refresh_profile_sources.delay")
    @patch("matching.tasks.schedule_profile_analyses.delay")
    def test_reenabling_search_only_waits_for_normal_cycle(self, schedule_analysis, refresh_search):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            profile = Profile.objects.create(
                owner=self.first_user, search_enabled=False,
                search_phrases=["Analista de datos"], locations=["Cali"],
            )
            profile.cv_file.save("resume.pdf", SimpleUploadedFile("resume.pdf", b"cv"), save=True)
            self.client.force_login(self.first_user)

            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("profiles:edit"),
                    {
                        "search_enabled_submitted": "1",
                        "search_enabled": "on",
                        "search_phrases": "Analista de datos",
                        "locations": "Cali",
                    },
                )

        self.assertRedirects(response, reverse("profiles:edit"))
        profile.refresh_from_db()
        self.assertTrue(profile.search_enabled)
        self.assertEqual(profile.revision_number, 0)
        schedule_analysis.assert_not_called()
        refresh_search.assert_not_called()

    def test_cv_download_is_private_to_its_owner(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.first_user)
            upload = SimpleUploadedFile("resume.pdf", b"private resume", content_type="application/pdf")
            self.client.post(reverse("profiles:edit"), {"search_phrases": "Analista de datos", "locations": "Bogotá", "cv_file": upload})

            self.client.force_login(self.second_user)
            response = self.client.get(reverse("profiles:cv"))
            self.assertEqual(response.status_code, 404)

    @patch("matching.tasks.schedule_eligible_organizations.delay")
    def test_min_score_star_options_save_values_without_revisions_or_reanalysis(self, schedule_organizations):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.first_user)
            upload = SimpleUploadedFile("resume.pdf", b"private resume", content_type="application/pdf")
            self.client.post(
                reverse("profiles:edit"),
                {"search_phrases": "Analista de datos", "locations": "Bogotá", "min_score": "3.5", "cv_file": upload},
            )
            profile = Profile.objects.get(owner=self.first_user)
            self.assertEqual(profile.min_score, 3.5)
            self.assertEqual(profile.revisions.count(), 1)

            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(reverse("profiles:edit"), {"search_phrases": "Analista de datos", "locations": "Bogotá", "min_score": "0"})

        self.assertEqual(response.status_code, 302)
        profile.refresh_from_db()
        self.assertEqual(profile.min_score, 0)
        self.assertEqual(profile.revisions.count(), 1)
        schedule_organizations.assert_not_called()

    def test_min_score_is_rendered_as_accessible_star_options(self):
        self.client.force_login(self.first_user)
        response = self.client.get(reverse("profiles:edit"))

        self.assertContains(response, '<fieldset class="star-select-fieldset" aria-describedby="min-score-help">')
        self.assertContains(response, 'type="radio" id="min-score-0" name="min_score" value="0"')
        self.assertContains(response, 'type="radio" id="min-score-5" name="min_score" value="5"')
        self.assertContains(response, 'name="min_score" value="3.5"')
        self.assertContains(response, 'aria-label="No descartar vacantes por puntaje"')
        self.assertContains(response, 'aria-label="Descartar automáticamente vacantes nuevas con menos de 5 estrellas"')
        self.assertContains(response, 'score-stars')
        self.assertNotContains(response, 'type="range"')

    def test_minimum_rejects_quarter_stars(self):
        self.client.force_login(self.first_user)
        response = self.client.post(reverse("profiles:edit"), {
            "search_phrases": "Analista de datos", "locations": "Bogotá", "min_score": "3.25",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Elige entre 0 y 5 estrellas en pasos de media estrella.")

    def test_search_requirements_are_validated_on_server_and_errors_are_accessible(self):
        self.client.force_login(self.first_user)
        response = self.client.post(reverse("profiles:edit"), {
            "search_phrases": "Analista\nAuxiliar de datos",
            "locations": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cada frase debe contener al menos dos palabras.")
        self.assertContains(response, "Agrega al menos una ciudad o región")
        self.assertContains(response, 'aria-invalid="true"')
        profile = Profile.objects.get(owner=self.first_user)
        self.assertEqual(profile.revision_number, 0)
        self.assertEqual(profile.search_phrases, [])
        self.assertEqual(profile.locations, [])
        self.assertFalse(profile.revisions.exists())

    def test_phrase_word_count_keeps_hyphenated_terms_and_accepts_unicode_or_numbers(self):
        from profiles.forms import ProfileForm

        form = ProfileForm(data={
            "search_phrases": "analista-data",
            "locations": "Bogotá",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("search_phrases", form.errors)

        form = ProfileForm(data={
            "search_phrases": "analítica 365",
            "locations": "Bogotá",
        })
        self.assertNotIn("search_phrases", form.errors)

    def test_incomplete_existing_profile_is_preserved_until_a_valid_save(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            profile = Profile.objects.create(owner=self.first_user, search_phrases=["Analista"], locations=[])
            profile.cv_file.save("resume.pdf", SimpleUploadedFile("resume.pdf", b"cv"), save=True)
            self.client.force_login(self.first_user)

            response = self.client.post(reverse("profiles:edit"), {
                "search_phrases": "Analista",
                "locations": "",
            })
            profile.refresh_from_db()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(profile.search_phrases, ["Analista"])
            self.assertEqual(profile.locations, [])

            response = self.client.post(reverse("profiles:edit"), {
                "search_phrases": "Analista de datos",
                "locations": "Cali",
            })
            self.assertEqual(response.status_code, 302)
            profile.refresh_from_db()
            self.assertEqual(profile.search_phrases, ["Analista de datos"])
            self.assertEqual(profile.locations, ["Cali"])
