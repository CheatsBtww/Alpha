"""Small desktop boundary shared by the UI and command dispatcher."""

import subprocess as sp


class DesktopBackend:
    global_default = False
    default_ptt = "F6"
    font = "TkDefaultFont"
    microphone_help = "Check your default recording device and microphone permissions."

    def setup_gui(self):
        pass

    def open_app(self, app):
        raise RuntimeError("Application launching is not supported on this OS.")

    def open_url(self, url, chrome):
        raise RuntimeError("Browser launching is not supported on this OS.")

    def close_window(self):
        raise RuntimeError("Window control is not supported on this OS.")

    def media_key(self, action):
        raise RuntimeError("System media control is not supported on this OS.")

    def prepare_global_ptt(self, key):
        return "Global push-to-talk unavailable; use the Alpha window or wake phrase."

    def global_ptt_held(self, key):
        return False

    def beep(self):
        pass

    def speak(self, speech, is_french, interrupt, quiet):
        raise RuntimeError("System speech is not supported on this OS.")

    def screenshot(self):
        from PIL import ImageGrab

        return ImageGrab.grab()


def run_checked(args, timeout=10):
    """Run fixed executable/argument lists; never interpolate commands into a shell."""
    result = sp.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{args[0]} exited with {result.returncode}")
    return result.stdout.strip()


def speak_process(args, data, interrupt, quiet, **kwargs):
    """Write bounded text, observe cancellation, and reap the speech process."""
    if interrupt.is_set() or quiet.is_set():
        return
    proc = sp.Popen(args, stdin=sp.PIPE, **kwargs)
    try:
        try:
            proc.stdin.write(data)
            proc.stdin.close()
        except BrokenPipeError:
            pass
        while proc.poll() is None:
            if interrupt.wait(0.05) or quiet.is_set():
                proc.terminate()
                break
        try:
            code = proc.wait(timeout=2)
        except sp.TimeoutExpired:
            proc.kill()
            code = proc.wait()
        if code and not (interrupt.is_set() or quiet.is_set()):
            raise RuntimeError(f"Speech process exited with {code}")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if not proc.stdin.closed:
            proc.stdin.close()
