# Pausa · Five seconds to think twice

This 23-second store promo follows a writer from a half-finished sentence through a distraction and back to the draft. The music drops to a bell on each second of the wait. The illustration in the journal expands into the closing shot.

| Time | Picture | Source |
|---|---|---|
| 0–3.43 s | Start 25 minutes of focus | Pausa popup, measured click target |
| 3.43–8 s | Start typing a distracting address | Illustrated browser and journal |
| 8–15.5 s | Wait five seconds, consider both choices, go back | Captured extension states, animated color boundary and pointer |
| 15.5–23 s | Finish the sentence, return to the lake | Original illustration, Pausa icon and localized motto |

## Reproduce both cuts

Use Python 3.11+, FFmpeg with libx264 and AAC, Fontconfig, Inter Display (Medium, SemiBold and Bold), Liberation Serif and a full Chromium build with extension support. The scripts use the current directory for all captures and outputs. Start from the root of a demo-video-skill checkout.

```bash
example="$PWD/demo-video/example/pausa"
mkdir -p ../pausa-video
cd ../pausa-video
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'playwright>=1.45' 'skia-python==144.1' numpy scipy 'Pillow>=9.1'
# If system Chromium is unavailable, install Playwright's full browser.
python -m playwright install chromium

git clone https://github.com/sergio-gimenez/pausa.git
git -C pausa checkout --detach 273c4ae08dc984af9102240a45e1c073f1a5fd02
python "$example/capture.py" pausa/extension
python "$example/music.py"
python "$example/film.py" en proof
python "$example/film.py" es proof
```

With a standalone skill installation, set `example` to its absolute `example/pausa` directory. For an existing Pausa checkout, pass its `extension` directory to the capture command. Set `DEMO_VIDEO_CHROME` to choose a specific Chromium executable.

Review `pausa-en.jpg` and `pausa-es.jpg`. Check the button positions and text widths, especially if Fontconfig substituted a typeface. Then render the two MP4 and SRT pairs.

```bash
python "$example/film.py" en render
python "$example/film.py" es render
ffprobe -hide_banner pausa-en.mp4
ffprobe -hide_banner pausa-es.mp4
```

## Adapt the example

- [capture.py](capture.py) loads the unpacked extension in a temporary profile per language. It routes HTTPS to a local fixture, sets the prior notice as seen, clicks 25 minutes, checks the disabled and enabled states and verifies the return URL. Playwright advances the clock between screenshots. The final countdown plays in real time.
- [film.py](film.py) draws the landscape, browser and camera moves. The popup and gate use real captures. The writer and draft are illustrative. Change the story, product captures and art together. Text and button coordinates vary by language.
- [music.py](music.py) synthesizes the score and typing sounds at 48 kHz. Change the notes, rhythm and event times to fit your edit. It uses NumPy and SciPy without external samples.
- [promo.py](../../scripts/promo.py) handles contact sheets, streaming frames to FFmpeg and SRT output. Reuse it across projects.
