#!/usr/bin/env python3
"""Make a one-minute radio episode with Pollinations.

Three billable requests: one text plan, one cover image, one spoken segment.
Stdlib only. The key is read from POLLINATIONS_API_KEY or --key.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://gen.pollinations.ai"
DEFAULT_TEXT = "openai/gpt-5.4-nano"
DEFAULT_IMAGE = "tongyi-mai/z-image-turbo"
DEFAULT_AUDIO = "openai/tts-1"
DEFAULT_VOICE = "nova"


def die(message: str, code: int = 1) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(code)


def request(url: str, key: str, *, data: dict | None = None, accept: str = "*/*") -> bytes:
    body = None
    headers = {"Authorization": f"Bearer {key}", "Accept": accept}
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        die(f"HTTP {exc.code} from {url.split('?')[0]}: {detail}")
    except urllib.error.URLError as exc:
        die(f"network error talking to {url.split('?')[0]}: {exc.reason}")
    return b""


def extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    while start != -1:
        try:
            value, _ = json.JSONDecoder().raw_decode(text[start:])
            if isinstance(value, dict):
                return value
        except json.JSONDecodeError:
            pass
        start = text.find("{", start + 1)
    die("the text model did not return a JSON object")


def plan_episode(theme: str, mood: str, language: str, seconds: int, key: str, model: str) -> dict:
    prompt = f"""You are a radio producer writing a {seconds}-second episode.

Theme: {theme}
Mood and direction: {mood or "choose one and keep it coherent"}
Language: {language}

Return one JSON object and nothing else, with exactly these keys:
- "title": short episode title, no quotes around it
- "station_id": one line, at most 12 words, spoken at the top
- "host_script": what the host says aloud, {max(90, seconds * 2 - 30)}-{seconds * 2 + 20} words, no stage directions, no markdown, no emoji, no sound-effect cues
- "cover_prompt": a literal visual prompt for an image model, no lettering, no logos, no collage, 25-60 words

Make the writing specific: one place, one hour, one concrete detail. Avoid generic
radio voice, slogans and rhetorical questions. End on an image, not a moral.
"""
    raw = request(
        f"{BASE}/v1/chat/completions",
        key,
        data={
            "model": model,
            "messages": [
                {"role": "system", "content": "You write tight radio scripts. Reply with JSON only."},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.8,
        },
        accept="application/json",
    )
    payload = json.loads(raw)
    if "error" in payload:
        die(f"text model error: {payload['error'].get('message', payload['error'])}")
    content = payload["choices"][0]["message"]["content"]
    plan = extract_json(content)
    for field in ("title", "station_id", "host_script", "cover_prompt"):
        if not str(plan.get(field, "")).strip():
            die(f"the text model left '{field}' empty")
    # The transcript is exactly what the voice reads. Never let the model add
    # spoken lines that the audio does not contain.
    plan["transcript"] = str(plan["host_script"]).strip()
    return plan


def fetch_image(prompt: str, key: str, model: str) -> bytes:
    query = urllib.parse.urlencode({"model": model, "width": 1024, "height": 1024, "nologo": "true"})
    return request(f"{BASE}/image/{urllib.parse.quote(prompt, safe='')}?{query}", key, accept="image/*")


def fetch_speech(text: str, key: str, model: str, voice: str) -> bytes:
    query = urllib.parse.urlencode({"model": model, "voice": voice})
    return request(f"{BASE}/audio/{urllib.parse.quote(text, safe='')}?{query}", key, accept="audio/*")


def episode_html(plan: dict, cover: bytes, audio: bytes, models: dict) -> str:
    cover_b64 = base64.b64encode(cover).decode()
    audio_b64 = base64.b64encode(audio).decode()
    title = html.escape(str(plan["title"]))
    station = html.escape(str(plan["station_id"]))
    transcript = html.escape(str(plan["transcript"])).replace("\n", "<br>")
    credit = "Made with Pollinations"
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; min-height: 100vh; display: grid; place-items: center;
    padding: 24px; background: #14110f; color: #f5ede4;
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
    background-image: radial-gradient(circle at 20% 0%, #3a2418 0%, transparent 55%),
                      radial-gradient(circle at 90% 100%, #1d2a24 0%, transparent 50%);
  }}
  .card {{
    width: min(680px, 100%); background: #1d1815f2; border: 1px solid #4a3a2e;
    border-radius: 22px; overflow: hidden; box-shadow: 0 30px 80px #0008;
  }}
  .cover {{ display: block; width: 100%; aspect-ratio: 1; object-fit: cover; }}
  .body {{ padding: 22px 24px 26px; }}
  .station {{ font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: #d9a06b; }}
  h1 {{ margin: 8px 0 4px; font-size: clamp(26px, 5vw, 38px); line-height: 1.05; font-weight: 700; }}
  .meta {{ color: #a28e7d; font-size: 12px; margin-bottom: 18px; }}
  audio {{ width: 100%; margin: 6px 0 18px; }}
  .transcript {{ color: #d8c8b8; font-size: 14px; line-height: 1.6; border-top: 1px solid #3a2d24; padding-top: 16px; }}
  .credit {{ margin-top: 20px; font-size: 11px; color: #a28e7d; }}
  .credit a {{ color: #e0ad78; }}
</style>
<main class="card">
  <img class="cover" alt="Cover art for {title}" src="data:image/jpeg;base64,{cover_b64}">
  <div class="body">
    <div class="station">{station}</div>
    <h1>{title}</h1>
    <div class="meta">{html.escape(models['audio'])} voice {html.escape(models['voice'])} &middot; one take</div>
    <audio controls preload="metadata" src="data:audio/mpeg;base64,{audio_b64}"></audio>
    <div class="transcript">{transcript}</div>
    <div class="credit">{credit} &middot; <a href="https://pollinations.ai">pollinations.ai</a></div>
  </div>
</main>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a one-minute radio episode with Pollinations.")
    parser.add_argument("theme", help="the idea, place or story for the episode")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("--mood", default="", help="host register and atmosphere")
    parser.add_argument("--language", default="English", help="language for the host")
    parser.add_argument("--seconds", type=int, default=60, help="target spoken length (default 60)")
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--text-model", default=DEFAULT_TEXT)
    parser.add_argument("--image-model", default=DEFAULT_IMAGE)
    parser.add_argument("--audio-model", default=DEFAULT_AUDIO)
    parser.add_argument("--key", default=os.environ.get("POLLINATIONS_API_KEY", ""))
    args = parser.parse_args()

    key = args.key.strip()
    if not key:
        die("set POLLINATIONS_API_KEY or pass --key. Get a key at https://enter.pollinations.ai/keys")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("1/3 writing the episode plan...", file=sys.stderr)
    plan = plan_episode(args.theme, args.mood, args.language, args.seconds, key, args.text_model)

    print("2/3 painting the cover...", file=sys.stderr)
    cover = fetch_image(str(plan["cover_prompt"]), key, args.image_model)
    (out / "cover.jpg").write_bytes(cover)

    print("3/3 recording the host...", file=sys.stderr)
    audio = fetch_speech(str(plan["host_script"]), key, args.audio_model, args.voice)
    (out / "host.mp3").write_bytes(audio)

    models = {"text": args.text_model, "image": args.image_model, "audio": args.audio_model, "voice": args.voice}
    page = episode_html(plan, cover, audio, models)
    (out / "episode.html").write_text(page, encoding="utf-8")
    (out / "episode.json").write_text(
        json.dumps({"plan": plan, "models": models}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"wrote {out/'episode.html'} ({len(page)} bytes)", file=sys.stderr)
    print(f"  cover.jpg {len(cover)} bytes, host.mp3 {len(audio)} bytes", file=sys.stderr)
    print("three billable requests were made from the key's balance", file=sys.stderr)


if __name__ == "__main__":
    main()
