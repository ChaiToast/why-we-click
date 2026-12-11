import unittest

from backend.psychology import (
    build_pairs,
    feature_win_rates,
    largest_dollar_figure,
    title_clues,
    title_features,
    wilson_interval,
)


def video(video_id, title, views, day="2024-01-01", channel="@MrBeast"):
    return {
        "video_id": video_id,
        "channel": channel,
        "title": title,
        "upload_date": day,
        "views": views,
        "thumbnail_url": "x",
        "features": title_features(title),
    }


class TitleTests(unittest.TestCase):
    def test_features(self):
        self.assertEqual(title_features("$1 vs $500,000 Plane Ticket"), ["contrast", "salience"])
        self.assertEqual(title_features("I Survived 7 Days In A Cave"), ["curiosity"])
        self.assertEqual(title_features("Giving Away A House"), ["reciprocity"])
        self.assertEqual(title_features("World's Largest Maze"), [])

    def test_clues(self):
        self.assertEqual(title_clues("1,000 Blind People See For The First Time"), ["helping", "crowd"])
        self.assertEqual(title_clues("2,000,000 People Get Clean Water"), ["helping", "crowd"])
        self.assertNotIn("crowd", title_clues("$1 vs $1,000,000 Hotel Room"))
        self.assertNotIn("helping", title_clues("Last To Leave Keeps The House"))

    def test_longer_video_is_a_reason(self):
        short = {**video("a", "x", 100), "duration": 60}
        long = {**video("b", "y", 300), "duration": 600}
        self.assertEqual(feature_win_rates([(long, short)])["longer"], {"pairs": 1, "win_share": 1.0})

    def test_largest_dollar_figure(self):
        self.assertEqual(largest_dollar_figure("$1 vs $500,000"), 500_000)
        self.assertIsNone(largest_dollar_figure("No money here"))


class StatsTests(unittest.TestCase):
    def test_wilson_interval_is_wide_for_small_samples(self):
        low, high = wilson_interval(7, 13)
        self.assertAlmostEqual(low, 0.291, places=3)
        self.assertAlmostEqual(high, 0.768, places=3)
        self.assertEqual(wilson_interval(0, 0), (0.0, 1.0))


class PairTests(unittest.TestCase):
    def test_pairs_need_a_clear_gap_same_channel_and_period(self):
        videos = [
            video("a", "I Survived 7 Days", 300),
            video("b", "Giving Away A Car", 100),
            video("c", "Too close", 310),
            video("d", "Other channel", 10, channel="@Other"),
            video("e", "Much later", 10, day="2024-06-01"),
        ]
        ids = {(w["video_id"], l["video_id"]) for w, l in build_pairs(videos)}
        self.assertEqual(ids, {("a", "b"), ("c", "b")})
        rates = feature_win_rates(build_pairs(videos))
        self.assertEqual(rates["reciprocity"], {"pairs": 2, "win_share": 0.0})


if __name__ == "__main__":
    unittest.main()
