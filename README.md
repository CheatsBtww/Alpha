# Alpha

**A lightweight, voice-first AI assistant for Windows and macOS.** Say "Hey Alpha, play some riddim on YouTube", hold F5 (Windows) or F6 (macOS) to ask a question, or type a command. Alpha handles common controls on your computer and uses a signed-in Codex CLI for conversation, research and screenshot guidance.

**0.3.4 preview** · Windows x64 · macOS preview (Apple Silicon; Intel best effort) · English and French · [MITNC-1.0 source-available](LICENSE)

## Quick start

### macOS (preview)

Target: macOS 14 or newer, native Apple Silicon (arm64), Python 3.12. Intel (x86_64) is a secondary target, subject to availability of native Python wheels. The port needs real-device validation; CI can verify imports and offline tests, not microphone permissions or desktop interaction.

1. Install native Python 3.12 with Tcl/Tk from [python.org](https://www.python.org/downloads/macos/) or using Homebrew:
   ```bash
   brew install python@3.12 python-tk@3.12
   ```
   Add the installation's bin directory to PATH if needed (check `python3.12 -V`). If SoundDevice cannot load PortAudio, install it with `brew install portaudio`.
2. From the repository directory, run:
   ```bash
   bash setup_mac.sh
   ```
   This creates a native virtual environment, installs dependencies and Chromium, and verifies the pinned browser extension. It does not install Homebrew or run as root. Default TTS uses existing macOS voices, so Kokoro weights are not required.
3. For AI features, install [Codex CLI](https://developers.openai.com/codex/cli/) (e.g. `brew install --cask codex` if available) and run `codex login`, then `codex login status`. Ensure your account can access the configured models. Install Google Chrome for ordinary Chrome commands; page reading can fall back to the bundled Chromium.
4. Launch with:
   ```bash
   bash launch_mac.sh
   ```
   Approve Microphone permission for the launching Terminal/Python app and wait for Ready. First start downloads the local Whisper model. Restart Alpha after changing permissions.

**macOS permissions:** Under System Settings > Privacy & Security, enable Microphone to listen. Screen Recording (called Screen & System Audio Recording on some versions) is needed only for an explicitly requested screenshot; permission is requested when you first use it. Automation may be required to close a Chrome window or control an already running Music/Spotify app. Global push-to-talk is optional and requires Input Monitoring; it only polls the configured function key and is off by default. Allow only the launching app, do not disable system security or run as root. Restart after granting permission.

**Local push-to-talk:** Hold F6 (or Fn+F6 if the keyboard uses system controls) while Alpha is focused, or hold the Talk button. Wake-word listening continues when the window is minimized. To opt into global push-to-talk: `ALPHA_GLOBAL_PTT=1 bash launch_mac.sh`. Set `ALPHA_PTT_KEY=F8` or another F1–F12 key if needed.

**Native voices:** Alpha selects an installed French or English system voice. List voices with `say -v '?'` and configure overrides via the variables below. If you want Kokoro French speech instead, run `ALPHA_MAC_KOKORO=1 bash setup_mac.sh`, then `ALPHA_MAC_KOKORO=1 bash launch_mac.sh` (optional ONNX dependency and checksum-verified weights).

### Windows

1. Install 64-bit [Python 3.12](https://www.python.org/downloads/windows/) with the Windows launcher and Tcl/Tk. Check with `py -3.12 -V`.
2. Extract the release ZIP to a writable folder. Run **Setup.cmd** once. It creates a local Python environment and installs the dependencies.
3. For AI features, install [Codex CLI](https://developers.openai.com/codex/cli/), make sure `codex.exe` is on PATH and run `codex login`. Verify with `codex login status`. Your account must have access to the configured models. For music and page reading, install Google Chrome.
4. Run **Launch.cmd**. The first voice startup downloads the Whisper base model into your user cache. Wait for **Ready** and the microphone name. The app starts listening automatically. Use headphones to reduce feedback.

Try **"Hey Alpha, volume up"** first. This tests the microphone and command routing without a cloud request. For a text-only check, type **Open calculator**. Minimize Alpha to leave it running. Close the window to quit. It does not register itself at Windows startup.

## English and French

Speak either language after "Hey Alpha" or use push-to-talk. Try "Baisse le volume", "Mets du riddim sur YouTube", "Mets la qualité en 144p", "Regarde mon écran" or "Quel temps fait-il à Paris ?". Follow-ups work in both languages. The interface and status messages remain English. Use multilingual Whisper base. Windows uses Kokoro for French and system speech for English; macOS uses native local speech in both languages by default.

## Using Alpha

| Say or type | What happens |
| --- | --- |
| Volume up / volume down / toggle mute | Changes output volume or mute state (Windows media keys or macOS system volume) |
| Can you pause the video? / resume the music | Controls Alpha’s YouTube video; otherwise Windows media keys or a single running Music/Spotify player on macOS |
| Next track / previous track | Advances/rewinds Alpha’s YouTube queue; otherwise requests system/player action |
| Open Chrome / open YouTube | Opens a Chrome window or tab |
| Play some riddim on YouTube | Searches YouTube and tries the first video, falling back to results |
| Lower the quality of the video to 144 / set video quality to 720p | Selects an available resolution in the Alpha YouTube tab and checks the result |
| Can you change it? | Loads the next distinct result in the same Alpha music tab within ten minutes of playback |
| Can you please close the browser? | Requests a normal close of one visible Chrome window, including its tabs |
| Open Notepad / open Settings / open File Explorer | Launches Notepad/TextEdit, Settings/System Settings or Explorer/Finder depending on OS |
| Find the current Python release and give me the source | Asks the chat model with live search available |
| Read example.com and summarize it | Reads a public HTTPS homepage in a separate headless browser and sends a text snapshot to chat |
| Look at my screen and tell me where to click | Sends one primary-display screenshot for guidance |

**Hands-free.** Speak the wake phrase and command together, or say "Hey Alpha" alone and start a command within seven seconds. When an answer contains a question or a recognized request for clarification, Alpha opens a 12-second window for one reply without a wake phrase. Another question opens another window.

**YouTube.** Music plays in a separate temporary Playwright Chromium session with [uBlock Origin Lite](https://github.com/uBlockOrigin/uBOL-home) enabled. Run Setup.cmd or bash setup_mac.sh again when upgrading. Setup downloads Chromium and a checksum-verified extension build. Filtering cannot guarantee ad-free playback. It does not inherit your signed-in profile. "Play another music", "change it" and "next track" advance through the results. "Previous track" goes back. A new search replaces the current queue. Outside this context, Windows uses media keys and macOS targets a single running Music/Spotify player. Other players are not automatically controlled on macOS.

**Push to talk.** Hold F5 on Windows or F6 on macOS (configurable) while speaking and release to submit; the Talk button works in both. Push-to-talk interrupts spoken replies. Pause mic stops microphone capture. Mute replies keeps text answers. Clear chat clears the visible log and queues a conversation reset.

## How it works

1. SoundDevice captures the default input. Silero voice activity detection identifies speech. Faster Whisper transcribes it locally on CPU. Alpha checks the transcript for the wake phrase.
2. The command router handles known actions directly. Model replies are displayed and spoken using the selected local speech backend. They are never parsed as shell commands.
3. General questions use a persistent ephemeral Codex app-server thread. A CLI fallback maintains up to three recent fallback exchanges. Vision uses a separate one-shot request. The screen model does not share the chat thread.
4. Homepage reading uses Python Playwright and installed Chrome or bundled Chromium. It requests same-host HTTPS documents and stylesheets with page scripts disabled. It passes up to 9,000 characters of accessibility text to chat. If reading fails, Alpha asks the model instead.

### Configuration

Optional environment variables are read at launch. No API key belongs in the repository.

| Variable | Default | Purpose |
| --- | --- | --- |
| ALPHA_WHISPER | base | Faster Whisper model name or local model directory |
| ALPHA_CHAT_MODEL | gpt-6-luna | Codex text model available to your account |
| ALPHA_VISION_MODEL | gpt-6.1-terra | Codex model that accepts images |
| ALPHA_CHROME | Auto-detect | Full path to Chrome executable |
| ALPHA_CODEX | Auto-detect | Codex executable override |
| ALPHA_MIC_DEVICE | Default input | Device index or name substring (list with `python -m sounddevice`) |
| ALPHA_PTT_KEY | F5 (Windows), F6 (macOS) | F1–F12 shortcut |
| ALPHA_GLOBAL_PTT | 1 (Windows), 0 (macOS) | Opt into global shortcut |
| ALPHA_MAC_VOICE_EN / ALPHA_MAC_VOICE_FR | Auto-select | Installed macOS voice names |
| ALPHA_MAC_KOKORO | 0 | Opt into Kokoro French speech on macOS |

For example, run these in PowerShell from the project root to try a smaller speech model for one session.

```powershell
$env:ALPHA_WHISPER = "tiny.en"
.\Launch.cmd
```

## Privacy and limitations

- While listening, Alpha transcribes nearby speech locally to detect the wake phrase. Audio is processed in memory. Voices from speakers or other people may activate it. There is no speaker verification. Closing Chrome requires no second confirmation.
- Unmatched commands and follow-ups go to Codex. Account usage limits, provider policies and local CLI settings apply. The app-server inherits local Codex configuration. Review enabled integrations before use. Clear chat does not erase provider records.
- "Look at my screen", "check my screen" and "screen help" trigger a screenshot. Hide sensitive material first. Alpha writes a temporary PNG for the CLI request. It does not stream video or click on your behalf.
- YouTube receives search terms. Chrome may record history. Page reading uses a separate browser session. Use trusted public domains only. Redirects, dynamic pages, logins and autoplay restrictions can prevent results.
- Windows system media keys still use a toggle; Alpha’s YouTube tab and supported macOS applications request explicit pause/resume. macOS cannot reliably control arbitrary external browsers or media apps; commands report unsupported/ambiguous targets instead of sending keystrokes to unrelated applications. Only one AI or music lookup runs at once. Recognition switches between English and French. Short phrases can be ambiguous. Voice clips are limited to about 24 seconds.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No Ready message | Check first-run network access, default recording device and OS microphone permissions |
| Wrong microphone | Change the default input or set ALPHA_MIC_DEVICE and restart Alpha |
| Commands work but chat fails | Run `where.exe codex.exe` (Windows) or `command -v codex` (macOS), and `codex login status`, then verify model access |
| No spoken response | Check Mute replies, audio output and installed local voices |
| Browser launch fails | Set ALPHA_CHROME to your Chrome executable and restart |
| Function key changes hardware controls | Hold Fn or choose a different key; use the Talk button |
| macOS screen capture denied | Grant Screen Recording to Terminal/Python, restart, and repeat explicit screen request |
| macOS window/media action denied | Check Automation permission; unsupported external players are not controlled |
| macOS global shortcut unavailable | Enable Input Monitoring for the launching app and restart, or keep the local shortcut |

## Project map

| Path | Responsibility |
| --- | --- |
| alpha/__main__.py | UI, microphone loop, routing, speech and fallback requests |
| alpha/config.py | Model and browser configuration |
| alpha/platforms/ | Native macOS and Windows backends |
| alpha/controls.py | Windows window selection and close request |
| alpha/browser.py | Headless homepage reading |
| alpha/session.py | Codex app-server lifecycle and conversation |
| tests/ | Offline regression tests |
| .github/workflows/ | Windows and macOS CI |

## Roadmap

The preview includes local speech recognition, media and app controls, follow-up listening, chat, research and on-demand visual guidance. The following work is planned, with no release dates yet.

- **Next:** configurable push-to-talk and audio devices, better wake detection, explicit pause/resume state and stronger follow-up context across local commands.
- **Desktop control:** accessibility-tree inspection, action previews and confirmation before sensitive clicks or changes.
- **Background operation:** system tray, opt-in startup, cancellation and a visible microphone indicator.
- **Portability:** local model providers, more languages and a packaged Windows installer.

## Contributing

From the root after setup, run `.venv\Scripts\python.exe -m unittest discover -s tests -v` (Windows) or `.venv/bin/python -m unittest discover -s tests -v` (macOS). Tests cover routing, wake phrases, follow-ups, music context and private-address rejection. They do not need live microphone input or a Codex account.

Include a failing phrase and expected behavior with routing fixes. Use synthetic examples. Keep recordings, screenshots, credentials, local paths and model weights out of commits. Report security issues privately to the maintainer.

## macOS manual acceptance checklist

- [ ] Native Python/architecture, installation, and Tk window launches without Win32 errors.
- [ ] Typed Calculator, Finder, TextEdit, System Settings, Chrome, volume and mute commands work.
- [ ] Microphone: grant permission, say Hey Alpha in French and English; test Pause mic, F6/Talk release and optional global shortcut.
- [ ] Ask Codex a question, verify chat continuity, CLI fallback, bilingual speech, mute and interruption.
- [ ] Request screen help; verify denial is handled safely, then grant permission and retry with non-sensitive contents.
- [ ] Play YouTube, pause/resume, next/previous, quality change; close one Chrome window (do not quit unrelated windows).
- [ ] With a single already-running Music or Spotify app, test external media actions. Verify ambiguous/unsupported player handling.
- [ ] Close Alpha and verify audio capture and conversation/browser processes stop.
- [ ] Run Windows tests and confirm Windows launch and desktop operations on a real PC.

These hardware-dependent checks are not equivalent to CI. Do not mark the port fully validated until they have been run.

## License

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE), adapted from [the-shop/mitnc](https://github.com/the-shop/mitnc). The license excludes Anthropic and other parties and uses defined in its terms. Read it before using, redistributing or contributing. Alpha is source-available under this license. Third-party software, services and model weights retain their own terms.
