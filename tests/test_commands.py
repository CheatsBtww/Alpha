import unittest
from unittest.mock import patch
from alpha import __main__ as app


class Commands(unittest.TestCase):
    def test_phrasing(self):
        for phrase, expected in [
            ("Can you pause the video?", ("key", "pause")),
            ("Can you please close the Chrome?", ("close", "chrome")),
            ("Can you close the browser?", ("close", "chrome")),
            ("Can you play me some music?", ("play", "music")),
            ("Open Chrome and play some riddim on YouTube.", ("play", "riddim")),
            ("Volume up", ("key", "volume up")),
            ("What next?", ("ask", "What next?")),
            ("Look at my screen", ("screen", "Look at my screen")),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(app.route(phrase), expected)

    def test_media_context_expires(self):
        with (
            patch.object(app, "music_until", 50),
            patch.object(app.time, "monotonic", side_effect=[49, 51]),
        ):
            self.assertEqual(app.route("Change it"), ("key", "next track"))
            self.assertEqual(app.route("Change it")[0], "ask")

    @patch.object(app, "say")
    def test_followup(self, say):
        with (
            patch.object(app, "reply_until", 0),
            patch.object(app.time, "monotonic", return_value=30),
        ):
            app.finish_reply("Done.")
            self.assertEqual(app.reply_until, 0)
            app.finish_reply("Which genre?")
            self.assertEqual(app.reply_until, 42)
            app.submit("Stop speaking")
            self.assertEqual(app.reply_until, 0)
            app.interrupt.clear()

    def test_private_address(self):
        with self.assertRaises(ValueError):
            app.browse("127.0.0.1")

    def test_wake(self):
        self.assertEqual(app.wake.sub("", "Hey Alpha, open Chrome"), "open Chrome")
        self.assertIsNone(app.wake.match("open Chrome"))
