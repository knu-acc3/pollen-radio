---
name: pollen-radio
description: Turn a theme, mood or small story into a one-minute radio broadcast with cover art, a host script and spoken audio using Pollinations text, image and audio models. Use when someone asks for a mini-podcast, radio segment, audio postcard, station ident or a creative piece they can listen to.
license: MIT
compatibility: Python 3.9+, network access, and a Pollinations secret key in POLLINATIONS_API_KEY (or a logged-in polli CLI). ffmpeg is optional.
---

# Pollen Radio

Make a tiny radio station out of one idea: a cover, a host with a voice, and a
script short enough to finish before the kettle boils.

## What the agent produces

A self-contained `episode.html` with:

- cover art generated from the theme,
- a spoken host segment (MP3, embedded),
- the full transcript and a one-line station ident,
- a visible "Made with Pollinations" credit.

The episode is a real artefact: it opens offline, plays without a server, and
can be attached to a message.

## Rules

1. **Agree before spending.** One episode makes three billable requests: text,
   image and speech. Tell the user that they spend from their own Pollinations
   balance and get approval before the first request. Never ask for a key in
   chat and never use a developer wallet for someone else's episode.
2. **Use the user's balance.** Prefer `POLLINATIONS_API_KEY`; if it is absent,
   use `polli auth login` and `polli auth token` (a device-flow key). The
   bundled script reads the key from the environment only.
3. **No silent retries.** If a generation is billed and fails, stop and report
   it. Do not loop on a paid endpoint.
4. **Keep it short.** Default to 45–75 seconds of speech. A minute is roughly
   130–160 English words. Do not pad the script with filler.
5. **Stay honest in the artefact.** The transcript must match the audio. If the
   voice was not auditioned, say so in the hand-off.
6. **Fallbacks are part of the design.** If speech is unavailable, deliver the
   cover, the script and a silent "read it aloud" card. Do not fake audio.

## Workflow

1. **Ask for the brief.** Theme, mood, language, and whether the host should be
   warm, deadpan, late-night or documentary. If the user gives no direction,
   choose one and say why in one line.
2. **Write the episode plan.** Use a text model to return strict JSON with
   `title`, `station_id`, `host_script` and `cover_prompt`. Keep the cover
   prompt free of lettering, logos and collages. The transcript shown next to
   the player is exactly the host script the voice reads — never add spoken
   lines the audio does not contain.
3. **Generate the three assets** in a fresh directory. The bundled script does
   all three steps and writes `episode.html`:

   ```sh
   export POLLINATIONS_API_KEY=sk_...
   python3 "$skill_dir/scripts/radio.py" "a lighthouse keeper's last night" \
     --out episode --voice nova --mood "quiet, salt air, ending"
   ```

   With the polli CLI instead of an exported key:

   ```sh
   export POLLINATIONS_API_KEY="$(polli auth token)"
   python3 "$skill_dir/scripts/radio.py" "..." --out episode
   ```

4. **Listen or verify.** Check that the MP3 is non-empty and the HTML embeds
   it. If you can play audio, listen for truncation; if not, say it was not
   auditioned. Read the transcript against the brief.
5. **Deliver.** Give the user `episode.html` (self-contained), plus the cover
   and MP3 if they want separate files. State the models used and that the
   spend came from their balance.
6. **Offer one variation, not ten.** A second take is a new spend and needs new
   approval. Good variations: a different host register, a colder cover, a
   shorter station ident.

## Failure handling

- **402 / insufficient balance:** stop. Show the current balance link
  (https://enter.pollinations.ai/pollen) and offer the script-only card.
- **Model unavailable:** retry once with a listed fallback model from
  https://gen.pollinations.ai/models, and tell the user which model answered.
- **TTS succeeds, image fails:** keep the audio, render a typographic cover in
  the HTML instead of inventing an image.
- **Text returns prose instead of JSON:** extract the first JSON object; if
  that fails, use the prose as the host script and write a literal cover prompt
  from it.

## Cost and privacy

Three requests per episode. Prices vary by model and are shown in the catalog.
Prompts and the generated audio/image go to Pollinations; do not put private
personal data into the theme without permission.
