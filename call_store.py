"""Per-turn checkpoints for isolated Codex loops. Only complete replies are reusable."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from threading import Event, Lock
import time

from loop_store import save_json
from subscription import allowed, inspect

STAGES = ("fr", "he", "en", "judge")


class Gate:
    def __init__(self):
        self.stopped = Event()
        self.lock = Lock()

    def check(self, provider):
        with self.lock:
            if self.stopped.is_set():
                raise RuntimeError("Run paused")
            try:
                while True:
                    account, models, limits = inspect(provider)
                    if allowed(account, models, limits):
                        if self.stopped.is_set():
                            raise RuntimeError("Run paused")
                        return
                    exhausted = [w for k in ("primary", "secondary")
                                 if (w := limits.get(k)) and w.get("usedPercent", 0) >= 100]
                    if not exhausted or any(not w.get("resetsAt") for w in exhausted):
                        raise RuntimeError("Included usage not verified")
                    reset = max(w["resetsAt"] for w in exhausted)
                    delay = reset - time.time()
                    if not 0 < delay <= 8 * 86400:
                        raise RuntimeError("No valid upcoming usage reset")
                    print("Waiting for subscription reset", datetime.fromtimestamp(reset), flush=True)
                    if self.stopped.wait(delay + 5):
                        raise RuntimeError("Run paused")
            except Exception:
                self.stopped.set()
                raise


class SavedCalls:
    def __init__(self, provider, folder, gate):
        self.provider = provider
        self.folder = folder
        self.gate = gate
        self.stages = iter(STAGES)

    def call(self, model, prompt, text):
        stage = next(self.stages)
        self.folder.mkdir(parents=True, exist_ok=True)
        target = self.folder / f"{stage}.json"
        key = sha256(json.dumps([model, prompt, text]).encode()).hexdigest()
        if target.exists():
            saved = json.loads(target.read_text("utf-8"))
            if saved["key"] != key or not saved["reply"]["text"].strip():
                raise ValueError("Saved request changed or reply missing")
            return saved["reply"]
        self.gate.check(self.provider)
        start = time.monotonic()
        stamp = datetime.now(timezone.utc).isoformat()
        try:
            reply = self.provider.call(model, prompt, text)
            reply.update(seconds=time.monotonic() - start, started=stamp, model=model, stage=stage)
            save_json(target, dict(key=key, reply=reply))
        except Exception:
            self.gate.stopped.set()
            raise
        print(f"{self.folder.name} / {stage} saved", flush=True)
        return reply
