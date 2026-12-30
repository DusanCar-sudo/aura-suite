# Aura Suite 1.0.0 — Windows Test Checklist

Built clean on Linux from fresh GitHub clones with zero personal config or API keys.
Cross-compiled Rust desktop apps use `x86_64-pc-windows-gnu`; Node/JS apps use bundled portable Node.js 22.14.0 (`win-x64`).

## Included components (all selectable in the installer)

- **Core Runtime & API Setup** — Node 22.14.0 (`win-x64`), `aura-setup`, `FREE-API-KEYS.txt`, `aura-install-addon`
- **Aura CLI & Web Client** — `DusanCar-sudo/aura-code` (`aura`, `webaura`, `aura-codex-bridge`, prebuilt `win32-x64` `node-pty`)
- **Aura OP One Client** — `DusanCar-sudo/aura-op-one` (`opone`)
- **Aura Harness Desktop** — `DusanCar-sudo/aura-harness` v0.8.0 (`aura-harness.exe`)
- **AURA APIS Terminal Workspace** — `DusanCar-sudo/aura-apis` v0.3.0 (`aura-apis.exe`, built with embedded Aura Harness)
- **Aura Voice & Dictation** — bundled `ffmpeg.exe`, `aura-dictate` (Windows DirectShow + Groq/OpenAI/ElevenLabs STT + clipboard/paste + offline SAPI TTS), `aura-voice-business` (:7440 portal), `aura-voice`, `aura-mic`

## Free API keys (shown in installer & `FREE-API-KEYS.txt`)

- OpenRouter: https://openrouter.ai/keys (`OPENROUTER_API_KEY`)
- Kilo Code: https://app.kilocode.ai (`KILOCODE_API_KEY`)
- NVIDIA NIM: https://build.nvidia.com (`NVIDIA_API_KEY`)
- Optional fast Whisper STT: https://console.groq.com/keys (`GROQ_API_KEY`)

## Verify on real Windows

1. Check SHA-256 against `SHA256SUMS.txt`.
2. Run `AuraSuite-1.0.0-Windows-x64-Setup.exe` (no admin required; unsigned build so SmartScreen may show "More info -> Run anyway").
3. Confirm Start Menu folder `Aura Suite` has all shortcuts and `aura-setup` opens cleanly.
4. Open a **new** terminal and verify:
   - `aura --version`
   - `opone --help`
   - `aura-dictate -ListMics`
   - `aura-dictate -Speak "Aura Suite installed"`
5. Launch **Aura Harness** from Start Menu — confirm window renders cleanly (not blank/crash).
6. Launch **AURA APIS** from Start Menu — confirm DX12/wgpu window renders and terminal pane opens.
7. Run `webaura` and `aura-voice-business` and confirm their browser UIs load.
8. Test `aura-dictate` with a microphone and a Groq/OpenAI/ElevenLabs key.
9. Test uninstall via Settings -> Apps (confirm install folder & Start Menu shortcuts are removed).

## Future add-on bundles

Drop future `.zip` or `.exe` Aura bundles (for example ZEROFRAME or additional tools) with:

    aura-install-addon -PackagePath C:\path\to\bundle.zip -Name my-addon
