from django.test import SimpleTestCase
from types import SimpleNamespace

from profiles.locations import (
    BOGOTA_AREA, MEDELLIN_AREA, expand_locations,
    vacancy_location_eligibility, vacancy_location_is_eligible,
)


class LocationExpansionTests(SimpleTestCase):
    def test_medellin_aliases_expand_to_the_valle_de_aburra(self):
        self.assertEqual(expand_locations(["Valle de Aburrá"]), list(MEDELLIN_AREA))
        self.assertEqual(expand_locations(["MEDELLIN, Antioquia"]), list(MEDELLIN_AREA))

    def test_bogota_aliases_expand_to_nearby_municipalities(self):
        self.assertEqual(expand_locations(["Bogotá D.C."]), list(BOGOTA_AREA))
        self.assertIn("Soacha", expand_locations(["Bogota y alrededores"]))

    def test_unknown_locations_remain_literal_and_duplicates_are_removed(self):
        self.assertEqual(expand_locations(["Cali", "CALI", "  Cali "]), ["Cali"])

    def test_vacancy_location_is_checked_against_expanded_profile_area(self):
        profile = SimpleNamespace(locations=["Medellín"], remote_ok=False)
        vacancy = SimpleNamespace(location="Bogotá · Av. 68", raw_data={"details": {"city": "Bogotá"}})

        self.assertFalse(vacancy_location_is_eligible(vacancy, profile))
        vacancy.location = "Envigado"
        vacancy.raw_data = {"details": {"city": "Envigado"}}
        self.assertTrue(vacancy_location_is_eligible(vacancy, profile))

    def test_any_published_detail_location_can_match_profile_preferences(self):
        profile = SimpleNamespace(locations=["Bogotá"], remote_ok=False)
        vacancy = SimpleNamespace(
            location=None,
            raw_data={"details": {"locations": ["Medellín · Antioquia", "Chía · Cundinamarca"]}},
        )

        self.assertTrue(vacancy_location_is_eligible(vacancy, profile))
        profile.locations = ["Medellín"]
        self.assertTrue(vacancy_location_is_eligible(vacancy, profile))
        profile.locations = ["Cali"]
        self.assertFalse(vacancy_location_is_eligible(vacancy, profile))

    def test_remote_requires_opt_in_and_unknown_location_is_not_assumed_compatible(self):
        profile = SimpleNamespace(locations=["Medellín"], remote_ok=False)
        vacancy = SimpleNamespace(location=None, raw_data={"details": {"modality": "remoto"}})

        self.assertFalse(vacancy_location_is_eligible(vacancy, profile))
        profile.remote_ok = True
        self.assertTrue(vacancy_location_is_eligible(vacancy, profile))
        vacancy.raw_data = {"details": {}}
        self.assertFalse(vacancy_location_is_eligible(vacancy, profile))

    def test_remote_listing_city_is_not_treated_as_work_location(self):
        profile = SimpleNamespace(locations=["Medellín"], remote_ok=True)
        vacancy = SimpleNamespace(
            location="Bogotá",
            raw_data={"details": {"modality": "remoto", "city": "Bogotá"}},
        )
        self.assertEqual(vacancy_location_eligibility(vacancy, profile), "unconfirmed")
        self.assertTrue(vacancy_location_is_eligible(vacancy, profile))

    def test_explicit_remote_coverage_matches_or_excludes_profile_location(self):
        profile = SimpleNamespace(locations=["Medellín"], remote_ok=True)
        vacancy = SimpleNamespace(
            location="Bogotá",
            raw_data={"details": {"modality": "teletrabajo", "remote_coverage": "Colombia"}},
        )
        self.assertEqual(vacancy_location_eligibility(vacancy, profile), "compatible")
        vacancy.raw_data["details"]["remote_coverage"] = ["Antioquia"]
        self.assertEqual(vacancy_location_eligibility(vacancy, profile), "compatible")
        vacancy.raw_data["details"]["remote_coverage"] = ["Solo Bogotá"]
        self.assertEqual(vacancy_location_eligibility(vacancy, profile), "incompatible")

    def test_conflicting_modality_is_not_treated_as_confirmed(self):
        profile = SimpleNamespace(locations=["Medellín"], remote_ok=True)
        vacancy = SimpleNamespace(location="Bogotá", raw_data={
            "listing_facts": {"modality": "remoto", "modality_conflict": True},
            "details": {"modality": "presencial", "city": "Bogotá"},
        })
        self.assertEqual(vacancy_location_eligibility(vacancy, profile), "unconfirmed")
