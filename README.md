# Alpha

**A lightweight, voice-first AI assistant for Windows.** Say "Hey Alpha, play some riddim on YouTube", hold F5 to ask a question, or type a command. Alpha handles common controls on your PC and uses a signed-in Codex CLI for conversation, research and screenshot guidance.

**0.3.4 preview** · Windows x64 · English and French · [MITNC-1.0 source-available](LICENSE)

## Quick start

1. Install 64-bit [Python 3.12](https://www.python.org/downloads/windows/) with the Windows launcher and Tcl/Tk. Check with `py -3.12 -V`.
2. Extract the release ZIP to a writable folder. Run **Setup.cmd** once. It creates a local Python environment and installs the dependencies.
3. For AI features, install [Codex CLI](https://developers.openai.com/codex/cli/), make sure `codex.exe` is on PATH and run `codex login`. Verify with `codex login status`. Your account must have access to the configured models. For music and page reading, install Google Chrome.
4. Run **Launch.cmd**. The first voice startup downloads the Whisper base model into your user cache. Wait for **Ready** and the microphone name. The app starts listening automatically. Use headphones to reduce feedback.

Try **"Hey Alpha, volume up"** first. This tests the microphone and command routing without a cloud request. For a text-only check, type **Open calculator**. Minimize Alpha to leave it running. Close the window to quit. It does not register itself at Windows startup.

## English and French

Speak either language after "Hey Alpha" or hold F5. Try "Baisse le volume", "Mets du riddim sur YouTube", "Mets la qualité en 144p", "Regarde mon écran" or "Quel temps fait-il à Paris ?". Follow-ups work in both languages. The interface and status messages remain English. Use multilingual Whisper base. Setup downloads Kokoro voice files for local French speech. English replies use Windows speech synthesis.

## Using Alpha

| Say or type | What happens |
| --- | --- |
| Volume up / volume down / toggle mute | Sends Windows audio keys |
| Can you pause the video? / resume the music | Toggles the active Windows media session |
| Next track / previous track | Sends the corresponding media key |
| Open Chrome / open YouTube | Opens a Chrome window or tab |
| Play some riddim on YouTube | Searches YouTube and tries the first video, falling back to results |
| Lower the quality of the video to 144 / set video quality to 720p | Selects an available resolution in the Alpha YouTube tab and checks the result |
| Can you change it? | Loads the next distinct result in the same Alpha music tab within ten minutes of playback |
| Can you please close the browser? | Requests a normal close of one visible Chrome window, including its tabs |
| Open Notepad / open Settings / open File Explorer | Launches the named Windows app |
| Find the current Python release and give me the source | Asks the chat model with live search available |
| Read example.com and summarize it | Reads a public HTTPS homepage in a separate headless browser and sends a text snapshot to chat |
| Look at my screen and tell me where to click | Sends one primary-display screenshot for guidance |

**Hands-free.** Speak the wake phrase and command together, or say "Hey Alpha" alone and start a command within seven seconds. When an answer contains a question or a recognized request for clarification, Alpha opens a 12-second window for one reply without a wake phrase. Another question opens another window.

**YouTube.** Music plays in a separate temporary Playwright Chromium session with [uBlock Origin Lite](https://github.com/uBlockOrigin/uBOL-home) enabled. Run Setup.cmd again when upgrading. Setup downloads Chromium and a checksum-verified extension build. Filtering cannot guarantee ad-free playback. It does not inherit your signed-in profile. "Play another music", "change it" and "next track" advance through the results. "Previous track" goes back. A new search replaces the current queue. Outside this context, next/previous track use Windows media keys.

**Push to talk.** Hold F5 while speaking and release to submit. F5 interrupts spoken replies and can also reach the active app. Pause mic stops microphone capture. Mute replies keeps text answers. Clear chat clears the visible log and queues a conversation reset.

## How it works

1. SoundDevice captures the default input. Silero voice activity detection identifies speech. Faster Whisper transcribes it locally on CPU. Alpha checks the transcript for the wake phrase.
2. The command router handles known actions directly. Model replies are displayed and spoken using Windows speech synthesis. They are never parsed as shell commands.
3. General questions use a persistent ephemeral Codex app-server thread. A CLI fallback maintains up to three recent fallback exchanges. Vision uses a separate one-shot request. The screen model does not share the chat thread.
4. Homepage reading uses Python Playwright and installed Chrome. It requests same-host HTTPS documents and stylesheets with page scripts disabled. It passes up to 9,000 characters of accessibility text to chat. If reading fails, Alpha asks the model instead.

### Configuration

Optional environment variables are read at launch. No API key belongs in the repository.

| Variable | Default | Purpose |
| --- | --- | --- |
| ALPHA_WHISPER | base | Faster Whisper model name or local model directory |
| ALPHA_CHAT_MODEL | gpt-6-luna | Codex text model available to your account |
| ALPHA_VISION_MODEL | gpt-6.1-terra | Codex model that accepts images |
| ALPHA_CHROME | Auto-detect | Full path to chrome.exe |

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
- Pause and resume use the same toggle. A different player may receive the command. Only one AI or music lookup runs at once. Recognition switches between English and French. Short phrases can be ambiguous. Voice clips are limited to about 24 seconds.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No Ready message | Check first-run network access, default recording device and Windows microphone permissions for desktop apps |
| Wrong microphone | Change the Windows default input and restart Alpha |
| Commands work but chat fails | Run `where.exe codex.exe` and `codex login status`, then verify model access |
| No spoken response | Check Mute replies, Windows audio output and Windows PowerShell speech synthesis |
| Browser launch fails | Set ALPHA_CHROME to your Chrome executable and restart |
| F5 refreshes the current page | Use hands-free activation or type in Alpha |

## Project map

| Path | Responsibility |
| --- | --- |
| alpha/__main__.py | UI, microphone loop, routing, speech and fallback requests |
| alpha/config.py | Model and browser configuration |
| alpha/controls.py | Windows window selection and close request |
| alpha/browser.py | Headless homepage reading |
| alpha/session.py | Codex app-server lifecycle and conversation |
| tests/ | Offline regression tests |
| .github/workflows/ | Windows CI |

## Roadmap

The preview includes local speech recognition, media and app controls, follow-up listening, chat, research and on-demand visual guidance. The following work is planned, with no release dates yet.

- **Next:** configurable push-to-talk and audio devices, better wake detection, explicit pause/resume state and stronger follow-up context across local commands.
- **Desktop control:** accessibility-tree inspection, action previews and confirmation before sensitive clicks or changes.
- **Background operation:** system tray, opt-in startup, cancellation and a visible microphone indicator.
- **Portability:** local model providers, more languages and a packaged Windows installer.

## Contributing

Run `.venv\Scripts\python.exe -m unittest discover -s tests -v` from the root after setup. Tests cover routing, wake phrases, follow-ups, music context and private-address rejection. They do not need live microphone input or a Codex account.

Include a failing phrase and expected behavior with routing fixes. Use synthetic examples. Keep recordings, screenshots, credentials, local paths and model weights out of commits. Report security issues privately to the maintainer.

## License

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE), adapted from [the-shop/mitnc](https://github.com/the-shop/mitnc). The license excludes Anthropic and other parties and uses defined in its terms. Read it before using, redistributing or contributing. Alpha is source-available under this license. Third-party software, services and model weights retain their own terms.
