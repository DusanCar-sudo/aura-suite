---
name: aura-video
description: Create, verify, and optionally publish strictly programmatic vertical Shorts (1080x1920, 30 fps) with zero external media dependencies — visuals, motion, captions, music, and SFX all generated in code. Triggered by `/video <topic> | mood: <mood> | duration: <duration>`.
---

# Aura Video — Programmatic Shorts Studio (`/video`)

Turn a short prompt (topic, mood, duration) into a finished, QA-verified **vertical Short (1080×1920, 30 fps, H.264 `yuv420p`, BT.709, AAC 48 kHz stereo, −14 LUFS)** using **zero external media dependencies**:
- Every frame (sky, parallax landscapes, shapes, lighting, particles, kinetic typography, transitions) is rendered deterministically in code.
- Every note of music (pads, chords, arpeggios, bass) and every SFX cue (whooshes, chimes, pulses aligned to cuts) is synthesized mathematically in Python.
- No stock footage, no downloaded MP3s, no API image costs.

## Trigger format

```
/video <topic>. Mood: <mood>. Duration: <seconds>s.
```

Example:
```
/video Interesting things about Serbia. Mood: relaxed. Duration: 30 seconds.
```

Defaults when omitted:
- `mood`: `relaxed` (supported: `relaxed`, `epic`, `happy`, `mysterious`, `sad`, `energetic`)
- `duration`: `30` seconds (clamped 10–60 s; exact frame count = `duration * 30`)
- `aspect`: `9:16` (`1080x1920`)
- `upload`: `false` (never upload or publish unless the user asks!)

## Step 1 — Parse brief & ask only what is missing

Extract `topic`, `mood`, `duration`, and whether the user asked to upload/publish.
Do NOT re-ask what they already provided. If they want to upload to YouTube and `~/.aura/youtube.json` does not exist yet, run the YouTube owner questionnaire:

```bash
python3 ~/.aura/skills/aura-video/scripts/youtube_setup.py setup
```

The questionnaire asks (and stores per-user at `~/.aura/youtube.json` with `0600` permissions — never hardcoded):
1. Google Cloud OAuth `client_id` & `client_secret` (with instructions to enable YouTube Data API v3)
2. Browser OAuth consent & `channels?mine=true` readback to verify exact channel name + ID
3. Default visibility (`private` recommended default, `unlisted`, or `public`)
4. Made-for-kids flag (`false` or `true`)

## Step 2 — Write a deterministic beat sheet (`beats.json`)

Create a project folder under `/mnt/onedata/projects/aura-videos/<YYYY-MM-DD>-<slug>/` (or `~/.aura/videos/<YYYY-MM-DD>-<slug>/` if OneData isn't mounted).
Write `beats.json` with:
- `title`: punchy YouTube title (max 70 chars) + `#Shorts`
- `description`: concise description + relevant hashtags
- `mood`: `relaxed | epic | happy | mysterious | sad | energetic`
- `duration`: integer seconds (e.g. `30`)
- `palette`: optional custom hex colors (`bg_top`, `bg_bot`, `accent`, `accent2`, `ink`, `hill1`, `hill2`)
- `shots`: list of beats covering `0..duration` exactly (cuts every 3–5 s for relaxed, 2–3.5 s for energetic):
  - `start`, `end` (seconds)
  - `eyebrow` (short uppercase label, monospaced)
  - `headline` (max 5 words, bold uppercase)
  - `caption` (max 2 short lines, readable ≥ 44 px inside safe zone)
  - `motif` (`peaks | river | stars | sun | fortress | wave | rings | lantern | horizon`)
  - `sfx` (`chime | whoosh | pulse | bloom | none`)

Honesty rule: every fact on screen must be accurate and verifiable. Never invent statistics, prices, or URLs.

## Step 3 — Render programmatically (zero external media deps)

```bash
python3 ~/.aura/skills/aura-video/scripts/make_short.py \
  --spec <project>/beats.json \
  --out <project>/master.mp4
```

The renderer automatically:
1. Synthesizes stereo 48 kHz music + cut-aligned SFX mathematically from `mood` and `shots`.
2. Normalizes audio to **−14 LUFS integrated**, true peak ≤ −1.5 dBTP via `ffmpeg loudnorm`.
3. Renders every 1080×1920 frame deterministically with smooth cubic easing, parallax scenery, floating particles, scrim plates for readability, and safe-zone discipline (`x 90..990, y 260..1500`).
4. Pipes raw RGBA frames straight into `ffmpeg` (`libx264`, `yuv420p`, `bt709`, `+faststart`, AAC 48 kHz stereo).
5. Runs built-in QA gates: exact resolution, 30 fps, exact frame count, full null decode, loudness check, SHA-256, and writes `<project>/contact_sheet.jpg` + `<project>/qa_report.json`.

## Step 4 — Inspect QA before delivering

- Confirm `qa_report.json` has `"passed": true`.
- Visually inspect `contact_sheet.jpg` if image reading is available (verify safe zones, contrast, zero overlaps, clean typography).
- Report the absolute path to `master.mp4`, duration, mood, SHA-256, and QA summary.

## Step 5 — Upload & publish to YouTube (only when explicitly requested)

```bash
python3 ~/.aura/skills/aura-video/scripts/youtube_setup.py upload \
  --video <project>/master.mp4 \
  --spec <project>/beats.json \
  --privacy private
```

Pass `--privacy public` **only** when the user explicitly asked to publish live.
The uploader verifies `channels?mine=true` matches the configured channel, uses the YouTube Data API v3 resumable upload endpoint, reads back `videos?part=snippet,status,processingDetails` until terminal, saves `upload_receipt.json`, and prints the verified YouTube Shorts URL.
