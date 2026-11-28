import unittest
from unittest.mock import patch

from backend import scheduler, workspace

with patch.object(scheduler, "start"):
    from app import app


def signal(key, category):
    return {
        "id": key, "title": key, "summary": "", "source": "Example",
        "url": "https://example.com", "heat": 30, "published": "2026-11-10",
        "categories": [category], "regions": ["USA"],
        "evidence": {"product_image": "https://example.com/image.png"},
    }


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_all_five_category_pages(self):
        for key, (label, _, _) in workspace.GROUPS.items():
            with self.subTest(category=key):
                response = self.client.get("/", query_string={"category": key})
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn(f'data-workspace-category="{key}"', page)
                self.assertIn(f'aria-current="page">{label}</a>', page)
                self.assertEqual(page.count('class="workspace-tile"'), 6)
                for path in ("research/trends", "research/pain-points", "research/personas",
                             "research/products", "competitive-tool", "opportunity-lab"):
                    self.assertIn(f'href="/{path}?category={key}"', page)
                for content in ('data-pain-dialog=', 'id="trendGrid"', 'id="qGrid"', 'id="consumerPersonas"'):
                    self.assertNotIn(content, page)
                self.assertNotIn('Demand Evolution', page)
                self.assertNotIn('insights-hero', page)
                self.assertNotIn('insights-cards', page)

    def test_research_pages_only_render_their_own_content(self):
        sections = {"trends": 'id="trendGrid"', "pain-points": 'data-pain-dialog=',
                    "personas": 'id="consumerPersonas"', "products": 'id="qGrid"'}
        for section, marker in sections.items():
            with self.subTest(section=section):
                response = self.client.get(f"/research/{section}?category=hair")
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn(marker, page)
                self.assertIn('href="/?category=hair"', page)
                self.assertIn(f'href="/research/{section}?category=body"', page)
                for other in set(sections.values()) - {marker}:
                    self.assertNotIn(other, page)
        self.assertEqual(self.client.get("/research/unknown").status_code, 404)
        self.assertEqual(self.client.get("/research/trends?category=invalid").status_code, 422)
        lab = self.client.get("/opportunity-lab?category=hair").get_data(as_text=True)
        self.assertIn('href="/?category=hair"', lab)
        self.assertIn('<option value="hair" selected>', lab)

    def test_trends_and_digest_use_same_group(self):
        rows = [signal("hair-signal", "hair"), signal("eye-signal", "eyes"),
                signal("nail-signal", "nails"), signal("skin-signal", "skincare")]
        with patch("app.store.load_state", return_value={"trends": rows}):
            query = {"category": "color-cosmetics"}
            trends = self.client.get("/api/trends", query_string=query).get_json()["trends"]
            digest = self.client.get("/api/digest/2026-11", query_string=query).get_json()
            self.assertEqual({p["id"] for p in trends}, {"eye-signal", "nail-signal"})
            self.assertEqual({p["id"] for p in digest["headline_trends"]}, {"eye-signal", "nail-signal"})

    def test_retail_is_filtered_and_does_not_fill_empty_category(self):
        with patch("app.store.load_state", return_value={"trends": []}):
            query = {"quarter": "2026-Q4", "category": "color-cosmetics"}
            board = self.client.get("/api/products/top", query_string=query).get_json()
            self.assertTrue(board["products"])
            self.assertTrue(all(p["category"] in workspace.GROUPS["color-cosmetics"][1]
                                for p in board["products"]))
            self.assertEqual([p["rank"] for p in board["products"]], list(range(1, len(board["products"]) + 1)))
            board = self.client.get("/api/products/top?quarter=2026-Q4&category=body").get_json()
            self.assertEqual(board["products"], [])
            self.assertIsNone(board["avg_rating"])
            self.assertEqual(board["total_reviews"], 0)

    def test_invalid_category_and_map_deep_link(self):
        for path in ("/", "/api/trends", "/api/digest/2026-11", "/api/products/top", "/competitive-tool"):
            self.assertEqual(self.client.get(path, query_string={"category": "invalid"}).status_code, 422)
        html = self.client.get("/competitive-tool?category=hair").get_data(as_text=True)
        self.assertIn('<option value="hair" selected>Hair Care</option>', html)


if __name__ == "__main__":
    unittest.main()
