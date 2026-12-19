"""Validate the recorded clean t1 case and import only its four blind-path calls."""
import argparse
from datetime import datetime
import json
from math import isclose
from pathlib import Path
from types import SimpleNamespace

from agents import prompt
from call_store import STAGES
from judge_tools import REVISION, metrics
from loop_store import exclusive, export, prepare, save_json
from report import evidence
from run_loop import plan, process
from subscription import TRANSLATOR, JUDGE


def read(stage):
    return json.loads(Path(f"runs/pilot/{stage}.json").read_text("utf-8"))


class Recorded:
    def __init__(self):
        self.stages = iter(STAGES)

    def call(self, model, instruction, text):
        stage = next(self.stages)
        entry = read(stage)
        if (entry["stage"], entry["model"], entry["prompt"]) != (stage, model, instruction):
            raise ValueError(f"Pilot {stage} configuration mismatch")
        if entry["input"] != text:
            raise ValueError(f"Pilot {stage} input mismatch")
        elapsed = datetime.fromisoformat(entry["finished"]) - datetime.fromisoformat(entry["started"])
        if elapsed.total_seconds() <= 0:
            raise ValueError("Invalid pilot timestamps")
        return dict(entry["reply"], seconds=elapsed.total_seconds(), started=entry["started"],
                    model=model, stage=stage)


def validate(args, job):
    for n in (4, 6):
        print(evidence(n))
    summary = read("summary")
    if (summary["translator"], summary["judge"], summary["revision"]) != (TRANSLATOR, JUDGE, REVISION):
        raise ValueError("Pilot models changed")
    row = process(args, job, Recorded())
    control = read("control")
    if (control["input"] != row["he"] or control["model"] != TRANSLATOR
            or control["prompt"] != prompt("A", "en") or control["reply"]["text"] != summary["control"]):
        raise ValueError("Control mismatch")
    if (row["original"], row["final"], row["verdict"]) != (
            summary["original"], summary["blind"], summary["verdict"]):
        raise ValueError("Pilot summary mismatch")
    report = Path("runs/t1-loop.md").read_text("utf-8")
    for text in [row["original"], row["fr"], row["he"], row["final"], summary["control"]]:
        if text not in report:
            raise ValueError("Missing checkpoint 4 passage")
    for section, actual in [("metrics", row), ("control_metrics", metrics(row["original"], summary["control"]))]:
        for key in ("cosine_sim", "levenshtein_sim", "cosine_distance"):
            if not isclose(actual[key], summary[section][key], abs_tol=1e-6):
                raise ValueError("Pilot metrics mismatch")
    row["source"] = "runs/pilot (blind path only)"
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-clean", action="store_true")
    action = parser.parse_args()
    args = SimpleNamespace(provider="codex", translator=TRANSLATOR, judge=JUDGE, version="A")
    jobs = plan()
    row = validate(args, jobs[0])
    print("Validated pilot, original t1, prompts, three translations, judge and metrics.")
    if action.import_clean:
        with exclusive():
            folder = prepare(args, jobs)
            path = folder / (row["id"] + ".json")
            if not path.exists():
                save_json(path, row)
            done = export(folder, jobs)
            print(f"Version A has {len(done)}/{len(jobs)} completed cases.")


if __name__ == "__main__":
    main()
