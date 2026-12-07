# Pollen Radio

[![Made with pollinations.ai](https://raw.githubusercontent.com/pollinations/pollinations/main/packages/ui/src/brand/badge-made-with.svg)](https://pollinations.ai/?ref=badge)

A one-minute radio station for any idea. Pollen Radio is an
[Agent Skill](https://agentskills.io) that turns a theme into cover art, a host
script and a spoken segment with [Pollinations](https://pollinations.ai) text,
image and audio models — then packs all three into a single offline HTML card.

![Last Wake cover](examples/cover.jpg)

**Example:** [`examples/episode.html`](examples/episode.html) · [cover](examples/cover.jpg) · [host audio](examples/host.mp3)

## What it makes

- a square cover generated from the theme,
- a 45–75 second spoken host segment,
- the exact transcript, a station ident and a visible Pollinations credit,
- `episode.html` with the image and MP3 embedded, so it plays offline.

Three billable requests per episode, paid from the user's own Pollinations
balance. The skill asks before spending and never asks for a key in chat.

## Install

Copy this folder into your agent's skills directory, for example:

```sh
# Claude Code
cp -r pollen-radio ~/.claude/skills/pollen-radio

# OpenCode
cp -r pollen-radio ~/.config/opencode/skills/pollen-radio
```

Any client that reads the Agent Skills format can load `SKILL.md`.

## Use

```sh
export POLLINATIONS_API_KEY=sk_...
python3 scripts/radio.py "the last ferry leaving a small island at night" \
  --out episode --voice nova --mood "quiet, salt air, ending"
```

The script writes `episode.html`, `cover.jpg`, `host.mp3` and `episode.json`.
Open the HTML directly in a browser; no server is needed.

With the [polli CLI](https://www.npmjs.com/package/@pollinations/cli) instead of
an exported key:

```sh
export POLLINATIONS_API_KEY="$(polli auth token)"
python3 scripts/radio.py "a late-night bakery after the ovens cool" --out episode
```

Flags: `--voice`, `--mood`, `--language`, `--seconds`, `--text-model`,
`--image-model`, `--audio-model`, `--key`. Defaults are
`openai/gpt-5.4-nano`, `tongyi-mai/z-image-turbo`, `openai/tts-1` and `nova`.

## How it works

1. A text model returns strict JSON: title, station ident, host script and a
   literal cover prompt.
2. The image model paints the cover.
3. The audio model reads the host script.
4. `episode.html` embeds both assets and shows the transcript that the voice
   actually read.

The transcript is generated from the same string that is sent to the audio
model, so the page cannot drift from the recording.

## Failure behaviour

The script stops on the first billed failure and prints the HTTP error. It
does not retry paid requests. If speech is unavailable, the skill delivers the
cover and script as a read-aloud card rather than faking audio.

## License

MIT
