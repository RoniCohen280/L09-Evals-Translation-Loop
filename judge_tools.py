# /// script
# dependencies = ["sentence-transformers", "rapidfuzz==3.14.7", "playwright>=1.49,<2", "Pillow>=11.2.1"]
# ///
"""Character and multilingual sentence similarity."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from rapidfuzz.distance import Levenshtein

ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL, revision=REVISION, device="cpu")


def levenshtein_sim(a, b):
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b), 1)


def cosine_sim(a, b):
    x, y = _model().encode([a, b], normalize_embeddings=True, show_progress_bar=False)
    return min(1.0, max(-1.0, float(x @ y)))


def metrics(original, final):
    similarity = cosine_sim(original, final)
    return dict(cosine_sim=similarity, cosine_distance=1 - similarity,
                levenshtein_sim=levenshtein_sim(original, final))


def selftest():
    from checkpoint import automatic
    with automatic(6):
        lines = [f"Model: {MODEL}", f"ORIG: {ORIG}", f"R1: {R1}", f"R3: {R3}",
                 "", "Pair          Levenshtein    Cosine    Cosine distance"]
        for label, sentence in (("R1", R1), ("R3", R3)):
            row = metrics(ORIG, sentence)
            lines.append(f"ORIG vs {label}   {row['levenshtein_sim']:11.4f}"
                         f"    {row['cosine_sim']:6.4f}    {row['cosine_distance']:15.4f}")
        report = "\n".join(lines)
        print(report)
        path = Path(__file__).resolve().parent / "results/selftest.txt"
        path.parent.mkdir(exist_ok=True)
        path.write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    if args.selftest and not args.files:
        selftest()
    elif not args.selftest and len(args.files) == 2:
        result = metrics(*(p.read_text(encoding="utf-8").strip() for p in args.files))
        result["cosine_dist"] = result.pop("cosine_distance")
        print(json.dumps(result))
    else:
        parser.error("Specify two files or --selftest")
