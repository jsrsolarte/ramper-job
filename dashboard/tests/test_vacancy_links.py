from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from dashboard.links import vacancy_application_url
from jobs.models import Vacancy
from matching.models import RUBRIC_VERSION, MatchingConfig, VacancyAnalysis, VacancyOrganization
from profiles.models import Profile, ProfileRevision
from profiles.tests.helpers import mark_tour_completed


class VacancyLinkTests(TestCase):
    def test_elempleo_application_url_adds_one_parameter_and_preserves_query_and_fragment(self):
        vacancy = SimpleNamespace(
            source="elempleo_co",
            original_url=(
                "https://www.elempleo.com/co/ofertas-trabajo/coordinadora-77"
                "?language=es&origen=anterior&origen=duplicado&search=a%2Fb#postular"
            ),
        )

        result = vacancy_application_url(vacancy)
        parts = urlsplit(result)

        self.assertEqual(parts.path, "/co/ofertas-trabajo/coordinadora-77")
        self.assertEqual(parts.fragment, "postular")
        self.assertEqual(parse_qs(parts.query), {
            "language": ["es"], "search": ["a/b"], "origen": ["ramper"],
        })

    def test_elempleo_application_url_handles_missing_query(self):
        vacancy = SimpleNamespace(
            source="elempleo_co",
            original_url="https://elempleo.com/co/ofertas-trabajo/analista-15",
        )

        self.assertEqual(
            vacancy_application_url(vacancy),
            "https://elempleo.com/co/ofertas-trabajo/analista-15?origen=ramper",
        )

    def test_application_url_leaves_other_sources_and_unexpected_elempleo_urls_unchanged(self):
        urls = (
            ("computrabajo_co", "https://www.elempleo.com/co/ofertas-trabajo/analista-15"),
            ("elempleo_co", "http://www.elempleo.com/co/ofertas-trabajo/analista-15"),
            ("elempleo_co", "https://example.test/co/ofertas-trabajo/analista-15"),
            ("elempleo_co", "https://www.elempleo.com/co/ofertas-empleo/analista"),
            ("elempleo_co", "https://user@www.elempleo.com/co/ofertas-trabajo/analista-15"),
        )
        for source, url in urls:
            with self.subTest(source=source, url=url):
                self.assertEqual(
                    vacancy_application_url(SimpleNamespace(source=source, original_url=url)),
                    url,
                )

    def test_dashboard_links_to_original_and_only_shows_organized_description(self):
        user = get_user_model().objects.create_user("member", password="pass")
        mark_tour_completed(user)
        profile = Profile.objects.create(owner=user, cv_file="profiles/1/cv/v1.pdf", revision_number=1)
        revision = ProfileRevision.objects.create(profile=profile, version=1)
        config = MatchingConfig.objects.create(
            version=1, rubric_version=RUBRIC_VERSION, analysis_prompt="P", organization_prompt="O"
        )
        vacancy = Vacancy.objects.create(
            source="elempleo_co",
            title="Coordinadora de proyectos",
            description="TEXTO ORIGINAL QUE NO DEBE MOSTRARSE",
            original_url="https://www.elempleo.com/co/ofertas-trabajo/coordinadora-77",
        )
        stored_identity = (
            vacancy.original_url,
            vacancy.normalized_url,
            vacancy.normalized_url_hash,
            vacancy.dedupe_key,
        )
        organization = VacancyOrganization.objects.create(
            vacancy=vacancy, matching_config=config, content_hash="version-1",
            status=VacancyOrganization.Status.COMPLETED,
            content={"summary": "Lidera proyectos y coordina equipos.",
                     "keywords": ["Lidera proyectos", "coordina equipos"]},
        )
        VacancyAnalysis.objects.create(
            profile=profile,
            profile_revision=revision,
            vacancy=vacancy,
            matching_config=config,
            organization=organization,
            organization_status=VacancyAnalysis.OrganizationStatus.COMPLETED,
            status=VacancyAnalysis.Status.COMPLETED,
            organized_description="Lidera proyectos y coordina equipos.",
            organized_content={"keywords": ["Lidera proyectos", "coordina equipos"]},
            score=4.5,
            score_breakdown={"requisitos": {"score": 4}},
            reasons=["Experiencia liderando"],
            gaps=["No menciona PMP"],
        )
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard:home"))

        self.assertContains(
            response,
            "https://www.elempleo.com/co/ofertas-trabajo/coordinadora-77?origen=ramper",
        )
        self.assertContains(response, "Lidera proyectos")
        self.assertContains(response, "coordina equipos")
        self.assertNotContains(response, "Lidera proyectos y coordina equipos.")
        self.assertNotContains(response, "TEXTO ORIGINAL QUE NO DEBE MOSTRARSE")
        self.assertNotContains(response, "Postularme")
        vacancy.refresh_from_db()
        self.assertEqual(
            vacancy.original_url,
            "https://www.elempleo.com/co/ofertas-trabajo/coordinadora-77",
        )
        self.assertEqual(
            (vacancy.original_url, vacancy.normalized_url, vacancy.normalized_url_hash, vacancy.dedupe_key),
            stored_identity,
        )
