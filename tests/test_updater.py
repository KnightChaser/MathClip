import io
import json
import unittest
from urllib.error import URLError

from mathclip.updater import (
    UpdateStatus,
    check_for_updates,
    is_newer_version,
    parse_stable_version,
)


class _FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


class UpdaterTests(unittest.TestCase):
    def test_version_parsing_and_numeric_comparison(self):
        self.assertEqual(parse_stable_version("v0.2.0"), (0, 2, 0))
        self.assertIsNone(parse_stable_version("v0.3.0-rc1"))
        self.assertTrue(is_newer_version("0.10.0", "0.2.0"))
        self.assertFalse(is_newer_version("v0.2.0", "0.2.0"))
        self.assertFalse(is_newer_version("0.3.0-beta.1", "0.2.0"))

    def test_check_for_updates_states(self):
        def ok_opener(payload):
            data = json.dumps(payload).encode("utf-8")
            return lambda _req, timeout=10.0: _FakeResponse(data)

        avail = check_for_updates(
            "0.2.0",
            opener=ok_opener(
                {
                    "tag_name": "v0.3.0",
                    "prerelease": False,
                    "draft": False,
                    "html_url": "https://github.com/KnightChaser/MathClip/releases/tag/v0.3.0",
                }
            ),
        )
        self.assertIs(avail.status, UpdateStatus.UPDATE_AVAILABLE)
        self.assertEqual(avail.latest_version, "0.3.0")

        up_to_date = check_for_updates(
            "0.2.0",
            opener=ok_opener({"tag_name": "v0.2.0", "prerelease": False}),
        )
        self.assertIs(up_to_date.status, UpdateStatus.UP_TO_DATE)

        prerelease = check_for_updates(
            "0.2.0",
            opener=ok_opener({"tag_name": "v0.3.0-rc1", "prerelease": True}),
        )
        self.assertIs(prerelease.status, UpdateStatus.UP_TO_DATE)

        malformed = check_for_updates(
            "0.2.0",
            opener=lambda _req, timeout=10.0: _FakeResponse(b"{bad-json"),
        )
        self.assertIs(malformed.status, UpdateStatus.FAILED)

        def fail_opener(_req, timeout=10.0):
            raise URLError("offline")

        failed = check_for_updates("0.2.0", opener=fail_opener)
        self.assertIs(failed.status, UpdateStatus.FAILED)

    def test_create_https_context_enforces_tls_verification(self):
        import ssl

        from mathclip.net import create_https_context

        ctx = create_https_context()
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertGreater(ctx.cert_store_stats().get("x509_ca", 0), 0)
