"""Local, resumable journal. Only completed loops are eligible for analysis."""
import csv
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path

FIELDS = ("id text noise level cosine_sim levenshtein_sim judge_score "
          "meaning_preserved input_tokens output_tokens cost_usd seconds").split()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@contextmanager
def exclusive():
    Path("runs").mkdir(exist_ok=True)
    lock = Path("runs/loop.lock")
    with lock.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def atomic(path, write):
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as stream:
        write(stream)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


def save_json(path, obj):
    atomic(path, lambda stream: json.dump(obj, stream, ensure_ascii=False, allow_nan=False))


def config(args, jobs, version):
    root = Path(__file__).resolve().parent
    code = {p: digest(root / p) for p in ("noise.py", "judge_tools.py", "agents.py",
                                          "providers.py", "run_loop.py", "call_store.py")}
    common = dict(provider=args.provider, translator=args.translator, judge=args.judge,
                  seed=42, code=code, judge_prompt=digest("versions/judge.md"),
                  inputs=hashlib.sha256(json.dumps(jobs, sort_keys=True).encode()).hexdigest())
    prompts = {k: digest(f"versions/{version}/translator-{k}.md") for k in ("fr", "he", "en")}
    return dict(common=common, prompts=prompts, version=version)


def prepare(args, jobs):
    version = args.version
    settings = config(args, jobs, version)
    if version == "B":
        base = config(args, jobs, "A")
        a = Path("runs/A")
        if json.loads((a / "config.json").read_text("utf-8")) != base:
            raise ValueError("A settings or inputs changed")
        if not all((a / f'{j["id"]}.json').exists() for j in jobs):
            raise ValueError("A must be complete before B")
    folder = Path("runs") / version
    folder.mkdir(exist_ok=True)
    manifest = folder / "config.json"
    if manifest.exists():
        if json.loads(manifest.read_text("utf-8")) != settings:
            raise ValueError("Settings changed. Archive prior runs and results before restarting.")
    else:
        if (any(folder.glob("*.json")) or Path(f"runs/log-{version}.jsonl").exists()
                or Path(f"results/{version}.csv").exists()):
            raise FileExistsError("Existing experiment lacks matching manifest")
        save_json(manifest, settings)
    return folder


def export(folder, jobs):
    rows = []
    for job in jobs:
        path = folder / (job["id"] + ".json")
        if path.exists():
            row = json.loads(path.read_text("utf-8"))
            required = set(FIELDS) | {"original", "noisy", "fr", "he", "final", "verdict", "calls"}
            if (not required.issubset(row) or any(row[k] != v for k, v in job.items())
                    or len(row["calls"]) != 4 or not all(row[k] for k in ("fr", "he", "final"))):
                raise ValueError("Invalid checkpoint")
            rows.append(row)
    log = Path(f"runs/log-{folder.name}.jsonl")
    atomic(log, lambda f: f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

    def write_csv(stream):
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    Path("results").mkdir(exist_ok=True)
    atomic(Path(f"results/{folder.name}.csv"), write_csv)
    return {row["id"] for row in rows}
