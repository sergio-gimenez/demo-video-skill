"""Capture the unpacked extension in a disposable, offline Chromium profile."""

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone

from playwright.sync_api import Error, sync_playwright, expect


def capture(context, worker, lang, folder):
    folder.mkdir(parents=True, exist_ok=True)
    worker.evaluate(
        "async lang=>{await Pausa.stop(); await Pausa.save({lang,noticeSeen:true})}",
        lang,
    )
    draft = context.new_page()
    draft.goto("https://notes.test/")
    draft.locator("textarea").fill(
        "By sunrise, the lake was" if lang == "en" else "Al amanecer, el lago era"
    )

    popup = context.new_page()
    popup.set_viewport_size(dict(width=300, height=400))
    popup.goto(worker.url.rsplit("/", 1)[0] + "/popup.html")
    start = popup.locator('[data-mins="25"]')
    expect(start).to_be_visible()
    expect(popup.locator("#notice")).to_be_hidden()
    meta = {"start": start.bounding_box()}
    popup.locator("body").screenshot(path=folder / "popup.png")
    with popup.expect_event("close", timeout=5000):
        start.click()
    draft.bring_to_front()
    worker.evaluate(
        "async () => {if (Pausa.minutesLeft(await Pausa.load()) !== 25) throw Error('Focus did not start')}"
    )

    # Step the actual countdown at one-second intervals, independent of PNG encoding speed.
    now = datetime.now(timezone.utc)
    draft.clock.install(time=now)
    draft.clock.pause_at(now + timedelta(seconds=2))
    try:
        draft.goto("https://reddit.com/")
    except Error as exc:
        if "ERR_ABORTED" not in str(exc):
            raise
    back = draft.locator(".back")
    enter = draft.locator("button:not(.back)")
    expect(back).to_be_visible()
    expect(draft).to_have_url(
        worker.url.rsplit("/", 1)[0] + "/gate.html?u=https%3A%2F%2Freddit.com%2F"
    )
    back.evaluate("button => button.blur()")
    meta.update(back=back.bounding_box(), enter=enter.bounding_box())
    level = draft.locator(".level")
    for remaining in range(5, 0, -1):
        expect(draft.locator("p")).to_contain_text(f"{remaining} s")
        expect(enter).to_be_disabled()
        # Save both background extremes. The compositor wipes between them at 60 fps.
        for color, position in [("yellow", 0), ("blue", 5000)]:
            level.evaluate(
                """(node, ms) => {
                const animation = node.getAnimations()[0];
                animation.pause();
                animation.currentTime = ms;
            }""",
                position,
            )
            draft.screenshot(path=folder / f"{color}{remaining}.png")
        draft.clock.run_for(1000)
    expect(enter).to_be_enabled()
    draft.screenshot(path=folder / "blue0.png")
    draft.clock.resume()
    back.click()
    draft.wait_for_url("https://notes.test/")
    (folder / "meta.json").write_text(json.dumps(meta, indent=2))
    draft.close()
    print(f"{lang}: verified countdown and return to notes.test")


def run(lang, extension, work):

    with tempfile.TemporaryDirectory(dir=work) as profile, sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(
            profile,
            executable_path=os.getenv("DEMO_VIDEO_CHROME") or shutil.which("chromium"),
            channel="chromium",
            viewport={"width": 900, "height": 500},
            device_scale_factor=3,
            color_scheme="light",
            args=[
                f"--disable-extensions-except={extension}",
                f"--load-extension={extension}",
                "--host-resolver-rules=MAP * ~NOTFOUND",
                "--disable-background-networking",
            ],
            ignore_default_args=["--disable-extensions"],
        )
        worker = (
            context.service_workers[0]
            if context.service_workers
            else context.wait_for_event("serviceworker")
        )
        context.route(
            "https://**/*",
            lambda route: route.fulfill(
                content_type="text/html", body="<textarea></textarea>"
            ),
        )
        capture(context, worker, lang, work / "shots" / lang)
        context.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "extension", type=Path, help="Path to Pausa's extension directory"
    )
    args = parser.parse_args()
    extension = args.extension.resolve()
    if not (extension / "manifest.json").is_file():
        parser.error(f"No manifest.json in {extension}")
    for lang in ("en", "es"):
        run(lang, extension, Path.cwd())
