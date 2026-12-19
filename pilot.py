"""One clean t1 loop, one leakage control and one independent judge. No grid."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from agents import evaluate, prompt
from checkpoint import check, automatic
from demo import differences
from judge_tools import metrics, REVISION
from loop_store import exclusive, save_json
from providers import Provider
from subscription import TRANSLATOR, JUDGE, verified

FOLDER = Path("runs/pilot")
REPORT = Path("runs/t1-loop.md")


class Journal:
    name = "codex"

    def __init__(self, provider):
        self.provider = provider
        self.step = iter(["fr", "he", "en", "control", "judge"])

    def call(self, model, instruction, text, **kwargs):
        stage = next(self.step)
        path = FOLDER / f"{stage}.json"
        signature = json.dumps([stage, model, instruction, text, kwargs.get("resume"), REVISION])
        key = hashlib.sha256(signature.encode()).hexdigest()
        if path.exists():
            entry = json.loads(path.read_text("utf-8"))
            if entry["key"] != key or "reply" not in entry:
                raise RuntimeError(f"Changed or unresolved {stage} request. Refusing replay.")
            return entry["reply"]
        verified(self.provider)
        record = dict(key=key, stage=stage, model=model, input=text, prompt=instruction,
                      started=datetime.now(timezone.utc).isoformat())
        save_json(path, record)
        reply = self.provider.call(model, instruction, text, **kwargs)
        record.update(reply=reply, finished=datetime.now(timezone.utc).isoformat())
        save_json(path, record)
        return reply


def pilot():
    source = Path("texts/t1.txt")
    if source.resolve() != source.absolute() or FOLDER.resolve() != FOLDER.absolute():
        raise ValueError("Redirected input or output")
    original = source.read_text("utf-8").strip()
    if not original or (REPORT.exists() and not (FOLDER / "control.json").exists()):
        raise ValueError("Missing t1 or unrelated stage 4 report")
    if (FOLDER / "summary.json").exists():
        raise RuntimeError("Pilot already complete. Use checkpoint.py 4 for capture retries.")
    check()
    metrics(original, original)
    p = Journal(Provider("codex", TRANSLATOR, JUDGE))
    FOLDER.mkdir(exist_ok=True)
    with TemporaryDirectory() as directory:
        first = p.call(TRANSLATOR, prompt("A", "fr"), original, cwd=directory, persist=True)
        if not first.get("session"):
            raise RuntimeError("Cannot resume the original session")
        french = first["text"]
        hebrew = p.call(TRANSLATOR, prompt("A", "he"), french)["text"]
        blind = p.call(TRANSLATOR, prompt("A", "en"), hebrew)["text"]
        control = p.call(TRANSLATOR, prompt("A", "en"), hebrew, cwd=directory,
                         resume=first["session"])["text"]
    sections = [("Original", original), ("French", french), ("Hebrew", hebrew),
                ("Blind English", blind), ("Same-session English", control),
                ("Original vs blind", differences(original, blind)),
                ("Original vs same session", differences(original, control)),
                ("Blind vs same session", differences(blind, control))]
    body = f"# Codex / {TRANSLATOR}\n\n" + "".join(f"## {k}\n\n{v}\n\n" for k, v in sections)
    if REPORT.exists() and REPORT.read_text("utf-8") != body:
        raise ValueError("Existing report differs")
    if not REPORT.exists():
        with automatic(4):
            with REPORT.open("x", encoding="utf-8") as out:
                out.write(body)
    score = metrics(original, blind)
    verdict, _ = evaluate(p, JUDGE, original, blind, score)
    save_json(FOLDER / "summary.json", dict(original=original, blind=blind, control=control,
              translator=TRANSLATOR, judge=JUDGE, revision=REVISION, metrics=score,
              control_metrics=metrics(original, control), verdict=verdict))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    if parser.parse_args().execute:
        with exclusive():
            pilot()
    else:
        print("Preview only. t1, three fresh translations, one resumed control, one blind judge.")
