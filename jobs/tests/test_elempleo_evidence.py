import json

from django.test import SimpleTestCase

from jobs.connectors.elempleo import ElempleoConnector
from jobs.models import Vacancy
from jobs.quality import build_vacancy_facts


class ElempleoEvidenceTests(SimpleTestCase):
    job = "Analizar inventarios con SAP y preparar informes de rotación para toda la operación logística nacional."

    def parse(self, visible="", postings=None):
        markup = '<h1>Analista</h1><main><div class="description-block">' + visible + '</div></main>'
        markup += '<script type="application/ld+json">' + json.dumps(postings or []) + '</script>'
        details = ElempleoConnector().parse_detail(markup, "https://www.elempleo.com/co/ofertas-trabajo/analista-123")
        return build_vacancy_facts(Vacancy(source="elempleo_co", raw_data={"details": details}))

    def test_empty_or_marketing_block_falls_back_to_single_posting(self):
        for block in ("", "Conoce nuestra compañía", "<h2>Descripción</h2>"):
            data = self.parse(block, {"@graph": [{"@type": "JobPosting", "title": "Analista",
                                                  "description": "<p>"+self.job+"</p>"}]})
            self.assertEqual(data["facts"]["description"], self.job)
            self.assertEqual(data["quality"]["essential_content_source"], "elempleo_co.JobPosting.description")

    def test_reject_ambiguous_foreign_or_malformed_postings(self):
        post = {"@type": "JobPosting", "title": "Analista", "description": self.job}
        for postings in [[post, post], [dict(post, title="Otro")], [dict(post, url="https://example.test/job-456")],
                         [dict(post, description={"text": self.job})]]:
            self.assertFalse(self.parse(postings=postings)["quality"]["essential_content_sufficient"])

    def test_prefer_usable_visible_detail(self):
        data = self.parse(self.job, {"@type": "JobPosting", "description": "Otro contenido"})
        self.assertEqual(data["facts"]["description"], self.job)

    def test_structured_sections_and_visible_boundaries(self):
        data = self.parse(postings={"@type": "JobPosting", "responsibilities": ["<p>"+self.job+"</p>"],
                                    "qualifications": "Profesional en logística"})
        self.assertEqual(data["facts"]["responsibilities"], self.job)
        self.assertEqual(data["quality"]["fields"]["requirements"]["source"], "elempleo_co.JobPosting.qualifications")
        data = self.parse("<h3>Principales funciones</h3><p>"+self.job+"</p><h3>Beneficios</h3><p>Descuentos</p>")
        self.assertEqual(data["facts"]["responsibilities"], self.job)
