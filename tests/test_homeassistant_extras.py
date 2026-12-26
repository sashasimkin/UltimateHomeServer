#!/usr/bin/env python3
"""Exercise optional Home Assistant pod settings with real Helm renders."""
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELM = os.environ.get("HELM", "helm")


def render(*args, check=True):
    return subprocess.run([HELM, "template", "test", str(ROOT), "-f", str(ROOT / "values.example.yaml"),
                           "--show-only", "templates/homeassistant/deployment.yaml",
                           "--set", "services.homeassistant.enabled=true", *args],
                          capture_output=True, text=True, check=check)


class HomeAssistantExtrasTest(unittest.TestCase):
    def test_annotations_preserve_dns_checksum_and_reject_collision(self):
        dns = ("--set", "services.homeassistant.dnsForwarder.enabled=true",
               "--set", "services.homeassistant.dnsForwarder.image=example/dns:1",
               "--set", "services.homeassistant.dnsForwarder.corefile=example")
        output = render(*dns, "--set-json", 'services.homeassistant.podAnnotations={"checksum/config":"abc"}').stdout
        self.assertIn('checksum/config: abc', output)
        self.assertEqual(output.count('checksum/dns-forwarder:'), 1)
        for extra in ((), dns):
            result = render(*extra, "--set-json", 'services.homeassistant.podAnnotations={"checksum/dns-forwarder":"bad"}', check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('checksum/dns-forwarder is reserved', result.stderr)

    def test_extra_configmap_mounts(self):
        output = render("--set-json", 'services.homeassistant.extraVolumes=[{"name":"config-extra","configMap":{"name":"example-config"}}]',
                        "--set-json", 'services.homeassistant.extraVolumeMounts=[{"name":"config-extra","mountPath":"/config/example.yaml","subPath":"example.yaml","readOnly":true},{"name":"config-extra","mountPath":"/etc/example","readOnly":true}]').stdout
        self.assertIn('name: example-config', output)
        self.assertIn('mountPath: /config/example.yaml', output)
        self.assertIn('subPath: example.yaml', output)
        self.assertIn('mountPath: /etc/example', output)
        self.assertEqual(output.count('readOnly: true'), 2)
        self.assertIn('name: homeassistant-data', output)
        self.assertIn('name: host-dev', output)


if __name__ == "__main__":
    unittest.main()
