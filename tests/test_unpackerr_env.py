#!/usr/bin/env python3
"""Render Unpackerr and verify opt-in Kubernetes environment variables."""
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELM = os.environ.get("HELM", "helm")


def render(*args):
    return subprocess.check_output([
        HELM, "template", "test", str(ROOT), "-f", str(ROOT / "values.example.yaml"),
        "--show-only", "templates/unpackerr/deployment.yaml",
        "--set", "services.unpackerr.enabled=true",
        "--set", "services.unpackerr.sonarr.apiKeySecretName=test-secret",
        "--set", "services.unpackerr.downloads.hostPath=/tmp/downloads", *args,
    ], text=True)


class UnpackerrEnvironmentTest(unittest.TestCase):
    def test_extra_env_preserves_empty_value_and_secret_reference(self):
        output = render("--set-json", 'services.unpackerr.extraEnv=[{"name":"UN_WEBSERVER_LISTEN_ADDR","value":""},{"name":"EXTRA_SECRET","valueFrom":{"secretKeyRef":{"name":"example","key":"token"}}}]')
        self.assertIn('name: UN_WEBSERVER_LISTEN_ADDR\n              value: ""', output)
        self.assertIn('name: EXTRA_SECRET\n              valueFrom:', output)
        self.assertIn('name: example', output)
        self.assertIn('key: token', output)

    def test_default_does_not_add_extra_env(self):
        output = render()
        self.assertNotIn("UN_WEBSERVER_LISTEN_ADDR", output)
        self.assertNotIn("EXTRA_SECRET", output)
        self.assertIn("UN_SONARR_0_API_KEY", output)


if __name__ == "__main__":
    unittest.main()
