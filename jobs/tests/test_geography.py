from datetime import timedelta
from io import StringIO
import json
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase, SimpleTestCase
from django.utils import timezone
from requests import Timeout, ConnectionError

from dashboard.models import VacancyFollowUp
from jobs.computrabajo_location import resolve, url_place
from jobs.connectors.base import SourceUnavailable, mark_details_confirmed
from jobs.connectors.computrabajo import ComputrabajoConnector
from jobs.connectors.elempleo import ElempleoConnector
from jobs.models import Vacancy
from jobs.services import confirmed_listing_details, save_listing
from jobs.tests.test_computrabajo import SEARCH_HTML, DETAIL_HTML
from matching.models import VacancyAnalysis, MatchingConfig, ProfileVacancyDiscovery, AIHTTPCall
from profiles.locations import vacancy_location_eligibility
from profiles.models import Profile, ProfileRevision

ROOT = "https://co.computrabajo.com"
FAKE = "Importante empresa del sector"
DESCRIPTION = ("Funciones: Analizar información comercial, coordinar procesos internos y elaborar informes "
               "de seguimiento para los clientes. Requisitos: experiencia mínima de 2 años en operaciones.")


def url(city="medellin", index=1):
    return f"{ROOT}/ofertas-de-trabajo/oferta-de-trabajo-de-analista-en-{city}-{index:032X}"


class GeoTests(SimpleTestCase):
    def test_company_before_city(self):
        for label in ("4,8 EMPRESA EJEMPLO", FAKE, "COMPLEMENTOS HUMANOS"):
            html = SEARCH_HTML.replace('class="dFlex"', 'class="fs16 fc_base mt5"').replace("COMPLEMENTOS HUMANOS", label)
            row = ComputrabajoConnector().parse(html, ROOT)[0]
            self.assertEqual(row.location, "Medellín, Antioquia")
            self.assertTrue(row.raw_data["geography"]["rejected"])

    def test_hidden_company_no_anchor(self):
        html = SEARCH_HTML.replace('<p class="fs16 fc_base mt5">', f'<p class="fs16 fc_base mt5">{FAKE}</p><p class="fs16 fc_base mt5">')
        self.assertEqual(ComputrabajoConnector().parse(html, ROOT)[0].location, "Medellín, Antioquia")

    def test_structured_visible_and_unrelated(self):
        c = ComputrabajoConnector()
        posting = {"@type": "JobPosting", "title": "Analista de Procesos y Transformación",
                   "jobLocation": {"address": {"addressLocality": "Cali"}}}
        def detail(node):
            return c.parse_detail(DETAIL_HTML + '<script type="application/ld+json">' + json.dumps(node) + '</script>')
        self.assertEqual(detail(posting)["structured_city"], "Cali")
        self.assertNotIn("structured_city", detail(dict(posting, title="Otro")))
        self.assertNotIn("structured_city", detail([posting, posting]))
        result = c._merge_details(c.parse(SEARCH_HTML, ROOT)[0], detail(posting), url())
        self.assertIsNone(result.location)
        self.assertEqual(result.raw_data["geography"]["state"], "conflict")

    def test_url_scope_and_ambiguity(self):
        self.assertEqual(url_place(url("la-estrella")), "La Estrella")
        for value in (url().replace(ROOT, "https://other.test"), ROOT + "/trabajo-de-analista-en-medellin",
                      url("nombre-inventado"), url()[:-1], url().replace("https:", "http:")):
            self.assertIsNone(url_place(value))
        for place in ("rionegro", "caldas", "barbosa"):
            self.assertEqual(resolve(url(place), FAKE)[1]["state"], "ambiguous")
        self.assertEqual(resolve(url("rionegro"), FAKE, card="Rionegro, Antioquia")[1]["state"], "resolved")
        self.assertEqual(resolve(url("rionegro"), FAKE, card="Rionegro, Antioquia",
                                 details={"structured_city": "Rionegro, Santander"})[1]["state"], "conflict")
        self.assertEqual(resolve(url(), FAKE, card="Cali")[1]["state"], "conflict")

    def test_pending_preserves_remote(self):
        v = Vacancy(raw_data={"geography": {"state": "missing"}})
        p = ProfileRevision(locations=["Medellín"], remote_ok=True)
        self.assertEqual(vacancy_location_eligibility(v, p), "pending_verification")
        v.raw_data["details"] = {"modality": "Remoto", "remote_coverage": ["Colombia"]}
        self.assertEqual(vacancy_location_eligibility(v, p), "compatible")
        p.remote_ok = False
        self.assertEqual(vacancy_location_eligibility(v, p), "incompatible")


class PortalTests(SimpleTestCase):
    html = '<a href="/co/ofertas-trabajo/analista-123">Analista</a>'

    def response(self, status=200, text=""):
        return Mock(status_code=status, text=text, url="")

    def test_empty_not_suggestions(self):
        c = ElempleoConnector(session=Mock())
        c.session.get.return_value = self.response(text='<h2>No encontramos resultados</h2>' + self.html)
        self.assertEqual(c.fetch_titles(["privado"]), [])
        self.assertFalse(c.partial)
        self.assertEqual(c.diagnostics[0]["category"], "empty")

    def test_distinct_errors(self):
        cases = [(Timeout(), "timeout"), (ConnectionError(), "network"),
                 (self.response(text="<main>Nuevo formato</main>"), "structure"),
                 (self.response(text='<form id="challenge-form"></form>'), "challenge")]
        for code in [401,403,404,410,429,500,502,503]:
            cases.append((self.response(code, self.html), f"http_{code}"))
        for response, category in cases:
            c = ElempleoConnector(session=Mock())
            c.session.get.side_effect = [response]
            with self.assertRaises(SourceUnavailable):
                c.fetch_titles(["privado"], ["Bello"])
            self.assertEqual(c.diagnostics, [dict(phase="titles", location="bello", category=category)])

    @patch("jobs.connectors.elempleo.time.sleep")
    def test_block_preserves_cards_and_stops(self, sleep):
        c = ElempleoConnector(session=Mock())
        c.session.get.side_effect = [self.response(text=self.html), self.response(429)]
        self.assertEqual(len(c.fetch(["a","b","c"])), 1)
        self.assertEqual(c.session.get.call_count, 2)
        self.assertTrue(c.blocked and c.partial)

    @patch("jobs.connectors.elempleo.time.sleep")
    def test_detail_failure_and_block(self, sleep):
        c = ElempleoConnector(session=Mock())
        cards = c.parse(self.html)
        c.session.get.side_effect = [Timeout(), self.response(403)]
        self.assertEqual(c.fetch_details(cards * 3), cards * 3)
        self.assertEqual([e["category"] for e in c.diagnostics], ["timeout","http_403"])
        self.assertTrue(c.blocked)


class RecoveryFixture(TestCase):
    def setUp(self):
        self.profile = Profile.objects.create(owner=get_user_model().objects.create_user("synthetic"),
            revision_number=1, cv_file="synthetic.pdf", search_enabled=True)
        self.rev = ProfileRevision.objects.create(profile=self.profile, version=1, locations=["Medellín"])
        self.config = MatchingConfig.objects.create(version=1, analysis_prompt="synthetic", organization_prompt="synthetic")

        from operations.models import (OperationalRun, RefreshBatch, RefreshBatchProfile,
                                       RefreshWorkItem, RefreshWorkProfile)
        batch = RefreshBatch.objects.create()
        run = OperationalRun.objects.create(kind="ingestion", operation="source_query", new_count=1)
        bp = RefreshBatchProfile.objects.create(batch=batch, profile=self.profile, profile_run=run)
        self.item = RefreshWorkItem.objects.create(batch=batch, source_run=run, source="computrabajo_co",
            search_request={"keywords": ["Analista"]}, finished_at=timezone.now()+timedelta(minutes=1))
        RefreshWorkProfile.objects.create(work_item=self.item, batch_profile=bp, revision_id=self.rev.pk)

    def make(self, index, city="medellin", **changes):
        values = dict(source="computrabajo_co", title="Analista", company=None, location=FAKE,
                      description=DESCRIPTION, original_url=url(city, index), external_id=str(index),
                      raw_data={"details_fetch":{"status":"confirmed"}}, is_active=True,
                      availability_status="active", details_status="confirmed", details_confirmed_at=timezone.now())
        return Vacancy.objects.create(**{**values, **changes})

    def run_plan(self, **options):
        out = StringIO()
        call_command("recover_geography", stdout=out, **options)
        return json.loads(out.getvalue())


class RecoveryTests(RecoveryFixture):
    def test_cache_and_save(self):
        c = ComputrabajoConnector()
        card = c.parse(SEARCH_HTML, ROOT)[0]
        from dataclasses import replace
        save_listing(mark_details_confirmed(replace(card, location=FAKE, raw_data={})))
        cached = confirmed_listing_details(card)
        self.assertEqual(cached.location, "Medellín, Antioquia")
        row, created = save_listing(cached)
        self.assertFalse(created)
        self.assertEqual(row.location, "Medellín, Antioquia")
        conflict = confirmed_listing_details(replace(card, location="Cali", raw_data={}))
        self.assertIsNone(conflict.location)
        self.assertEqual(conflict.raw_data["geography"]["state"], "conflict")

    def test_guards_and_idempotency(self):
        v = self.make(1)
        with self.assertRaises(CommandError):
            self.run_plan(apply=True)
        with patch("matching.recovery._dispatch_analysis") as send, self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.run_plan(apply=True, revision=self.rev.pk, vacancy=[v.pk])["queue_jobs"], 1)
            self.assertEqual(self.run_plan(apply=True, revision=self.rev.pk, vacancy=[v.pk])["queue_jobs"], 0)
        send.assert_called_once()
        self.assertEqual(VacancyAnalysis.objects.count(), 1)
        v.refresh_from_db()
        self.assertEqual(v.location, "Medellín")

    def test_load(self):
        for i in range(120):
            self.make(i)
        for i in range(120,160):
            self.make(i, "cali")
        for i in range(160,180):
            self.make(i, "rionegro")
        for i in range(180,200):
            self.make(i, description="")
        self.make(201, is_active=False)
        self.make(202, published_at=timezone.now()-timedelta(days=90))
        self.make(203, availability_status="closed")
        self.make(204, details_status="unknown")
        self.make(205, location="Medellín")
        self.make(206, external_id="duplicate")
        self.make(207, external_id="duplicate")
        VacancyFollowUp.objects.create(profile=self.profile, vacancy=self.make(208), status="applied")
        ProfileVacancyDiscovery.objects.create(profile=self.profile, vacancy=self.make(209))
        VacancyAnalysis.objects.create(profile=self.profile, vacancy=self.make(210), matching_config=self.config,
                                       profile_revision=self.rev, status="completed", score=4)
        with patch("jobs.management.commands.recover_geography.enqueue_analysis") as enqueue:
            data = self.run_plan()
            self.assertEqual(data, self.run_plan())
            enqueue.assert_not_called()
        self.assertEqual(data["queue_jobs"], 140)
        self.assertEqual(data["estimated_scoring_requests"], 120)
        self.assertEqual(data["counts"]["protected_rows"], 3)
        self.assertEqual(data["counts"]["outside"], 40)
        self.assertEqual(data["counts"]["pending_verification"], 20)
        self.assertEqual(data["counts"]["duplicate_rows"], 2)
        self.assertEqual(VacancyAnalysis.objects.get().score, 4)
        self.assertEqual(VacancyFollowUp.objects.get().status, "applied")
        self.assertFalse(AIHTTPCall.objects.exists())
        self.assertEqual(Vacancy.objects.filter(location=FAKE).count(), 209)
