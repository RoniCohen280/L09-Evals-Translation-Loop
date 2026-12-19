"""Stage 4 leakage comparison and stage 7 judge check. Preview by default."""
import argparse
from difflib import ndiff
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from agents import evaluate, translate, prompt
from checkpoint import automatic
from providers import Provider


def differences(original, final):
    return "\n".join(ndiff([original], [final])) if original != final else "Identical"


def leakage(provider, translator, path):
    original = Path("texts/t1.txt").read_text("utf-8").strip()
    with TemporaryDirectory() as directory:
        stages, calls = translate(provider, translator, "A", original, first_session=directory)
        session = calls[0].get("session")
        if not session:
            raise RuntimeError("Missing first-turn session ID")
        shared = provider.call(translator, prompt("A", "en"), stages["he"],
                               resume=session, cwd=directory)["text"]
    blind = stages["final"]
    sections = [("Original", original), ("French", stages["fr"]), ("Hebrew", stages["he"]),
                ("Final English (blind)", blind), ("Final English (same session)", shared),
                ("Original vs blind", differences(original, blind)),
                ("Original vs same session", differences(original, shared)),
                ("Blind vs same session", differences(blind, shared))]
    with automatic(4):
        with path.open("x", encoding="utf-8") as output:
            output.write(f"# {provider.name} / {translator}\n\n")
            for label, text in sections:
                output.write(f"## {label}\n\n{text}\n\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=int, choices=[4, 7])
    parser.add_argument("--provider", choices=["codex", "claude"], required=True)
    parser.add_argument("--translator", required=True)
    parser.add_argument("--judge", required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        print("Preview only. Planned CLI calls:", 4 if args.stage == 4 else 1)
        return
    path = Path("runs") / ("t1-loop.md" if args.stage == 4 else "judge-r3.json")
    if path.exists():
        raise FileExistsError("Demo already saved. Retry screenshots with checkpoint.py.")
    path.parent.mkdir(exist_ok=True)
    provider = Provider(args.provider, args.translator, args.judge)
    if args.stage == 4:
        leakage(provider, args.translator, path)
    else:
        from judge_tools import ORIG, R3, metrics
        verdict, _ = evaluate(provider, args.judge, ORIG, R3, metrics(ORIG, R3))
        with path.open("x", encoding="utf-8") as output:
            json.dump(verdict, output, indent=2)


if __name__ == "__main__":
    main()
