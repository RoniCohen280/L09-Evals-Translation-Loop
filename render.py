"""Render only the caller's approved output in an isolated browser."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path


HTML = """<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy"
 content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<style>
body {margin:48px; background:white; color:#112037; font:20px Arial,sans-serif}
h1 {font-size:30px; border-bottom:3px solid #087a73; padding-bottom:16px}
pre {font:20px/1.55 Consolas,monospace; white-space:pre-wrap;
     overflow-wrap:anywhere; unicode-bidi:plaintext}
img {display:block; width:100%; height:auto}
</style>
<h1></h1><pre></pre>"""


def _browser(engine):
    from playwright.sync_api import Error

    for channel in (None, "msedge", "chrome"):
        try:
            return engine.launch(channel=channel, headless=True)
        except Error as exc:
            if channel == "chrome":
                raise RuntimeError("No usable Chromium, Edge or Chrome browser") from exc


def _check_pixels(image):
    histogram = image.convert("L").histogram()
    if sum(histogram[:180]) < 24 or sum(histogram[220:]) < 24:
        raise ValueError("Blank or low contrast evidence region")


def _png(data):
    from PIL import Image

    with Image.open(BytesIO(data), formats=["PNG"]) as im:
        if not (600 <= im.width <= 3200 and 240 <= im.height <= 3200):
            raise ValueError("Graph size outside readable bounds")
        if im.is_animated:
            raise ValueError("Expected a single static graph")
        canvas = Image.new("RGB", im.size, "white")
        rgba = im.convert("RGBA")
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        _check_pixels(canvas)
        buffer = BytesIO()
        canvas.save(buffer, format="PNG")
        return "data:image/png;base64," + b64encode(buffer.getvalue()).decode("ascii")


def render(step: int, log: str, graph: bytes | None, path: Path):
    """Capture a full page after checking layout, contrast and image decoding."""
    if step not in (4, 6, 9, 10, 11) or not (log.strip() or graph):
        raise ValueError("Missing evidence or unsupported checkpoint")
    from PIL import Image
    from playwright.sync_api import sync_playwright

    src = _png(graph) if graph else None
    with sync_playwright() as playwright:
        browser = _browser(playwright.chromium)
        try:
            page = browser.new_page(
                viewport={"width": 1440, "height": 800}, device_scale_factor=2,
                offline=True, service_workers="block",
            )
            page.set_content(HTML)
            page.locator("h1").evaluate(
                "(el,s) => el.textContent = s", f"Translation Loop · Checkpoint {step:02d}"
            )
            page.locator("pre").evaluate("(el,s) => el.textContent = s", log)
            if src:
                page.evaluate("""async src => {
                    const img = new Image();
                    img.src = src;
                    await img.decode();
                    document.body.appendChild(img);
                }""", src)
            layout = page.evaluate("""async () => {
                await document.fonts.ready;
                const root = document.documentElement;
                const pre = document.querySelector('pre');
                return [root.scrollWidth, root.scrollHeight,
                        parseFloat(getComputedStyle(pre).fontSize)];
            }""")
            width, height, size = layout
            if width != 1440 or height > 7600 or size < 18:
                raise ValueError("Evidence exceeds readable page bounds")
            regions = [page.locator(tag).bounding_box()
                       for tag, present in (("pre", log.strip()), ("img", src)) if present]
            raw = page.screenshot(type="png", full_page=True, scale="device")
        finally:
            browser.close()

    with Image.open(BytesIO(raw)) as image:
        if image.size != (width * 2, height * 2):
            raise ValueError("Unexpected screenshot resolution")
        for region in regions:
            if not region:
                raise ValueError("Evidence missing from page")
            x, y, w, h = (region[key] for key in ("x", "y", "width", "height"))
            if x < 0 or y < 0 or x + w > width or y + h > height + 0.5:
                raise ValueError("Evidence clipped")
            _check_pixels(image.crop((2*x, 2*y, 2*(x+w), 2*(y+h))))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(raw)
