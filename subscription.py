"""Read Codex account metadata without starting a model turn or printing identity."""
import json
import subprocess
from threading import Timer

from providers import Provider, cli_env

TRANSLATOR = "gpt-6-luna"
JUDGE = "gpt-6.1-terra"


def inspect(provider):
    cmd = [provider.exe, "app-server", "--stdio"]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=cli_env(provider.exe),
                          encoding="utf-8") as proc:
        timer = Timer(25, proc.kill)
        timer.start()

        def request(index, method, params):
            message = dict(method=method, params=params)
            if index:
                message["id"] = index
            proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()
            if index:
                for line in proc.stdout:
                    response = json.loads(line)
                    if response.get("id") == index and "method" not in response:
                        return response.get("result") or {}
                raise RuntimeError(f"Cannot verify {method}")

        try:
            request(1, "initialize", {"clientInfo": {"name": "l09_check", "version": "1.0"}})
            request(None, "initialized", {})
            account = request(2, "account/read", {"refreshToken": False}).get("account") or {}
            print("Login type and plan", account.get("type"), account.get("planType"), flush=True)
            listing = request(3, "model/list", {"limit": 100})
            visible = {item.get("id") for item in listing.get("data", [])}
            print("Listed candidates", sorted(visible.intersection([TRANSLATOR, JUDGE])), flush=True)
            limits = request(4, "account/rateLimits/read", {}).get("rateLimits") or {}
            return account, visible, limits
        finally:
            timer.cancel()
            proc.kill()


def allowed(account, visible, limits):
    credits = limits.get("credits") or {}
    windows = [limits.get(k) for k in ("primary", "secondary") if limits.get(k)]
    return (account.get("type") == "chatgpt" and account.get("planType") == "plus"
            and {TRANSLATOR, JUDGE} <= visible and bool(windows)
            and all(0 <= w.get("usedPercent", 100) < 100 for w in windows)
            and credits.get("hasCredits") is False and credits.get("unlimited") is False)


def verified(provider):
    info = inspect(provider)
    if not allowed(*info):
        raise RuntimeError("Included-only usage unverified. No model request authorized.")


if __name__ == "__main__":
    try:
        verified(Provider("codex", TRANSLATOR, JUDGE))
        print("Plus and available limits detected. Inference untested.")
    except (RuntimeError, OSError) as error:
        raise SystemExit(str(error))
