"""Stage 8. Preview by default. Only --execute permits calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import time

from loop_store import exclusive, export, prepare, save_json
from call_store import Gate, SavedCalls

GRID = [("none", 0), ("char", .2), ("char", .4), ("word", .2), ("word", .4)]
USAGE = ("input_tokens", "output_tokens", "cost_usd")


def plan():
    jobs = []
    for i in range(1, 5):
        path = Path(f"texts/t{i}.txt")
        if path.resolve() != path.absolute():
            raise ValueError("Redirected input")
        original = path.read_text("utf-8-sig").strip()
        if not original:
            raise ValueError(f"Empty input {path.name}")
        for noise, level in GRID:
            jobs.append(dict(id=f"{path.stem}-{noise}-{level}", text=path.stem,
                             noise=noise, level=level, original=original))
    if not jobs:
        raise ValueError("No texts/t*.txt inputs")
    return jobs


def process(args, job, provider):
    from agents import evaluate, translate
    from judge_tools import metrics
    from noise import char_noise, word_noise

    start = time.monotonic()
    original = job["original"]
    inject = {"char": char_noise, "word": word_noise}.get(job["noise"])
    noisy = inject(original, job["level"], 42) if inject else original
    stages, calls = translate(provider, args.translator, args.version, noisy)
    measures = metrics(original, stages["final"])
    verdict, last = evaluate(provider, args.judge, original, stages["final"], measures)
    fields = USAGE + ("stage", "model", "started", "seconds")
    usage = [{k: c.get(k) for k in fields} for c in [*calls, last]]
    totals = {k: sum(c[k] for c in usage) if all(c[k] is not None for c in usage)
              else None for k in USAGE}
    seconds = (sum(c["seconds"] for c in usage) if all(c["seconds"] is not None for c in usage)
               else time.monotonic() - start)
    return dict(**job, noisy=noisy, **stages, **measures, **totals, calls=usage,
                verdict=verdict, judge_score=verdict["score"],
                meaning_preserved=verdict["meaning_preserved"],
                seconds=round(seconds, 6))


def run(args, jobs):
    from providers import Provider
    from judge_tools import metrics

    with exclusive():
        folder = prepare(args, jobs)
        done = export(folder, jobs)
        pending = [job for job in jobs if job["id"] not in done]
        if not pending:
            print("All loops already complete")
            return
        provider = Provider(args.provider, args.translator, args.judge)
        gate = Gate()
        original = pending[0]["original"]
        metrics(original, original)  # load embedding model before any provider calls
        failed = []
        def worker(job):
            if gate.stopped.is_set():
                return None
            client = provider
            if args.provider == "codex":
                client = SavedCalls(provider, folder / "calls" / job["id"], gate)
            try:
                return process(args, job, client)
            except Exception:
                gate.stopped.set()
                raise

        pool = ThreadPoolExecutor(max_workers=4)
        try:
            futures = {pool.submit(worker, j): j["id"] for j in pending}
            for future in as_completed(futures):
                if future.cancelled():
                    continue
                key = futures[future]
                try:
                    row = future.result()
                    if row is None:
                        continue
                    save_json(folder / f"{key}.json", row)
                    export(folder, jobs)
                    print(f"{key} complete", flush=True)
                except Exception as error:
                    gate.stopped.set()
                    for other in futures:
                        other.cancel()
                    failed.append(f"{key} ({type(error).__name__}: {error})")
        finally:
            gate.stopped.set()
            pool.shutdown(wait=True, cancel_futures=True)
        if failed:
            raise RuntimeError("Failed loops: " + ", ".join(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", choices=("A", "B"), required=True)
    parser.add_argument("--provider", choices=("codex", "claude"))
    parser.add_argument("--translator")
    parser.add_argument("--judge")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    jobs = plan()
    if not args.execute:
        print(f"Dry run {args.version}: {len(jobs)} loops, {4 * len(jobs)} planned calls, seed 42")
        return
    if not all([args.provider, args.translator, args.judge]):
        parser.error("--execute requires --provider, --translator and --judge")
    run(args, jobs)


if __name__ == "__main__":
    main()
