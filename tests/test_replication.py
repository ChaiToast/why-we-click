import unittest

from analysis.replication import replicate, verdict


class VerdictTests(unittest.TestCase):
    def test_nine_of_ten_holds_but_eight_does_not(self):
        self.assertEqual(verdict([0.7] * 9 + [0.3], 1)["result"], "holds")
        self.assertEqual(verdict([0.7] * 8 + [0.3] * 2, 1)["result"], "not shown")

    def test_direction_and_small_samples(self):
        self.assertEqual(verdict([0.3] * 10, -1)["result"], "holds")
        self.assertEqual(verdict([0.3] * 10, 1)["result"], "reverses")
        self.assertEqual(verdict([0.9] * 5, 1)["result"], "too few to say")
        self.assertEqual(verdict([0.9] * 10, 0)["result"], "reported only")


class ReplicateTests(unittest.TestCase):
    def test_discovery_channel_is_not_counted(self):
        rows = [
            {
                "channel": channel,
                "video_id": f"{channel}{i}",
                "title": "I Survived 7 Days" if i % 2 else "A Plain Title",
                "upload_date": f"2024-{1 + i // 28:02d}-{1 + i % 28:02d}",
                "views": 300 if i % 2 else 100,
            }
            for channel in ("@MrBeast", "@Other")
            for i in range(200)
        ]
        out = replicate(rows)
        self.assertTrue(out["channels"]["@MrBeast"]["discovery"])
        self.assertEqual(out["channels"]["@Other"]["features"]["curiosity"]["win_share"], 1.0)
        self.assertEqual(out["predictions"]["curiosity"]["channels"], 1)


if __name__ == "__main__":
    unittest.main()
