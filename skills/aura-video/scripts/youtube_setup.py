#!/usr/bin/env python3
"""
Aura Video — YouTube Owner Questionnaire, OAuth2 Setup & Resumable Uploader
Zero hardcoded credentials or channel IDs. Stores per-user config in ~/.aura/youtube.json (0600).
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

CONFIG_PATH = Path.home() / ".aura" / "youtube.json"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl"


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise SystemExit(
            f"YouTube is not configured yet ({CONFIG_PATH} missing).\n"
            "Run: python3 ~/.aura/skills/aura-video/scripts/youtube_setup.py setup"
        )
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    try:
        os.chmod(CONFIG_PATH, 0o600)
    except OSError:
        pass


def api_json(url: str, access_token: str, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Authorization": f"Bearer {access_token}"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def refresh_access_token(cfg: dict[str, Any]) -> str:
    if cfg.get("access_token") and cfg.get("expires_at", 0) > time.time() + 90:
        return cfg["access_token"]
    payload = urllib.parse.urlencode({
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "refresh_token": cfg["refresh_token"],
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        tok = json.loads(resp.read().decode("utf-8"))
    cfg["access_token"] = tok["access_token"]
    cfg["expires_at"] = time.time() + int(tok.get("expires_in", 3500))
    save_config(cfg)
    return cfg["access_token"]


def cmd_setup() -> int:
    print("")
    print("=== Aura Video — YouTube Access Questionnaire ===")
    print("Your credentials stay strictly local in:", CONFIG_PATH)
    print("")
    print("How to get free Google OAuth credentials (one-time):")
    print("  1. Open https://console.cloud.google.com/apis/library/youtube.googleapis.com")
    print("  2. Enable 'YouTube Data API v3' in your project.")
    print("  3. Go to Credentials -> Create Credentials -> OAuth client ID -> Desktop app.")
    print("  4. Paste the Client ID and Client Secret below.")
    print("")

    client_id = input("Google OAuth Client ID: ").strip()
    client_secret = input("Google OAuth Client Secret: ").strip()
    if not client_id or not client_secret:
        print("Cancelled: client_id and client_secret are required.")
        return 1

    privacy = (input("Default visibility [private / unlisted / public] (default: private): ").strip().lower() or "private")
    if privacy not in ("private", "unlisted", "public"):
        privacy = "private"
    kids_raw = (input("Are your Shorts Made for Kids? [y/N]: ").strip().lower() or "n")
    made_for_kids = kids_raw.startswith("y")

    state = secrets.token_urlsafe(16)
    auth_code: dict[str, str] = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("state", [""])[0] == state and "code" in qs:
                auth_code["code"] = qs["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<h2>Aura Video connected to YouTube. You can close this tab.</h2>")
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing code or state mismatch.")

        def log_message(self, format: str, *args: Any) -> None:
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}"
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    })

    print("\nOpening browser for Google OAuth consent...")
    print("If it does not open automatically, visit:\n", auth_url)
    try:
        webbrowser.open(auth_url)
    except Exception:
        pass

    server.handle_request()
    server.server_close()
    if "code" not in auth_code:
        print("Failed: no OAuth authorization code received.")
        return 1

    payload = urllib.parse.urlencode({
        "code": auth_code["code"],
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        tok = json.loads(resp.read().decode("utf-8"))

    access_token = tok["access_token"]
    ch = api_json("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", access_token)
    items = ch.get("items", [])
    if not items:
        print("Connected, but no YouTube channel found on this account.")
        return 1
    channel_id = items[0]["id"]
    channel_title = items[0]["snippet"]["title"]

    cfg = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": tok["refresh_token"],
        "access_token": access_token,
        "expires_at": time.time() + int(tok.get("expires_in", 3500)),
        "channel_id": channel_id,
        "channel_title": channel_title,
        "default_privacy": privacy,
        "made_for_kids": made_for_kids,
    }
    save_config(cfg)
    print(f"\nConnected to YouTube channel: {channel_title} ({channel_id})")
    print(f"Default visibility: {privacy} | Made for kids: {made_for_kids}")
    print(f"Saved securely to {CONFIG_PATH} (0600)")
    return 0


def cmd_status() -> int:
    if not CONFIG_PATH.exists():
        print("NOT_CONFIGURED")
        return 1
    cfg = load_config()
    print(json.dumps({
        "configured": True,
        "channel_title": cfg.get("channel_title"),
        "channel_id": cfg.get("channel_id"),
        "default_privacy": cfg.get("default_privacy"),
        "made_for_kids": cfg.get("made_for_kids"),
    }, indent=2))
    return 0


def cmd_upload(video_path: Path, spec_path: Path, privacy: str | None) -> int:
    cfg = load_config()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    token = refresh_access_token(cfg)

    # Confirm channel identity matches configured stable ID
    ch = api_json("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", token)
    item = ch["items"][0]
    if item["id"] != cfg.get("channel_id"):
        raise SystemExit(f"Channel mismatch: expected {cfg.get('channel_id')}, got {item['id']}")

    target_privacy = privacy or cfg.get("default_privacy", "private")
    title = spec.get("title", "Aura Short #Shorts")[:100]
    description = spec.get("description", "Created programmatically with Aura Video. #Shorts")
    tags = spec.get("tags", ["Shorts", "Aura"])

    video_bytes = video_path.read_bytes()
    metadata = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": str(spec.get("category_id", "22")),
        },
        "status": {
            "privacyStatus": target_privacy,
            "selfDeclaredMadeForKids": bool(cfg.get("made_for_kids", False)),
        },
    }

    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(metadata).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(len(video_bytes)),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(init_req, timeout=30) as resp:
        upload_url = resp.headers.get("Location")
    if not upload_url:
        raise SystemExit("Resumable upload session did not return a Location header.")

    put_req = urllib.request.Request(
        upload_url,
        data=video_bytes,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Length": str(len(video_bytes)),
            "Content-Type": "video/mp4",
        },
        method="PUT",
    )
    with urllib.request.urlopen(put_req, timeout=180) as resp:
        uploaded = json.loads(resp.read().decode("utf-8"))

    video_id = uploaded["id"]
    # Owner readback verification
    readback = {}
    for delay in (3, 10, 20):
        time.sleep(delay)
        rb = api_json(
            f"https://www.googleapis.com/youtube/v3/videos?part=snippet,status,processingDetails&id={video_id}",
            token,
        )
        if rb.get("items"):
            readback = rb["items"][0]
            if readback.get("status", {}).get("uploadStatus") in ("processed", "failed", "rejected"):
                break

    receipt = {
        "video_id": video_id,
        "url": f"https://www.youtube.com/shorts/{video_id}",
        "channel_id": item["id"],
        "channel_title": item["snippet"]["title"],
        "title": readback.get("snippet", {}).get("title", title),
        "privacy": readback.get("status", {}).get("privacyStatus", target_privacy),
        "upload_status": readback.get("status", {}).get("uploadStatus"),
        "processing_status": readback.get("processingDetails", {}).get("processingStatus"),
    }
    receipt_path = video_path.parent / "upload_receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Aura Video YouTube setup & uploader")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="Run interactive YouTube access questionnaire")
    sub.add_parser("status", help="Check whether YouTube is configured")
    up = sub.add_parser("upload", help="Upload a verified Short MP4 to YouTube")
    up.add_argument("--video", required=True)
    up.add_argument("--spec", required=True)
    up.add_argument("--privacy", choices=["private", "unlisted", "public"], default=None)
    args = ap.parse_args()

    if args.cmd == "setup":
        return cmd_setup()
    if args.cmd == "status":
        return cmd_status()
    return cmd_upload(Path(args.video).resolve(), Path(args.spec).resolve(), args.privacy)


if __name__ == "__main__":
    raise SystemExit(main())
