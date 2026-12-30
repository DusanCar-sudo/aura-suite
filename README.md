# Aura Suite — Modular Windows Installer & `/video` Skill

One-shot per-user Windows x64 installer (NSIS 3) for the Aura ecosystem, built from clean GitHub clones with **zero hardcoded API keys or personal configuration**.

## Included components (all selectable)

- **Core Runtime & API Setup** — portable Node.js 22.14.0 (`win-x64`), `aura-setup`, `FREE-API-KEYS.txt`, and `aura-install-addon` (for dropping in future `.zip`/`.exe` add-on bundles)
- **Aura CLI & Web Client** — `DusanCar-sudo/aura-code` (`aura`, `webaura`, `aura-codex-bridge`, prebuilt `win32-x64` `node-pty`)
- **Aura OP One** — `DusanCar-sudo/aura-op-one` (`opone`)
- **Aura Harness Desktop** — `DusanCar-sudo/aura-harness` (`aura-harness.exe`, with Steer / Queue / Stop run controls and Windows DACL credential protection)
- **AURA APIS** — `DusanCar-sudo/aura-apis` (`aura-apis.exe`, with embedded Aura Harness)
- **Aura Voice & Dictation** — bundled `ffmpeg.exe`, `aura-dictate` (DirectShow mic + Groq/OpenAI/ElevenLabs STT + clipboard/paste + offline SAPI TTS), `aura-voice-business` (`:7440`), `aura-voice`, and `aura-mic`
- **Aura Video (`/video` skill)** — strictly programmatic vertical Shorts generator (`1080×1920 @ 30 fps`, zero external media dependencies) in [`skills/aura-video/`](skills/aura-video/)

## Free API keys (first-run onboarding)

Run `aura-setup` (or the Start Menu shortcut **Aura Suite API Setup**) to store your own keys locally at `%USERPROFILE%\.aura\.env`:

- **OpenRouter** (free models): https://openrouter.ai/keys (`OPENROUTER_API_KEY`)
- **Kilo Code** (free coding tier): https://app.kilocode.ai (`KILOCODE_API_KEY`)
- **NVIDIA NIM** (free credits): https://build.nvidia.com (`NVIDIA_API_KEY`)
- **Groq** (optional fast Whisper STT): https://console.groq.com/keys (`GROQ_API_KEY`)

## Repository layout

- `nsis/AuraSuite.nsi` — NSIS 3 installer script (per-user install, safe `PATH` updates, Start Menu + optional Desktop shortcuts, clean uninstaller)
- `scripts/aura-setup.ps1` — interactive per-user API key wizard
- `scripts/aura-dictate-win.ps1` — Windows DirectShow dictation & offline SAPI TTS helper
- `scripts/aura-install-addon.ps1` — modular add-on bundle loader
- `scripts/FREE-API-KEYS.txt` — quick-start guide bundled into the installer
- `skills/aura-video/` — `/video` programmatic Shorts skill (`SKILL.md`, `make_short.py`, `youtube_setup.py`)
- `WINDOWS-TEST-CHECKLIST.md` — real-Windows verification checklist

## Build from Linux

Requires `git`, `node`, `rustc` (`x86_64-pc-windows-gnu`), `x86_64-w64-mingw32-gcc`, `makensis` (NSIS 3), `unzip`, and `curl`.

1. Clone the upstream repos into `src/`.
2. Cross-compile `aura-harness` and `aura-apis` for `x86_64-pc-windows-gnu`.
3. Build JS apps (`npm ci && npm run build`) and stage production deps + portable Node 22 win-x64 + `ffmpeg.exe` into `stage/`.
4. Run `makensis -V2 nsis/AuraSuite.nsi` to produce `dist/AuraSuite-1.0.0-Windows-x64-Setup.exe`.
