import unittest
from unittest.mock import patch

from backend import classify, scheduler
from backend.sources import http_client, social

with patch.object(scheduler, "start"):
    from app import app


class CrawlerAndSecurityFixesTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_word_boundary_prevents_led_false_positive(self):
        cats = classify.detect_categories("Shielded barrier cream", "Concealed redness")
        self.assertNotIn("beauty-tech", cats)
        self.assertIn("skincare", cats)

    def test_extract_keywords_filters_generic_umbrella_terms(self):
        kws = classify.extract_keywords(
            "Beauty skin care brand deals for peptide barrier serum",
            "Exclusive beauty routine with peptide and ceramide",
        )
        self.assertNotIn("beauty", kws)
        self.assertNotIn("skin", kws)
        self.assertNotIn("deals", kws)
        self.assertIn("peptide", kws)

    def test_ascii_ca_bundle_is_ascii_and_exists(self):
        path = http_client.ascii_ca_bundle()
        with open(path, "rb") as fh:
            self.assertGreater(len(fh.read(256)), 0)
        # When an ASCII folder is writable (outside sandbox), it copies there cleanly.
        http_client._ca_bundle_path = None
        with patch.dict("os.environ", {"PUBLIC": r"C:\Users\Public"}), \
             patch("backend.sources.http_client.os.makedirs"), \
             patch("backend.sources.http_client.os.path.exists", return_value=False), \
             patch("backend.sources.http_client.shutil.copy2") as mock_copy:
            chosen = http_client.ascii_ca_bundle()
            chosen.encode("ascii")
            mock_copy.assert_called_once()
        http_client._ca_bundle_path = None

    def test_ssrf_guard_blocks_loopback_and_private_urls(self):
        self.assertFalse(http_client.is_safe_public_url("http://127.0.0.1:5001/"))
        self.assertFalse(http_client.is_safe_public_url("http://localhost/admin"))
        self.assertFalse(http_client.is_safe_public_url("http://169.254.169.254/latest/meta-data/"))
        self.assertFalse(http_client.is_safe_public_url("http://10.0.0.1/internal"))
        self.assertFalse(http_client.is_safe_public_url("http://192.168.1.1/router"))
        self.assertFalse(http_client.is_safe_public_url("file:///etc/passwd"))
        self.assertEqual(self.client.get("/api/img?url=http://127.0.0.1:5001/").status_code, 400)
        with patch("backend.sources.http_client.socket.getaddrinfo",
                   return_value=[(2, 1, 6, "", ("198.18.2.192", 443))]):
            self.assertTrue(http_client.is_safe_public_url("https://cdn.trendhunterstatic.com/a.jpg"))

    def test_social_collectors_have_queries_and_report_failures(self):
        from backend import config, products
        self.assertTrue(social._TIKTOK_QUERIES)
        self.assertFalse(hasattr(social, "collect_rednote"))
        self.assertNotIn("Rednote", config.SOURCES)
        for cn in ("tmall", "taobao", "jd"):
            self.assertNotIn(cn, products.RETAILERS)
        with patch.object(social, "_ddg", return_value=[]):
            self.assertEqual(social.collect_tiktok(), [])


if __name__ == "__main__":
    unittest.main()
