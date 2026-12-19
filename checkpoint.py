"""Capture completed public checkpoint artifacts, never desktop windows."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time

from render import render

ROOT = Path(__file__).resolve().parent
SOURCES = {
    4: ("translation-loop", "runs/t1-loop.md", None),
    6: ("judge-selftest", "results/selftest.txt", None),
    9: ("noise-A", None, "results/noise-A.png"),
    10: ("confusion", "results/confusion.md", "results/confusion.png"),
    11: ("paired-ab", "results/ab.md", None),
}
PRIVATE = re.compile(
    r"(?i)(?:bearer\s|password|authorization:|api[_ -]?key|token\s*[:=]|"
    r"sk-[\w-]{12,}|gh[pousr]_\w+|github_pat_|-----BEGIN |"
    r"\S+@\S+\.\w+|[a-z]:[\\/]|/home/|/users/|https?://|\x1b|\x00)"
)


def read_public(name, since_ns):
    file = ROOT / name
    if file.resolve() != file or not file.is_file():
        raise ValueError(f"Missing or redirected artifact {name}")
    stat = file.stat()
    if stat.st_mtime_ns < since_ns:
        raise ValueError(f"Stale artifact {name}")
    if not 0 < stat.st_size <= (12000000 if name.endswith(".png") else 40000):
        raise ValueError(f"Empty or oversized artifact {name}")
    return file.read_bytes()


def capture(step, *, since_ns=0):
    """Call after success with the producer start time in Unix nanoseconds."""
    slug, report, graph = SOURCES[step]
    data = {n: read_public(n, since_ns) for n in (report, graph) if n}
    log = data[report].decode("utf-8-sig") if report else ""
    if report and (not log.strip() or PRIVATE.search(log)):
        raise ValueError("Empty or potentially sensitive report withheld")
    folder = ROOT / "screenshots"
    if folder.resolve() != folder:
        raise ValueError("Redirected screenshot directory")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"{step:02d}-{slug}-{stamp}.png"
    render(step, log, data.get(graph), path)
    metadata = {
        "checkpoint": step, "captured_utc": stamp, "file": path.name,
        "input_sha256": {k: sha256(v).hexdigest() for k, v in data.items()},
        "png_sha256": sha256(path.read_bytes()).hexdigest(),
    }
    with path.with_suffix(".json").open("x", encoding="utf-8") as out:
        json.dump(metadata, out, indent=2)
    return path


@contextmanager
def automatic(step):
    """Capture only fresh artifacts after a producer completes without error."""
    if step not in SOURCES:
        raise ValueError("Unknown checkpoint")
    started = time.time_ns()
    yield
    capture(step, since_ns=started)


def check():
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from render import _browser

    Image.init()
    with sync_playwright() as pw:
        browser = _browser(pw.chromium)
        try:
            page = browser.new_page(offline=True)
            if page.evaluate("document.readyState") != "complete":
                raise RuntimeError("Browser page failed to initialize")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", type=int, choices=SOURCES)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check == bool(args.step):
        parser.error("Choose one checkpoint or --check")
    try:
        if args.check:
            check()
        else:
            capture(args.step)
    except (ValueError, RuntimeError, ModuleNotFoundError) as error:
        parser.exit(1, f"Capture unavailable. {error}\n")
    except Exception as error:
        parser.exit(1, f"Capture failed. {type(error).__name__}\n")
