import os
import subprocess as sp
import sys
import threading
import unittest
from unittest.mock import MagicMock, patch

from alpha import __main__ as app
from alpha import config
from alpha.platforms import get_backend
from alpha.platforms.base import speak_process
from alpha.platforms.macos import MacOSBackend, select_voice
from alpha.platforms.windows import WindowsBackend
from alpha.player import Player


class PlatformTests(unittest.TestCase):
    def test_select_platform_without_windows_apis(self):
        self.assertIsInstance(get_backend("darwin"), MacOSBackend)
        self.assertIsInstance(get_backend("win32"), WindowsBackend)
        self.assertFalse(get_backend("darwin").global_default)
        self.assertTrue(get_backend("win32").global_default)

    def test_process_options(self):
        self.assertEqual(config.process_options("darwin"), {})
        self.assertEqual(config.process_options("linux"), {})
        self.assertIn("creationflags", config.process_options("win32"))

    @patch.dict(os.environ, {"ALPHA_CODEX": "/custom/codex"})
    @patch.object(config.shutil, "which", return_value="/custom/codex")
    def test_codex_override(self, which):
        self.assertEqual(config.codex_executable("darwin"), "/custom/codex")
        which.assert_called_once_with("/custom/codex")

    @patch.dict(os.environ, {}, clear=True)
    @patch.object(config.shutil, "which", side_effect=[None, "/opt/homebrew/bin/codex"])
    def test_codex_homebrew(self, which):
        self.assertEqual(config.codex_executable("darwin"), "/opt/homebrew/bin/codex")

    @patch.dict(os.environ, {}, clear=True)
    @patch.object(config.shutil, "which", return_value=None)
    def test_codex_missing(self, which):
        with self.assertRaisesRegex(RuntimeError, "Codex CLI not found"):
            config.codex_executable("darwin")

    @patch.dict(os.environ, {"ALPHA_CHROME": "/custom/Chrome"})
    def test_chrome_override(self):
        self.assertEqual(config.find_chrome("darwin"), "/custom/Chrome")

    @patch.dict(os.environ, {}, clear=True)
    @patch.object(config.Path, "is_file", return_value=True)
    def test_mac_chrome_path(self, is_file):
        self.assertEqual(config.find_chrome("darwin"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

    @patch("alpha.platforms.macos.run_checked", return_value="")
    def test_mac_launching(self, run):
        mac = MacOSBackend()
        for app_id, bundle in (
            ("calculator", "com.apple.calculator"), ("files", "com.apple.finder"),
            ("editor", "com.apple.TextEdit"), ("settings", "com.apple.systempreferences"),
        ):
            mac.open_app(app_id)
            run.assert_called_with(["/usr/bin/open", "-b", bundle])

    @patch.dict(os.environ, {}, clear=True)
    @patch("alpha.platforms.macos.run_checked")
    def test_mac_open_url(self, run):
        MacOSBackend().open_url("https://www.youtube.com/", None)
        run.assert_called_once_with(["/usr/bin/open", "-b", "com.google.Chrome", "https://www.youtube.com/"])

    @patch("alpha.platforms.macos.applescript")
    def test_safe_close(self, script):
        script.return_value = "Requested close of one Chrome window."
        self.assertEqual(MacOSBackend().close_window(), script.return_value)
        self.assertIn("close front window", script.call_args.args[0])
        self.assertNotIn("quit", script.call_args.args[0])

    @patch("alpha.platforms.macos.applescript")
    def test_volume_dispatch(self, script):
        MacOSBackend().media_key("volume up")
        self.assertIn("if levelNow > 100", script.call_args.args[0])
        MacOSBackend().media_key("volume down")
        self.assertIn("if levelNow < 0", script.call_args.args[0])
        MacOSBackend().media_key("toggle mute")
        self.assertIn("output muted", script.call_args.args[0])

    @patch("alpha.platforms.macos.run_checked", side_effect=RuntimeError("not authorized (-1743)"))
    def test_permission_error(self, run):
        with self.assertRaisesRegex(RuntimeError, "Automation"):
            MacOSBackend().close_window()

    def test_global_shortcut_denied(self):
        mock = MagicMock()
        mock.CGPreflightListenEventAccess.return_value = False
        mock.CGRequestListenEventAccess.return_value = False
        with patch.dict(sys.modules, {"Quartz": mock}):
            mac = MacOSBackend()
            self.assertIn("Input Monitoring", mac.prepare_global_ptt("F6"))
            self.assertFalse(mac.global_ptt_held("F6"))
            mock.CGEventSourceKeyState.assert_not_called()

    def test_global_shortcut_uses_one_configured_key(self):
        mock = MagicMock()
        mock.CGPreflightListenEventAccess.return_value = True
        mock.CGEventSourceKeyState.return_value = True
        with patch.dict(sys.modules, {"Quartz": mock}):
            mac = MacOSBackend()
            self.assertIsNone(mac.prepare_global_ptt("F6"))
            self.assertTrue(mac.global_ptt_held("F6"))
            mock.CGEventSourceKeyState.assert_called_once_with(mock.kCGEventSourceStateCombinedSessionState, 97)

    @patch("PIL.ImageGrab.grab")
    def test_screen_permission_denied(self, grab):
        mock = MagicMock()
        mock.CGPreflightScreenCaptureAccess.return_value = False
        with patch.dict(sys.modules, {"Quartz": mock}):
            with self.assertRaisesRegex(RuntimeError, "Screen Recording"):
                MacOSBackend().screenshot()
            mock.CGRequestScreenCaptureAccess.assert_called_once()
            grab.assert_not_called()

    @patch("PIL.ImageGrab.grab")
    def test_screen_permission_granted(self, grab):
        mock = MagicMock()
        mock.CGPreflightScreenCaptureAccess.return_value = True
        with patch.dict(sys.modules, {"Quartz": mock}):
            self.assertIs(MacOSBackend().screenshot(), grab.return_value)
            grab.assert_called_once()
            mock.CGRequestScreenCaptureAccess.assert_not_called()

    @patch.dict(os.environ, {}, clear=True)
    @patch("alpha.platforms.macos.run_checked", return_value="Samantha  en_US # Hello\nThomas  fr_FR # Bonjour")
    def test_tts_language(self, run):
        select_voice.cache_clear()
        self.addCleanup(select_voice.cache_clear)
        self.assertEqual(select_voice("fr"), "Thomas")
        self.assertEqual(select_voice("en"), "Samantha")

    @patch("alpha.platforms.base.sp.Popen")
    def test_tts_cancellation(self, popen):
        interrupt, quiet = threading.Event(), threading.Event()
        proc = popen.return_value
        proc.poll.side_effect = [None, 0]
        proc.wait.return_value = -15

        def write(_):
            interrupt.set()

        proc.stdin.write.side_effect = write
        proc.stdin.closed = True
        speak_process(["/usr/bin/say"], b"Hello", interrupt, quiet)
        proc.terminate.assert_called_once()
        proc.wait.assert_called_once_with(timeout=2)

    @patch("alpha.platforms.base.sp.Popen")
    def test_muted_speech_does_not_start_process(self, popen):
        quiet = threading.Event()
        quiet.set()
        speak_process(["/usr/bin/say"], b"Hello", threading.Event(), quiet)
        popen.assert_not_called()

    @patch("alpha.platforms.macos.applescript")
    def test_media_selects_only_running_supported_player(self, script):
        workspace = MagicMock()
        workspace.NSWorkspace.sharedWorkspace().runningApplications.return_value = [
            MagicMock(bundleIdentifier=lambda: "com.apple.Music"),
        ]
        script.side_effect = ["playing", ""]
        with patch.dict(sys.modules, {"AppKit": workspace}):
            self.assertIn("Music", MacOSBackend().media_key("pause"))
        self.assertIn("to pause", script.call_args.args[0])
        self.assertNotIn("spotify", str(script.call_args_list))

    @patch("alpha.platforms.macos.applescript")
    def test_ambiguous_player_is_not_changed(self, script):
        workspace = MagicMock()
        workspace.NSWorkspace.sharedWorkspace().runningApplications.return_value = [
            MagicMock(bundleIdentifier=lambda: "com.apple.Music"),
            MagicMock(bundleIdentifier=lambda: "com.spotify.client"),
        ]
        script.side_effect = ["playing", "playing"]
        with patch.dict(sys.modules, {"AppKit": workspace}):
            self.assertIn("No single", MacOSBackend().media_key("pause"))
        self.assertEqual(script.call_count, 2)

    def test_player_no_tab_does_not_claim_success(self):
        self.assertIsNone(Player().media_action("pause"))

    def test_player_pause_only_controlled_tab(self):
        player = Player()
        page = player.page = MagicMock()
        page.url = "https://www.youtube.com/watch?v=abcdefghijk"
        page.is_closed.return_value = False
        player.index = 0
        video = page.locator.return_value.first
        video.count.return_value = 1
        video.evaluate.side_effect = [None, True]
        self.assertEqual(player.media_action("pause"), "YouTube paused.")
        self.assertEqual(video.evaluate.call_args_list[0].args[1], "pause")

    def test_dispatch_does_not_run_backend_on_caller_thread(self):
        import queue

        with patch.object(app, "desktop", queue.Queue()), patch.object(app, "backend") as backend:
            app.submit("Open Finder")
            self.assertEqual(app.desktop.get_nowait(), ("app", "files"))
            backend.open_app.assert_not_called()
        app.interrupt.clear()

    def test_screen_command_does_not_capture_until_worker(self):
        import queue

        with patch.object(app, "tasks", queue.Queue()), patch.object(app, "backend") as backend:
            app.busy.clear()
            app.submit("Look at my screen")
            self.assertEqual(app.tasks.get_nowait(), ("screen", "Look at my screen"))
            backend.screenshot.assert_not_called()
        app.busy.clear()
        app.interrupt.clear()

    def test_portable_app_routing(self):
        for phrase, target in [
            ("Open Calculator", "calculator"), ("Open the calculator", "calculator"),
            ("Open Notepad", "editor"), ("Open TextEdit", "editor"),
            ("Open File Explorer", "files"), ("Open Finder", "files"),
            ("Open Settings", "settings"), ("Open System Settings", "settings"),
            ("Ouvre le Finder", "files"), ("Ouvre les réglages", "settings"),
            ("Ouvre la calculatrice", "calculator"),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(app.route(phrase), ("app", target))


if __name__ == "__main__":
    unittest.main()
