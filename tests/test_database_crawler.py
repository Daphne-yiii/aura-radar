import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import database, products, sources, workspace


class DatabaseAndQuarterCrawlerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db_file = Path(self._tmp.name) / "test_radar.sqlite3"
        self._env_patch = patch.dict(os.environ, {"AURA_RADAR_DB": str(self.db_file)})
        self._env_patch.start()

    def tearDown(self):
        self._env_patch.stop()
        self._tmp.cleanup()

    def test_quarter_lock_preserves_historical_data_and_recomputes_stats(self):
        active_q = database.current_quarter()
        historical_q = "2025-Q4" if active_q != "2025-Q4" else "2025-Q3"

        with database.connect() as conn:
            # Seed historical quarter snapshot
            database.upsert_quarter_products(
                conn,
                [{"brand": "OldBrand", "name": "Locked Cream", "category": "skincare",
                  "price": "$50", "rating": 4.9, "reviews": 1000, "index": 99,
                  "momentum": 5.0, "data_origin": "curated"}],
                active_quarter=historical_q,
            )
            database.upsert_quarter_trends(
                conn,
                [{"id": "hist-1", "title": "Historical Signal", "summary": "Older quarter",
                  "source": "Allure", "url": "https://example.com/hist",
                  "published": "2025-11-10T10:00:00", "categories": ["skincare"],
                  "regions": ["USA"], "keywords": ["cream"],
                  "evidence": {"product_image": "https://example.com/a.jpg"}, "heat": 70}],
                active_quarter=active_q,
                allow_historical_seed=True,
            )

            # Now run an active-quarter update attempting to touch both quarters
            added_t, upd_t = database.upsert_quarter_trends(
                conn,
                [
                    {"id": "hist-1", "title": "Historical Signal", "summary": "Should NOT overwrite!",
                     "source": "Allure", "url": "https://example.com/hist",
                     "published": "2025-11-10T10:00:00", "categories": ["skincare"],
                     "regions": ["USA"], "evidence": {"product_image": "https://example.com/b.jpg"}, "heat": 99},
                    {"id": "curr-1", "title": "Current Barrier Elixir", "summary": "Active quarter item",
                     "source": "Open Beauty Facts", "url": "https://world.openbeautyfacts.org/product/123",
                     "published": "2026-11-28T10:00:00", "categories": ["skincare"],
                     "regions": ["GLOBAL"], "evidence": {"product_image": "https://example.com/c.jpg"}, "heat": 78},
                ],
                active_quarter=active_q,
                allow_historical_seed=False,
            )
            added_p, _upd_p = database.upsert_quarter_products(
                conn,
                [
                    {"brand": "CeraVe", "name": "Live Barrier Gel", "category": "skincare",
                     "price": "$19", "rating": 4.7, "reviews": 450, "index": 82, "momentum": 14.5,
                     "image": "https://example.com/gel.jpg", "data_origin": "crawled"},
                    {"brand": "CeraVe", "name": "Live Barrier Gel", "category": "skincare",
                     "price": "$19", "rating": 4.7, "reviews": 455, "index": 83, "momentum": 14.5,
                     "image": "https://example.com/gel.jpg", "data_origin": "crawled"},
                ],
                active_quarter=active_q,
            )
            self.assertEqual(added_t, 1)
            self.assertEqual(upd_t, 0)
            self.assertEqual(added_p, 1)

            hist_row = conn.execute("SELECT summary, heat FROM trends WHERE id = 'hist-1'").fetchone()
            self.assertEqual(hist_row["summary"], "Older quarter")
            self.assertEqual(hist_row["heat"], 70)

            hist_prod = conn.execute(
                "SELECT COUNT(*) FROM quarterly_products WHERE quarter = ?", (historical_q,)
            ).fetchone()[0]
            self.assertEqual(hist_prod, 1)

            stats = database.compute_statistics(conn, active_q, workspace.GROUPS)
            run1 = database.record_refresh_run(
                conn, database.now_iso(), active_q,
                1, added_t, upd_t, 0, added_p, 0, stats, {"OBF": {"ok": True, "count": 1}},
            )
            self.assertEqual(run1, 1)
            self.assertEqual(stats["quarter_products_count"], 1)
            self.assertEqual(stats["categories"]["skincare"]["products_quarter"], 1)

    def test_refresh_logs_fresh_run_and_stats_even_with_mocked_sources(self):
        fake_trends = [
            {
                "id": f"obf-{g}-{i}",
                "title": f"{g} live trend {i}",
                "summary": f"Live signal {i} in {g}",
                "source": "Open Beauty Facts",
                "tier": "live",
                "url": f"https://world.openbeautyfacts.org/product/{g}-{i}",
                "published": "2026-11-28T12:00:00",
                "categories": [members[0]],
                "regions": ["GLOBAL"],
                "keywords": ["live", g],
                "evidence": {"quote": "verified", "product_image": "https://example.com/p.jpg"},
                "heat": 70,
            }
            for g, (_, members, _) in workspace.GROUPS.items()
            for i in range(3)
        ]
        fake_prods = [
            {
                "brand": "TestBrand",
                "name": f"{g} SKU {i}",
                "category": members[0],
                "market": "Global",
                "price": "$25",
                "currency": "USD",
                "rating": 4.6,
                "reviews": 200 + i,
                "index": 75,
                "momentum": 12.0,
                "retailers": ["sephora", "amazon"],
                "image": "https://example.com/p.jpg",
                "data_origin": "crawled",
            }
            for g, (_, members, _) in workspace.GROUPS.items()
            for i in range(3)
        ]
        with patch.object(sources, "collect_all", return_value=(fake_trends, fake_prods, {"Mock": {"ok": True, "count": 15}})), \
             patch("backend.sources.ogimage.enrich_missing", return_value=0):
            res1 = sources.refresh()
            res2 = sources.refresh()
        self.assertGreater(res2["run_id"], res1["run_id"])
        self.assertEqual(res2["stats"]["quarter_products_count"] >= 15, True)
        state = database.load_full_state(static_boards=products.BOARDS, groups=workspace.GROUPS)
        self.assertEqual(len(state["refresh_runs"]), 2)
        self.assertEqual(state["refresh_runs"][0]["id"], res2["run_id"])

    def test_signal_type_filter_and_retail_leader_ranking(self):
        from app import app
        fake_state = {
            "trends": [
                {"id": "ed-1", "title": "Vogue barrier story", "summary": "Editorial trend",
                 "source": "Vogue Beauty", "tier": "live", "url": "https://vogue.com/1",
                 "published": "2026-11-28T10:00:00", "categories": ["skincare"], "regions": ["USA"],
                 "evidence": {"product_image": "https://example.com/1.jpg"}, "heat": 82},
                {"id": "cat-1", "title": "OBF Cream", "summary": "Barcode SKU",
                 "source": "Open Beauty Facts", "tier": "live", "url": "https://world.openbeautyfacts.org/product/1",
                 "published": "2026-11-28T10:00:00", "categories": ["skincare"], "regions": ["GLOBAL"],
                 "evidence": {"quote": "verified", "product_image": "https://example.com/2.jpg"}, "heat": 60},
            ],
            "product_boards": {
                "2026-Q4": [
                    {"brand": "Indie Formulation", "name": "OBF Item", "category": "skincare",
                     "market": "Europe", "price": "$28", "currency": "USD", "rating": 4.7,
                     "reviews": 500, "index": 90, "momentum": 12.0, "retailers": ["amazon"],
                     "image": "https://example.com/obf.jpg", "image_source": "Open Beauty Facts (live crawl)",
                     "query": "obf item", "highlights": ["Ceramide"], "data_origin": "crawled"},
                    {"brand": "Drunk Elephant", "name": "Protini Cream", "category": "skincare",
                     "market": "North America", "price": "$68", "currency": "USD", "rating": 4.7,
                     "reviews": 39200, "index": 82, "momentum": 24.6, "retailers": ["sephora"],
                     "image": "skincare-protini.jpg", "image_source": "Studio product visual",
                     "query": "drunk elephant protini", "highlights": ["Peptide"], "data_origin": "curated"},
                ]
            },
        }
        client = app.test_client()
        with patch("app.store.load_state", return_value=fake_state):
            all_res = client.get("/api/trends?category=skincare").get_json()
            self.assertEqual(all_res["editorial_count"], 1)
            self.assertEqual(all_res["catalog_count"], 1)
            ed_res = client.get("/api/trends?category=skincare&signal_type=editorial").get_json()
            self.assertEqual([t["id"] for t in ed_res["trends"]], ["ed-1"])
            cat_res = client.get("/api/trends?category=skincare&signal_type=catalog").get_json()
            self.assertEqual([t["id"] for t in cat_res["trends"]], ["cat-1"])
            board = client.get("/api/products/top?quarter=2026-Q4&category=skincare").get_json()
            self.assertEqual(board["products"][0]["brand"], "Drunk Elephant")
            self.assertFalse(board["products"][0]["metrics_estimated"])
            self.assertTrue(board["products"][1]["metrics_estimated"])

    def test_makeup_catalog_rejects_known_dead_image_urls(self):
        from unittest.mock import MagicMock
        from backend.sources import makeup_catalog
        cache = {}
        sess = MagicMock()
        self.assertFalse(makeup_catalog._image_ok(sess, "https://www.dior.com/beauty/version-5.14/x.jpg", cache))
        self.assertFalse(makeup_catalog._image_ok(sess, "https://www.clinique.com/media/export/cms/products/x.png", cache))
        self.assertFalse(makeup_catalog._image_ok(sess, "https://www.purpicks.com/wp-content/uploads/2018/x.png", cache))
        sess.head.assert_not_called()

    def test_currency_conversion_in_competitive_and_opportunity_map(self):
        from app import app
        from backend import config, opportunity
        fake_state = {
            "trends": [],
            "product_boards": {
                "2026-Q4": [
                    {"brand": "CeraVe", "name": "Foaming Cleanser", "category": "skincare",
                     "market": "North America", "price": "$10", "currency": "USD", "rating": 4.8,
                     "reviews": 1200, "index": 90, "momentum": 12.0, "retailers": ["amazon"],
                     "image": "real-03.png", "image_source": "cerave.com", "query": "cerave",
                     "highlights": ["Ceramide"], "data_origin": "curated"},
                ]
            },
        }
        client = app.test_client()
        with patch("app.store.load_state", return_value=fake_state), \
             patch("backend.opportunity.store.load_state", return_value=fake_state):
            comp = client.get("/api/competitive/products").get_json()
            self.assertEqual(comp["fx_rates"]["USD_to_CNY"], config.USD_TO_CNY_RATE)
            peers = opportunity.market_map({"category": "skincare", "currency": "CNY"})
            self.assertTrue(peers)
            cerave = next(p for p in peers if p["brand"] == "CeraVe")
            self.assertEqual(cerave["price"], round(10 * config.USD_TO_CNY_RATE, 2))
            self.assertEqual(cerave["orig_price"], "$10")

    def test_category_and_product_level_pains_and_personas(self):
        import json
        from pathlib import Path
        from app import app
        from backend import category_intel, workspace

        insights = json.loads(Path("data/consumer_insights.json").read_text(encoding="utf-8"))
        personas = json.loads(Path("data/consumer_personas.json").read_text(encoding="utf-8"))

        # Every single research category now gets 5 distinct pain points
        seen_titles = {}
        for gkey in workspace.GROUPS:
            pains = category_intel.category_pain_points(gkey, insights, [], [])
            self.assertEqual(len(pains), 5)
            seen_titles[gkey] = [p["label"] for p in pains]
            cards = category_intel.category_personas(gkey, personas, {"genz": 5, "mature": 4, "male": 3}, [])
            self.assertEqual(len(cards), 3)
            self.assertTrue(all(c["focus_zh"] for c in cards))
        self.assertEqual(len(workspace.GROUPS), 9)
        self.assertNotEqual(seen_titles["skincare"], seen_titles["fragrance"])
        self.assertNotEqual(seen_titles["hair"], seen_titles["lips"])
        self.assertNotEqual(seen_titles["suncare"], seen_titles["skincare"])
        self.assertNotEqual(seen_titles["face"], seen_titles["eyes"])
        self.assertNotEqual(seen_titles["fragrance"], seen_titles["body"])

        # Individual products get different SKU-level pain & audience analysis
        p1 = category_intel.analyze_product(
            {"brand": "CeraVe", "name": "Foaming Barrier Cleanser", "category": "skincare",
             "price": "$15", "rating": 4.8, "highlights": ["Ceramide", "Barrier repair"]},
            insights,
        )
        p2 = category_intel.analyze_product(
            {"brand": "Sol de Janeiro", "name": "Pistachio Mist", "category": "fragrance",
             "price": "$44", "rating": 4.8, "highlights": ["Gourmand", "Pistachio", "Mist"]},
            insights,
        )
        self.assertNotEqual(p1["matched_pains"][0]["label_en"], p2["matched_pains"][0]["label_en"])
        self.assertEqual(p1["price_tier_en"], "Mass / Accessible Hero")

        client = app.test_client()
        frag_html = client.get("/research/pain-points?category=fragrance").get_data(as_text=True)
        self.assertIn("data-pain-dialog=", frag_html)

        tiers = category_intel.spending_tier_personas("face", [
            {"brand": "A", "name": "Cheap", "category": "face", "price": "$6", "rating": 4.2, "rank": 1},
            {"brand": "B", "name": "Mid", "category": "face", "price": "$22", "rating": 4.6, "rank": 2},
            {"brand": "C", "name": "Lux", "category": "face", "price": "$52", "rating": 4.9, "rank": 3},
            {"brand": "D", "name": "Cheap2", "category": "face", "price": "$8", "rating": 4.1, "rank": 4},
            {"brand": "E", "name": "Mid2", "category": "face", "price": "$26", "rating": 4.5, "rank": 5},
            {"brand": "F", "name": "Lux2", "category": "face", "price": "$58", "rating": 4.8, "rank": 6},
        ])
        self.assertEqual([t["id"] for t in tiers], ["prestige", "masstige", "budget"])
        self.assertNotEqual(tiers[0]["recommended_skus"][0]["brand"], tiers[2]["recommended_skus"][0]["brand"])
        pers_html = client.get("/research/personas?category=face").get_data(as_text=True)
        self.assertIn("By Spending Tier", pers_html)

    def test_opportunity_lab_dual_providers_and_smart_preview(self):
        import json
        from unittest.mock import Mock
        from app import app
        client = app.test_client()
        page_html = client.get("/opportunity-lab?category=fragrance").get_data(as_text=True)
        self.assertIn("DeepSeek API", page_html)
        self.assertIn("OpenAI API", page_html)
        self.assertIn("id=\"generate-deepseek\"", page_html)
        self.assertIn("id=\"generate-openai\"", page_html)

        with tempfile.TemporaryDirectory() as tmp:
            opp_db = Path(tmp) / "opp.sqlite3"
            with patch.dict("os.environ", {"AURA_OPPORTUNITY_DB": str(opp_db)}, clear=False):
                # Initialize workspace cookie
                client.get("/opportunity-lab?category=skincare")
                prof_res = client.get("/api/opportunity/profile?category=skincare&currency=USD")
                self.assertEqual(prof_res.status_code, 200)
                prof_json = prof_res.get_json()
                self.assertIn("deepseek", prof_json["ai_providers"])
                self.assertIn("openai", prof_json["ai_providers"])
                self.assertTrue(prof_json["competitors"])

                # Save a brief and run smart local preview in ZH
                put_res = client.put("/api/opportunity/profile", json={
                    "name": "CalmCell",
                    "audience": "敏感泛红肌",
                    "brief": "温和神经酰胺屏障修护精华",
                    "category": "skincare",
                    "currency": "USD",
                    "price": 36,
                    "rating": 4.7,
                })
                self.assertEqual(put_res.status_code, 200)
                prev_res = client.post("/api/opportunity/generate", json={
                    "mode": "needs", "preview": True, "lang": "zh",
                })
                self.assertEqual(prev_res.status_code, 200)
                prev_json = prev_res.get_json()
                self.assertIn("CalmCell", prev_json["result"]["title"])
                self.assertIn("$36", prev_json["result"]["opportunity"])

                # Mock DeepSeek Chat Completions response
                mock_resp = Mock()
                mock_resp.raise_for_status = lambda: None
                mock_resp.json.return_value = {
                    "choices": [{"message": {"content": json.dumps({
                        "title": "DeepSeek 屏障精华切入",
                        "opportunity": "切入敏感肌温和修护细分",
                        "validation": "5人盲测",
                        "limitation": "需临床耐受验证",
                        "evidence_ids": [prev_json["evidence"][0]["id"]],
                    })}}]
                }
                with patch("backend.opportunity.requests.post", return_value=mock_resp) as post_mock:
                    ds_res = client.post("/api/opportunity/generate", json={
                        "mode": "needs",
                        "preview": False,
                        "provider": "deepseek",
                        "base_url": "https://relay.example.com/v1",
                        "api_key": "sk-test-deepseek-123456",
                        "model": "deepseek-ai/DeepSeek-V3",
                        "wire_api": "chat_completions",
                        "lang": "zh",
                    })
                self.assertEqual(ds_res.status_code, 200)
                self.assertEqual(ds_res.get_json()["engine"], "deepseek")
                self.assertEqual(post_mock.call_args[0][0], "https://relay.example.com/v1/chat/completions")


if __name__ == "__main__":
    unittest.main()
