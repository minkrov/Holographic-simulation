# One hole moved. — Orion Workbench

An 80-second project film for Hack Club Relive, edited from the running browser app. The bracket is generated for the film. The enclosure and A/B datums are the app's built-in sample; no user's files are captured or published.

- [Watch with chapters and transcript](https://minkrov.github.io/Holographic-simulation/watch/)
- [Direct 1080p MP4](https://minkrov.github.io/Holographic-simulation/watch/orion-workbench-demo.mp4)

## Site and media

The final MP4 is a static Pages asset in `media/relive/`; the raw takes, narration stems, and mix are not in Git. The workflow verifies the MP4's SHA-256 against `media/relive/video.sha256` before staging it with the watch page. It publishes the app and film together, then checks the public URL without authentication (content type, complete SHA-256 and a byte-range request) and plays and seeks the video in Chromium. The watch page requires no JavaScript for basic playback, direct download, or the transcript.

To preview the publication locally:

```sh
npm ci
npm run build:demo
bash scripts/relive/stage.sh
npx vite preview --mode pages --outDir dist/demo --host 127.0.0.1 --port 4174
```

In another terminal, run `node scripts/relive/check-player.mjs http://127.0.0.1:4174/` with Playwright Chromium installed, or open the preview's `/watch/` URL. `FILM_QA_DIR` optionally saves desktop and phone screenshots.

## Production sources

The scripts do not need access to a local workspace database. `capture.mjs` launches an isolated browser context, generates `sensor-bracket.glb`, and records real interactions as frame sequences. It asserts import, 18 mm explode, comparison, staged approval, persistence after reload, and PNG download. `story.py` locks narration and cue times, `score.py` renders the original synth/SFX and mix, and `edit.py` composites the screen footage and captions into H.264/AAC MP4 with metadata at the start of the file for HTTP playback. The raw takes and mix are intentionally not checked in.

With the production app running on `http://127.0.0.1:5173/`, run:

```sh
node scripts/relive/capture.mjs  # Playwright Chromium with WebGL2
python -m pip install Pillow numpy fonttools brotli
python scripts/relive/fonts.py  # fonts from npm ci
# Supply the 8 narration WAVs named in story.py under dist/film/voice/.
python scripts/relive/score.py
python scripts/relive/edit.py --preview
python scripts/relive/edit.py
```

Options: `FILM_DIR` for the working directory (default `dist/film`), `FILM_APP_URL` to change the app URL, `PLAYWRIGHT_CHROMIUM_EXECUTABLE` for an installed Chromium, `FFMPEG` for FFmpeg with `libx264` and AAC. The original cut uses synthetic narration; for a re-record, update cue in/out times to match the new narration. Visuals and original score are generated for this demo. The local reel exposes no keys, third-party tracking, user imports, or live Orion credentials.
