# Promo direction and production

Aim for 15–30 seconds for a store or launch teaser. Follow the requested channel, duration and aspect ratio. Keep the edit and captures in the product's `video/` directory. Produce a finished file locally. Publishing is a separate action.

## Find the story

Read the product's README, store copy, visual assets, site, UI strings and supported locales. Open the product. Pick one audience, one interruption or unmet need, and one result you can demonstrate. Check the promise against the actual behavior and defaults. Use the user's words for distinctive features.

Sketch a timeline with columns for time, visible action, caption and sound. Choose an opening frame that works as a still. Show the problem or the product within two seconds. Bring back something from the opening in the final shot so the viewer can see what changed.

- For Pausa, a writer leaves a sentence unfinished. The extension asks whether to open Reddit. After five real seconds the writer goes back and finishes the sentence. The lake from the draft fills the last frame behind the existing motto.
- For a duplicate importer, follow one invoice through two imports and reveal the single matching row. A repeated percussion hit resolving into one could reinforce that outcome.

Design a visual device from this product's behavior. Pausa's falling field of color comes from its actual timer. A different tool might use a split view, a paper trail or a single continuous camera move. Derive palette, type, motion and sound from the brand and emotional tone. Reserve a short closing hold for the outcome, name and a relevant line or requested call to action.

## Capture and compose

- Use an isolated profile and demo data. Exercise the real workflow, verify the result and capture UI in the target language. Keep timing truthful when duration is the feature. Use illustrations for the surrounding story. Preserve the controls, values and choices users actually see.
- Check what the capture includes before recording. Playwright page screenshots omit the browser's native toolbar and tab strip. When a tab group, badge or toolbar interaction proves the claim, record the whole browser window in the isolated profile. Label proposed translations separately if the product lacks a target locale.
- For recordings with continuous motion, use the browser takes and HyperFrames workflow in `SKILL.md`. Score the finished timeline, including overlaps. For custom art, typography and precisely timed transitions, use Skia with high-resolution UI captures. A hybrid can use a rendered Skia shot as a HyperFrames `full` segment.
- Frame the UI at the largest zoom required. At 2.5× magnification, capture at least 2.5 pixels per displayed source unit. Record element bounds with each locale. Map the pointer through the same scale and translation as the image. Land the camera before a decisive action and leave the result readable for about two seconds.
- Use one shared timeline. Localize product UI, illustrated content, titles, captions and the closing line together for requested or established store locales. Let longer translations change layout or pacing. When timing changes, retime music cues and subtitles as well.
- Make the story readable muted. Use short captions in clear space, then test them at phone size. For audio, choose a musical phrase and instrumentation that fit the product. Place original accents on decisions, typing or cuts. Leave room for quiet moments. Use voiceover when requested.

## Skia workflow

Copy [promo.py](../scripts/promo.py) into the project beside your film script. Install `skia-python`, Pillow and NumPy in the project's Python environment. Use FFmpeg with libx264 and AAC. Write a deterministic `frame(seconds)` that draws a complete opaque frame on a fixed, even-sized Skia surface and returns `surface.makeImageSnapshot()`. Cache decoded captures and expensive backgrounds, and seed any randomness. Render at 1920×1080 and 60 fps by default.

```python
from pathlib import Path
from promo import proof, render

# Use the same (start, end, text) cues for on-screen text and subtitles.
proof(frame, review_times, Path("proof.jpg"))
# After checking the proof, run the final pass.
render(frame, duration, Path("score.wav"), cues, Path("out/product-en.mp4"))
```

The encoder streams frames directly to FFmpeg, fits audio to the video length and emits a sibling SRT. Compose the fade before that cutoff. See the [Pausa example](../example/pausa/README.md) for executable capture, animation, music and localization. Adapt the creative choices for each product.

## Delivery checks

Inspect the contact sheet for every locale, including the first frame, transitions, clicks and last frame. Check the encoded movie with sound for sync, clipping and abrupt cuts. Verify the stream durations, resolution and frame rate with `ffprobe`. Fix issues and rerender. Deliver each MP4 and matching SRT, and identify any illustrative scenes. Check the destination's current media requirements when preparing a store listing.
