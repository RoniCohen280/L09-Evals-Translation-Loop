"""Translate with single-hop context and judge only the two endpoints."""
import json
from pathlib import Path
import math


def prompt(version, language):
    return Path(f"versions/{version}/translator-{language}.md").read_text("utf-8").strip()


def translate(p, translator, version, text, *, first_session=None):
    stages, calls = {}, []
    for language in ("fr", "he", "en"):
        options = {}
        if first_session and language == "fr":
            options = dict(persist=True, cwd=first_session)
        answer = p.call(translator, prompt(version, language), text, **options)
        text = answer["text"]
        stages["final" if language == "en" else language] = text
        calls.append(answer)
    return stages, calls


def evaluate(p, judge, original, final, metrics):
    body = json.dumps(dict(ORIGINAL=original, FINAL=final, metrics=metrics), ensure_ascii=False)
    reply = p.call(judge, Path("versions/judge.md").read_text("utf-8"), body)
    answer = reply["text"].strip()
    if answer.startswith(("```json\n", "```\n")) and answer.endswith("```"):
        answer = answer.split("\n", 1)[1][:-3]
    result = json.loads(answer)
    if not isinstance(result, dict) or type(result.get("score")) is not int or not 1 <= result["score"] <= 5:
        raise ValueError("Expected a judge score from 1 to 5")
    for field in ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented"):
        if type(result.get(field)) is not bool:
            raise ValueError(f"Invalid {field}")
    reason = result.get("reason")
    if not isinstance(reason, str) or not reason.strip() or len(reason.splitlines()) != 1:
        raise ValueError("Expected a one-line reason")
    for key in ("levenshtein_sim", "cosine_sim"):
        if type(result.get(key)) not in (float, int) or not math.isclose(
                result[key], metrics[key], abs_tol=.005):
            raise ValueError(f"Judge changed {key}")
    return result, reply
