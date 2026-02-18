from django.test import SimpleTestCase

from jobs.store_rankings import RankedApp, calculate_trends, parse_rows


class StoreRankingHelpersTests(SimpleTestCase):
    def test_parse_rows_skips_invalid_rows(self):
        rows = [
            ["1", "com.a", "App A"],
            ["invalid", "com.b", "App B"],
            ["3", "com.c"],
            ["2", "com.b", "App B"],
        ]

        parsed = parse_rows(rows)

        self.assertEqual(
            parsed,
            [
                RankedApp(rank=1, app_id="com.a", name="App A"),
                RankedApp(rank=2, app_id="com.b", name="App B"),
            ],
        )

    def test_calculate_trends_sorts_by_largest_rise(self):
        previous = [
            RankedApp(rank=10, app_id="com.a", name="App A"),
            RankedApp(rank=6, app_id="com.b", name="App B"),
        ]
        current = [
            RankedApp(rank=2, app_id="com.a", name="App A"),  # +8
            RankedApp(rank=5, app_id="com.b", name="App B"),  # +1
            RankedApp(rank=1, app_id="com.new", name="New App"),  # NEW => 0
        ]

        trends = calculate_trends(current, previous)

        self.assertEqual(trends[0]["app_id"], "com.a")
        self.assertEqual(trends[0]["change"], 8)
        self.assertEqual(trends[1]["app_id"], "com.b")
        self.assertEqual(trends[1]["change"], 1)
        self.assertEqual(trends[2]["app_id"], "com.new")
        self.assertEqual(trends[2]["previous_rank"], "NEW")
