import hashlib
import json
import unittest
from unittest import mock

import update


class UpdaterTests(unittest.TestCase):
    def test_extracts_commented_container_config(self):
        config = """\
kind: ContainerConfig
name: adguardhome # Name of the container.
image: docker.io/adguard/adguardhome:latest # OCI image.
"""
        with mock.patch.object(update, "talos", return_value=json.dumps({"spec": config})):
            self.assertEqual(update.configured_image(), update.IMAGE)

    def test_rejects_an_unmanaged_image(self):
        config = "kind: ContainerConfig\nname: adguardhome\nimage: example.org/other:latest\n"
        with mock.patch.object(update, "talos", return_value=json.dumps({"spec": config})):
            with self.assertRaises(ValueError):
                update.configured_image()

    def test_matching_digest_does_not_patch(self):
        digest = "sha256:" + "a" * 64
        with (
            mock.patch.object(update, "latest_digest", return_value=digest),
            mock.patch.object(update, "configured_image", return_value=update.IMAGE + "@" + digest),
            mock.patch.object(update, "talos") as talos,
            mock.patch.object(update, "wait_healthy") as health,
        ):
            update.main()
            talos.assert_not_called()
            health.assert_called_once_with(digest)

    def test_new_digest_patches_and_waits_for_new_generation(self):
        digest = "sha256:" + "b" * 64
        desired = update.IMAGE + "@" + digest
        with (
            mock.patch.object(update, "latest_digest", return_value=digest),
            mock.patch.object(update, "configured_image", side_effect=[update.IMAGE, desired]),
            mock.patch.object(update, "container_status", return_value={"generation": 7}),
            mock.patch.object(update, "talos") as talos,
            mock.patch.object(update, "wait_healthy") as health,
        ):
            update.main()
            args = talos.call_args.args
            self.assertEqual(args[:3], ("patch", "machineconfig", "--patch"))
            self.assertEqual(json.loads(args[3])["image"], desired)
            health.assert_called_once_with(digest, 7)

    def test_waits_until_requested_image_is_running_and_healthy(self):
        digest = "sha256:" + "b" * 64
        old = {"state": "running", "health": "healthy", "generation": 8, "image": "old"}
        new = {**old, "image": digest}
        with (
            mock.patch.object(update, "container_status", side_effect=[old, new]),
            mock.patch.object(update.time, "sleep") as sleep,
        ):
            update.wait_healthy(digest, 7)
            sleep.assert_called_once_with(5)

    def test_registry_digest_must_match_manifest_body(self):
        body = b'{"schemaVersion":2}'
        token = mock.MagicMock()
        token.__enter__.return_value = token
        token.read.return_value = b'{"token":"test"}'
        manifest = mock.MagicMock()
        manifest.__enter__.return_value = manifest
        manifest.read.return_value = body
        manifest.headers.get.return_value = "sha256:" + hashlib.sha256(body).hexdigest()
        with mock.patch.object(update.urllib.request, "urlopen", side_effect=[token, manifest]):
            self.assertEqual(update.latest_digest(), manifest.headers.get.return_value)
        manifest.headers.get.return_value = "sha256:" + "0" * 64
        with mock.patch.object(update.urllib.request, "urlopen", side_effect=[token, manifest]):
            with self.assertRaises(ValueError):
                update.latest_digest()


if __name__ == "__main__":
    unittest.main()
