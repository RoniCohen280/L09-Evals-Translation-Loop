"""Local inventory only. No model prompts, browser downloads or authentication changes."""
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import sys

from providers import Provider
from run_loop import plan


def main():
    print("Python", sys.version.split()[0])
    for name in ("rapidfuzz", "sentence-transformers", "matplotlib", "Pillow", "playwright"):
        try:
            print(name, version(name))
        except PackageNotFoundError:
            print(name, "missing")
    cache = Path(os.getenv("CODEX_HOME", Path.home() / ".codex")) / "models_cache.json"
    if cache.is_file():
        models = json.loads(cache.read_text("utf-8"))["models"]
        print("Cached visible IDs (access untested)")
        print(", ".join(m["slug"] for m in models if m["visibility"] == "list"))
    try:
        Provider("codex", "gpt-6-luna", "gpt-6.1-terra")
        print("Codex ChatGPT login detected")
    except RuntimeError as error:
        print(error)
    cases = plan()
    print("File | Genre | Words | Names, numbers, dates and negations")
    details = [("abstract", "84, did not"), ("news", "Mira Dallen, 14 May 2027, 18"),
               ("idioms", "none"), ("facts", "Nora Vell, Tomas Brindle, 8 April 2026, 48, 7, did not, never")]
    for row, (genre, features) in zip(cases[::5], details, strict=True):
        print(row["text"] + ".txt", genre, len(row["original"].split()), features, sep=" | ")
    print(len(cases), "loops per version. No experiment executed.")


if __name__ == "__main__":
    main()
