import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import provision_prod_secrets as installer
else:
    import provision_prod_secrets as installer


class RegistryReferenceTests(unittest.TestCase):
    def test_overlay_matches_installer(self):
        prod = Path(__file__).resolve().parents[1] / "deploy/overlays/prod/kustomization.yaml"
        text = prod.read_text()
        self.assertEqual(installer.REGISTRY_SECRET, "finzen-ghcr")
        self.assertEqual(text.count("value: " + installer.REGISTRY_SECRET), 3)
        self.assertNotIn("ghcr-pull-prod", text)

    @patch.object(installer, "kubectl")
    def test_read_type_only(self, kubectl):
        kubectl.return_value.returncode = 0
        kubectl.return_value.stdout = "kubernetes.io/dockerconfigjson"
        self.assertEqual(installer.get_secret_type(installer.REGISTRY_SECRET), "kubernetes.io/dockerconfigjson")
        kubectl.assert_called_once_with(["-n", "prod", "get", "secret", "finzen-ghcr", "-o", "jsonpath={.type}"])
