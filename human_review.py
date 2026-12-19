"""Offline, single-case worksheet editor. No model or scoring dependencies."""
import csv
import hashlib
import io
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from playwright.sync_api import Error, sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "results" / "human.csv"
HEADER = ["id", "original", "final", "human_kept"]
CHOICES = ("yes", "no")


def parse(data):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Unexpected worksheet header")
    rows = list(reader)
    if len(rows) != 10 or any(len(r) != 4 or not all(s.strip() for s in r[:3]) for r in rows):
        raise ValueError("Expected ten complete text pairs")
    if len({r[0] for r in rows}) != 10 or any(r[3] not in ("", *CHOICES) for r in rows):
        raise ValueError("Duplicate IDs or invalid answers")
    return rows


class Worksheet:
    def __init__(self, path=SOURCE):
        self.path = path
        self.raw = path.read_bytes()
        self.rows = parse(self.raw)
        key = hashlib.sha256(self.raw).hexdigest()[:16]
        self.backup = path.with_name(f"human.backup-{key}.csv")
        if not self.backup.exists():
            with self.backup.open("xb") as stream:
                stream.write(self.raw)
                stream.flush()
                os.fsync(stream.fileno())
        if self.backup.read_bytes() != self.raw:
            raise ValueError("Backup verification failed")
        self.index = next((i for i, row in enumerate(self.rows) if not row[3]), 10)

    def save(self, answer):
        updated = [r.copy() for r in self.rows]
        updated[self.index][3] = answer
        with NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8-sig",
                                newline="", delete=False, suffix=".tmp") as stream:
            temp = Path(stream.name)
            csv.writer(stream).writerows([HEADER, *updated])
            stream.flush()
            os.fsync(stream.fileno())
        try:
            data = temp.read_bytes()
            if parse(data) != updated or self.path.read_bytes() != self.raw:
                raise ValueError("Worksheet changed elsewhere")
            temp.replace(self.path)
            self.raw, self.rows = data, updated
        finally:
            temp.unlink(missing_ok=True)

    def action(self, index, command):
        if index != self.index:
            raise ValueError("Outdated case")
        if command == "back" and index > 0:
            self.index -= 1
        elif command in CHOICES and index < 10:
            self.save(command)
            self.index += 1
        elif command == "next" and index < 10 and self.rows[index][3]:
            self.index += 1
        elif command != "load":
            raise ValueError("Invalid action")
        if self.index == 10:
            stored = parse(self.path.read_bytes())
            if stored != self.rows or not all(r[3] in CHOICES for r in stored):
                raise ValueError("Final verification failed")
            return {"index": 10}
        _, original, final, answer = self.rows[self.index]
        return dict(index=self.index, original=original, final=final, answer=answer)


def open_review(browser, sheet):
    page = browser.new_page(offline=True, no_viewport=True, service_workers="block")
    page.route("**/*", lambda route: route.abort())
    page.expose_function("worksheetAction", sheet.action)
    page.set_content((ROOT / "human_review.html").read_text("utf-8"))
    page.evaluate("i => showCase(i, 'load')", sheet.index)
    return page


def main():
    sheet = Worksheet()
    with sync_playwright() as pw:
        for channel in (None, "msedge", "chrome"):
            try:
                browser = pw.chromium.launch(headless=False, channel=channel,
                                             args=["--start-maximized"])
                break
            except Error:
                if channel == "chrome":
                    raise
        page = open_review(browser, sheet)
        print("Close the review window when finished. Each answer is saved automatically.")
        try:
            page.wait_for_event("close", timeout=0)
        except Error:
            if browser.is_connected() and not page.is_closed():
                raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
